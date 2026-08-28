import asyncio
import json
import traceback
from typing import Dict, Any, List
from datetime import datetime, timezone
from supabase import create_client
from app.config import settings

client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)

# -------------------------------------------------------------------
# HELPER: Logging & Broadcasting
# -------------------------------------------------------------------
def log_step(order_id: str, step_number: int, tool_name: str, input_json: Any, output_json: Any, reasoning: str, plan_id: str = None):
    # Insert to DB
    record = {
        'order_id': order_id,
        'step_number': step_number,
        'tool_name': tool_name,
        'tool_input_json': input_json,
        'tool_output_json': output_json,
        'reasoning_text': reasoning,
    }
    if plan_id:
        record['fulfilment_plan_id'] = plan_id
    
    try:
        inserted = client.table('agent_reasoning_log').insert(record).execute()
        # Note: If frontend listens directly to 'agent_reasoning_log' via Supabase Realtime,
        # the insert alone will trigger the update. We can also manually broadcast if needed.
    except Exception as e:
        print(f"Failed to log step {step_number}: {e}")

# -------------------------------------------------------------------
# TOOLS (Mocks for now, will implement logic in next steps)
# -------------------------------------------------------------------

def analyse_demand(order_id: str) -> Dict[str, Any]:
    # Mock demand analysis
    resp = client.table('orders').select('*, customers(tier, penalty_per_day_inr)').eq('id', order_id).single().execute()
    order = resp.data
    urgency = order.get('urgency_score', 80)
    return {
        'urgency_score': urgency,
        'quantity_needed': order.get('quantity_needed'),
        'deadline_dt': order.get('deadline_dt'),
        'customer_tier': order['customers'].get('tier', 2),
        'sku': order.get('sku'),
        'penalty_if_missed_inr': order['customers'].get('penalty_per_day_inr', 0) * 3 # rough estimate
    }

def scan_inventory(sku: str) -> List[Dict[str, Any]]:
    resp = client.table('inventory').select('*, warehouses(name, city)').eq('sku', sku).execute()
    return resp.data

def evaluate_suppliers(sku: str) -> List[Dict[str, Any]]:
    resp = client.table('suppliers_catalogue').select('*, external_suppliers(name, reliability_score)').eq('sku', sku).execute()
    return resp.data

def find_alternatives(sku: str) -> List[Dict[str, Any]]:
    resp = client.table('parts_compatibility').select('*').eq('primary_sku', sku).gte('compatibility_score', 0.85).execute()
    return resp.data

def evaluate_logistics(supplier_states: List[str], destination_state: str) -> List[Dict[str, Any]]:
    # Mocking google maps using logistics_rate_card
    resp = client.table('logistics_rate_card').select('*').eq('to_state', destination_state).in_('from_state', supplier_states).execute()
    return resp.data

def check_competing_orders(sku: str) -> List[Dict[str, Any]]:
    # Look for inventory_reservations for this sku
    resp = client.table('inventory').select('id').eq('sku', sku).execute()
    inv_ids = [i['id'] for i in resp.data]
    if not inv_ids:
        return []
    res = client.table('inventory_reservations').select('*, orders(urgency_score, deadline_dt, customers(tier))').in_('inventory_id', inv_ids).execute()
    return res.data

def optimise_fulfilment(aggregated_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    # Mocking Gemini reasoning to return top plans
    return [
        {
            'rank': 1,
            'total_cost_inr': 14200.00,
            'total_lead_time_days': 3,
            'cost_delta_vs_preferred_inr': 1800.00,
            'can_meet_deadline': True,
            'confidence_score': 0.92,
            'requires_reallocation': True,
            'requires_alt_part': False,
            'sources_json': [
                {"source_type": "WAREHOUSE", "source_name": "Mumbai Warehouse", "quantity": 12, "subtotal_inr": 0},
                {"source_type": "SUPPLIER", "source_name": "Supplier B", "quantity": 8, "price_per_unit": 650, "subtotal_inr": 5200}
            ],
            'agent_explanation': "Split fulfilment maximises speed at minimal cost premium. Preferred supplier's 10-day lead time cannot meet the deadline."
        }
    ]

def augment_claim(contract_id: str, premium_incurred: float):
    # Add to breach event
    pass

# -------------------------------------------------------------------
# AGENT ORCHESTRATION (Simple sequential for scaffold)
# -------------------------------------------------------------------
def run_agent(order_id: str):
    print(f"Starting agent for order {order_id}")
    
    # Update order status
    client.table('orders').update({'status': 'AGENT_PROCESSING'}).eq('id', order_id).execute()

    step = 1
    
    try:
        # Step 1: Demand
        demand = analyse_demand(order_id)
        log_step(order_id, step, "analyse_demand", {"order_id": order_id}, demand, f"Demand analyzed. Urgency: {demand.get('urgency_score')}")
        step += 1
        sku = demand.get('sku')

        # Step 2: Inventory
        inv = scan_inventory(sku)
        log_step(order_id, step, "scan_inventory", {"sku": sku}, inv, f"Found {len(inv)} inventory records.")
        step += 1

        # Step 3: Suppliers
        sups = evaluate_suppliers(sku)
        log_step(order_id, step, "evaluate_suppliers", {"sku": sku}, sups, f"Found {len(sups)} supplier catalog entries.")
        step += 1

        # Step 4: Alternatives
        alts = find_alternatives(sku)
        log_step(order_id, step, "find_alternatives", {"sku": sku}, alts, f"Found {len(alts)} viable alternatives.")
        step += 1

        # Step 5: Logistics
        logs = evaluate_logistics(['Maharashtra', 'Gujarat'], 'Maharashtra')
        log_step(order_id, step, "evaluate_logistics", {"from": "suppliers", "to": "Maharashtra"}, logs, f"Evaluated logistics via rate card.")
        step += 1

        # Step 6: Competing
        comp = check_competing_orders(sku)
        log_step(order_id, step, "check_competing_orders", {"sku": sku}, comp, f"Found {len(comp)} competing reservations.")
        step += 1

        # Step 7: Optimise
        aggregated = {
            "demand": demand,
            "inventory": inv,
            "suppliers": sups,
            "alternatives": alts,
            "logistics": logs,
            "competing": comp
        }
        plans = optimise_fulfilment(aggregated)
        log_step(order_id, step, "optimise_fulfilment", aggregated, plans, "Generated 1 optimal fulfilment plan.")
        
        # Save plans to DB
        supplier_id_from_order = client.table('orders').select('supplier_id').eq('id', order_id).single().execute().data['supplier_id']
        
        for p in plans:
            plan_record = {
                'order_id': order_id,
                'supplier_id': supplier_id_from_order,
                'rank': p['rank'],
                'total_cost_inr': p['total_cost_inr'],
                'total_lead_time_days': p['total_lead_time_days'],
                'cost_delta_vs_preferred_inr': p.get('cost_delta_vs_preferred_inr', 0),
                'can_meet_deadline': p['can_meet_deadline'],
                'confidence_score': p['confidence_score'],
                'sources_json': p['sources_json'],
                'requires_reallocation': p['requires_reallocation'],
                'requires_alt_part': p['requires_alt_part'],
                'agent_explanation': p['agent_explanation'],
                'requires_human_approval': True,
                'status': 'DRAFT'
            }
            client.table('fulfilment_plans').insert(plan_record).execute()

        # Update order status to AWAITING_APPROVAL
        client.table('orders').update({'status': 'AWAITING_APPROVAL'}).eq('id', order_id).execute()
        
    except Exception as e:
        traceback.print_exc()
        client.table('orders').update({'status': 'FAILED'}).eq('id', order_id).execute()

import asyncio
from datetime import datetime, timedelta
from supabase import create_client
from app.config import settings

def seed_phase2():
    client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
    
    supplier_id = 'a1b2c3d4-0000-0000-0000-000000000001' # Rajesh Industries from Phase 1

    # 1. Compatibility Group
    group_id = '11111111-0000-0000-0000-000000000001'
    client.table('compatibility_groups').upsert({
        'id': group_id,
        'name': 'Bearing_SKF_6200_Series',
        'description': 'SKF 6200 series deep groove ball bearings'
    }).execute()

    # 2. Spare Parts
    parts = [
        {'sku': 'BEARING-6205', 'description': 'SKF 6205 Deep Groove Ball Bearing', 'category': 'Bearings', 'unit_of_measure': 'pieces', 'compatibility_group_id': group_id},
        {'sku': 'BEARING-6205-ALT1', 'description': 'NSK 6205 DDU Bearing', 'category': 'Bearings', 'unit_of_measure': 'pieces', 'compatibility_group_id': group_id},
        {'sku': 'STEEL-HRC-COIL-01', 'description': 'Hot Rolled Steel Coil 2mm', 'category': 'Raw Materials', 'unit_of_measure': 'MT', 'compatibility_group_id': None}
    ]
    client.table('spare_parts').upsert(parts).execute()

    # 3. Parts Compatibility
    compats = [
        {'primary_sku': 'BEARING-6205', 'substitute_sku': 'BEARING-6205-ALT1', 'compatibility_score': 0.95, 'notes': 'Direct replacement, slightly different seal'}
    ]
    client.table('parts_compatibility').upsert(compats).execute()

    # 4. Warehouses
    wh_mumbai = '22222222-0000-0000-0000-000000000001'
    wh_pune = '22222222-0000-0000-0000-000000000002'
    warehouses = [
        {'id': wh_mumbai, 'supplier_id': supplier_id, 'name': 'Mumbai Warehouse', 'city': 'Mumbai', 'state': 'Maharashtra', 'latitude': 19.0760, 'longitude': 72.8777},
        {'id': wh_pune, 'supplier_id': supplier_id, 'name': 'Pune Warehouse', 'city': 'Pune', 'state': 'Maharashtra', 'latitude': 18.5204, 'longitude': 73.8567}
    ]
    client.table('warehouses').upsert(warehouses).execute()

    # 5. Inventory
    inv_mumbai_6205 = '33333333-0000-0000-0000-000000000001'
    inventory = [
        {'id': inv_mumbai_6205, 'warehouse_id': wh_mumbai, 'sku': 'BEARING-6205', 'available_qty': 12, 'reserved_qty': 8, 'reorder_point': 10},
        {'id': '33333333-0000-0000-0000-000000000002', 'warehouse_id': wh_pune, 'sku': 'BEARING-6205', 'available_qty': 0, 'reserved_qty': 0, 'reorder_point': 5}
    ]
    client.table('inventory').upsert(inventory).execute()

    # 6. External Suppliers
    sup_b = '44444444-0000-0000-0000-000000000001'
    sup_pref = '44444444-0000-0000-0000-000000000002'
    external = [
        {'id': sup_b, 'name': 'Supplier B (Express)', 'city': 'Thane', 'state': 'Maharashtra', 'latitude': 19.2183, 'longitude': 72.9781, 'reliability_score': 0.95},
        {'id': sup_pref, 'name': 'Preferred Supplier', 'city': 'Ahmedabad', 'state': 'Gujarat', 'latitude': 23.0225, 'longitude': 72.5714, 'reliability_score': 0.98}
    ]
    client.table('external_suppliers').upsert(external).execute()

    # 7. Suppliers Catalogue
    catalogue = [
        {'external_supplier_id': sup_b, 'sku': 'BEARING-6205', 'price_per_unit': 650.00, 'available_qty': 50, 'lead_time_days': 3, 'lead_time_express_days': 2},
        {'external_supplier_id': sup_pref, 'sku': 'BEARING-6205', 'price_per_unit': 500.00, 'available_qty': 100, 'lead_time_days': 10, 'lead_time_express_days': 7}
    ]
    client.table('suppliers_catalogue').upsert(catalogue).execute()

    # 8. Customers
    cust_tier1 = '55555555-0000-0000-0000-000000000001'
    cust_tier3 = '55555555-0000-0000-0000-000000000003'
    customers = [
        {'id': cust_tier1, 'supplier_id': supplier_id, 'name': 'Ravi Steels', 'tier': 1, 'city': 'Mumbai', 'state': 'Maharashtra', 'sla_days': 3, 'penalty_per_day_inr': 25000},
        {'id': cust_tier3, 'supplier_id': supplier_id, 'name': 'Small Workshop Co', 'tier': 3, 'city': 'Navi Mumbai', 'state': 'Maharashtra', 'sla_days': 10, 'penalty_per_day_inr': 1000}
    ]
    client.table('customers').upsert(customers).execute()

    # 9. Orders
    order_demo = '66666666-0000-0000-0000-000000000001'
    order_442 = '66666666-0000-0000-0000-000000000002'
    
    now = datetime.utcnow()
    orders = [
        {
            'id': order_demo, 'supplier_id': supplier_id, 'customer_id': cust_tier1,
            'sku': 'BEARING-6205', 'quantity_needed': 20, 'deadline_dt': (now + timedelta(days=2)).isoformat(),
            'status': 'PENDING', 'urgency_score': 87, 'sla_penalty_inr': 25000
        },
        {
            'id': order_442, 'supplier_id': supplier_id, 'customer_id': cust_tier3,
            'sku': 'BEARING-6205', 'quantity_needed': 8, 'deadline_dt': (now + timedelta(days=8)).isoformat(),
            'status': 'PENDING', 'urgency_score': 30, 'priority_notes': 'ORD-442'
        }
    ]
    client.table('orders').upsert(orders).execute()

    # 10. Inventory Reservations
    reservations = [
        {'inventory_id': inv_mumbai_6205, 'order_id': order_442, 'reserved_qty': 8, 'priority_score': 30.00}
    ]
    client.table('inventory_reservations').upsert(reservations).execute()

    # 11. Logistics Rate Card
    rates = [
        {'from_state': 'Maharashtra', 'to_state': 'Maharashtra', 'weight_band_kg': '0-50', 'standard_cost_inr': 200, 'standard_days': 2, 'express_cost_inr': 800, 'express_days': 1},
        {'from_state': 'Gujarat', 'to_state': 'Maharashtra', 'weight_band_kg': '0-50', 'standard_cost_inr': 500, 'standard_days': 4, 'express_cost_inr': 1200, 'express_days': 2}
    ]
    client.table('logistics_rate_card').upsert(rates).execute()

if __name__ == "__main__":
    seed_phase2()
    print("Phase 2 Seed complete")

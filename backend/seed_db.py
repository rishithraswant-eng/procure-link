import asyncio
from supabase import create_client
from app.config import settings

def seed_db():
    client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)

    # 1. Demo supplier
    supplier = {
        'id': 'a1b2c3d4-0000-0000-0000-000000000001',
        'auth_user_id': 'a1b2c3d4-0000-0000-0000-000000000001',
        'gstin': '27AADCB2230M1ZP',
        'company_name': 'Rajesh Industries',
        'owner_name': 'Rajesh Kumar',
        'state': 'Maharashtra',
        'mobile': '+919876543210',
        'email': 'rajesh@rajesh-industries.com',
        'language_preference': 'hi',
        'gstin_verified': True,
        'onboarding_complete': True
    }
    client.table('suppliers').upsert(supplier).execute()

    # 2. Demo buyer
    buyer = {
        'id': 'b1b2c3d4-0000-0000-0000-000000000002',
        'cin': 'L17110MH1973PLC019786',
        'company_name': 'Tata Motors Limited',
        'procurement_email': 'procurement@tatamotors.com'
    }
    client.table('buyers').upsert(buyer).execute()

    # 3. Demo contract
    contract = {
        'id': 'c1b2c3d4-0000-0000-0000-000000000003',
        'supplier_id': 'a1b2c3d4-0000-0000-0000-000000000001',
        'buyer_id': 'b1b2c3d4-0000-0000-0000-000000000002',
        'buyer_company_name': 'Tata Motors Limited',
        'buyer_contact_email': 'procurement@tatamotors.com',
        'buyer_cin': 'L17110MH1973PLC019786',
        'is_signed': True,
        'contract_type': 'signed',
        'pvc_clause_present': True,
        'pvc_clause_type': 'B',
        'commodity_index': 'MCX_STEEL_HRC',
        'baseline_price': 54500.00,
        'baseline_price_date': '2025-01-15',
        'threshold_pct': 0.065,
        'adjustment_frequency': 'MONTHLY',
        'cap_pct': 0.10,
        'notice_period_days': 14,
        'dispute_mechanism': 'ARBITRATION',
        'fairness_score_total': 17.40,
        'monitoring_active': True,
        'estimated_monthly_volume': 350,
        'unit_of_measure': 'MT',
        'extraction_status': 'COMPLETE',
        'pvc_formula_json': {"template":"B","commodity_index":"MCX_STEEL_HRC","threshold_pct":0.065,"adjustment_type":"ABSOLUTE","adjustment_per_unit_per_unit_price_delta":2.50,"price_delta_denominator":1000,"cap_pct":0.10,"frequency":"MONTHLY","notice_period_days":14,"dispute_mechanism":"ARBITRATION","raw_clause_text":"The unit price shall be adjusted by INR 2.50 per unit for every INR 1000/MT change in MCX Steel HRC price beyond 6.5% of the base price."}
    }
    client.table('contracts').upsert(contract).execute()

    # 4. Seed commodity prices
    import math
    from datetime import datetime, timedelta
    prices = []
    now = datetime.utcnow()
    for i in range(1, 91):
        days_ago = 90 - i
        dt = now - timedelta(days=days_ago)
        price = 54500 + (math.sin(i * 0.1) * 2000) + (i * 80)
        
        # Override last 30 days
        if days_ago < 30:
            price = 63400 + 400 # static random
            
        prices.append({
            'commodity': 'MCX_STEEL_HRC',
            'exchange': 'MCX',
            'price': price,
            'currency': 'INR',
            'price_type': 'CLOSE',
            'timestamp': dt.isoformat(),
            'source': 'SEED_DATA'
        })
    # chunk inserts
    for i in range(0, len(prices), 50):
        client.table('commodity_prices').upsert(prices[i:i+50]).execute()

    # 5. Breach event
    breach = {
        'id': 'd1b2c3d4-0000-0000-0000-000000000004',
        'contract_id': 'c1b2c3d4-0000-0000-0000-000000000003',
        'supplier_id': 'a1b2c3d4-0000-0000-0000-000000000001',
        'commodity': 'MCX_STEEL_HRC',
        'breach_start_date': (now - timedelta(days=28)).date().isoformat(),
        'baseline_price': 54500.00,
        'threshold_price': 58042.50,
        'latest_price': 63400.00,
        'peak_price': 64100.00,
        'accumulated_entitlement_inr': 147200.00,
        'days_above_threshold': 28,
        'claim_window_recommendation': 'CLAIM_NOW',
        'lnn_sustained_prob_30d': 0.71,
        'notice_deadline': (now + timedelta(days=2)).date().isoformat(),
        'status': 'ACTIVE'
    }
    client.table('breach_events').upsert(breach).execute()

    # 6. LNN model
    model = {
        'id': 'e1b2c3d4-0000-0000-0000-000000000005',
        'commodity': 'MCX_STEEL_HRC',
        'version': 'v1.0.0-steel-demo',
        'onnx_model_path': 'models/lnn_steel_hrc_v1.onnx',
        'scaler_path': 'models/lnn_steel_hrc_scaler.pkl',
        'train_start_date': '2020-01-01',
        'train_end_date': '2025-12-31',
        'is_active': True,
        'directional_accuracy': 0.62,
        'mase_30d': 0.94
    }
    client.table('lnn_models').upsert(model).execute()

    # 7. LNN forecast
    forecast = {
        'commodity': 'MCX_STEEL_HRC',
        'lnn_model_id': 'e1b2c3d4-0000-0000-0000-000000000005',
        'input_window_start': (now - timedelta(days=60)).date().isoformat(),
        'input_window_end': now.date().isoformat(),
        'baseline_price_at_forecast': 63400.00,
        'horizon_30d_p10': 61200.00,
        'horizon_30d_p50': 64800.00,
        'horizon_30d_p90': 68200.00,
        'horizon_60d_p10': 59800.00,
        'horizon_60d_p50': 63500.00,
        'horizon_60d_p90': 67100.00,
        'sustained_breach_prob_30d': 0.71
    }
    # No upsert conflict for forecasts since it doesn't have an ID, maybe insert
    client.table('lnn_forecasts').insert(forecast).execute()

    # 8. Buyer accountability
    acc = {
        'buyer_id': 'b1b2c3d4-0000-0000-0000-000000000002',
        'buyer_cin': 'L17110MH1973PLC019786',
        'buyer_name': 'Tata Motors Limited',
        'total_valid_claims': 34,
        'claims_honored': 28,
        'claims_disputed': 4,
        'honor_rate': 0.8235,
        'avg_resolution_days': 19.0,
        'data_sufficient': True,
        'is_publicly_visible': True
    }
    client.table('buyer_accountability').upsert(acc).execute()

if __name__ == "__main__":
    seed_db()
    print("Seed complete")

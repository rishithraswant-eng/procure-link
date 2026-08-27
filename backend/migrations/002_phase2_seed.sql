-- Demo supplier
INSERT INTO public.suppliers (id, auth_user_id, gstin, company_name, owner_name, state, mobile, email, language_preference, gstin_verified, onboarding_complete)
VALUES (
  'a1b2c3d4-0000-0000-0000-000000000001',
  'a1b2c3d4-0000-0000-0000-000000000001',
  '27AADCB2230M1ZP',
  'Rajesh Industries',
  'Rajesh Kumar',
  'Maharashtra',
  '+919876543210',
  'rajesh@rajesh-industries.com',
  'hi', TRUE, TRUE
) ON CONFLICT DO NOTHING;

-- Demo buyer
INSERT INTO public.buyers (id, cin, company_name, procurement_email)
VALUES (
  'b1b2c3d4-0000-0000-0000-000000000002',
  'L17110MH1973PLC019786',
  'Tata Motors Limited',
  'procurement@tatamotors.com'
) ON CONFLICT DO NOTHING;

-- Demo contract (MCX Steel, threshold 58000, baseline 54500, breach active at 63400)
INSERT INTO public.contracts (
  id, supplier_id, buyer_id, buyer_company_name, buyer_contact_email,
  buyer_cin, is_signed, contract_type, pvc_clause_present, pvc_clause_type,
  commodity_index, baseline_price, baseline_price_date, threshold_pct,
  adjustment_frequency, cap_pct, notice_period_days, dispute_mechanism,
  fairness_score_total, monitoring_active, estimated_monthly_volume,
  unit_of_measure, extraction_status,
  pvc_formula_json
)
VALUES (
  'c1b2c3d4-0000-0000-0000-000000000003',
  'a1b2c3d4-0000-0000-0000-000000000001',
  'b1b2c3d4-0000-0000-0000-000000000002',
  'Tata Motors Limited',
  'procurement@tatamotors.com',
  'L17110MH1973PLC019786',
  TRUE, 'signed', TRUE, 'B',
  'MCX_STEEL_HRC', 54500.00, '2025-01-15', 0.065,
  'MONTHLY', 0.10, 14, 'ARBITRATION',
  17.40, TRUE, 350, 'MT', 'COMPLETE',
  '{"template":"B","commodity_index":"MCX_STEEL_HRC","threshold_pct":0.065,"adjustment_type":"ABSOLUTE","adjustment_per_unit_per_unit_price_delta":2.50,"price_delta_denominator":1000,"cap_pct":0.10,"frequency":"MONTHLY","notice_period_days":14,"dispute_mechanism":"ARBITRATION","raw_clause_text":"The unit price shall be adjusted by INR 2.50 per unit for every INR 1000/MT change in MCX Steel HRC price beyond 6.5% of the base price."}'
) ON CONFLICT DO NOTHING;

-- Seed commodity prices (90 days, steel at breach level)
INSERT INTO public.commodity_prices (commodity, exchange, price, currency, price_type, timestamp, source)
SELECT
  'MCX_STEEL_HRC', 'MCX',
  54500 + (sin(generate_series * 0.1) * 2000) + (generate_series * 80),
  'INR', 'CLOSE',
  NOW() - INTERVAL '90 days' + (generate_series || ' days')::INTERVAL,
  'SEED_DATA'
FROM generate_series(1, 90);

-- Override last 30 days to be clearly above threshold (58000 * 1.065 = 61770)
UPDATE public.commodity_prices
SET price = 63400 + (random() * 800)
WHERE commodity = 'MCX_STEEL_HRC'
  AND timestamp > NOW() - INTERVAL '30 days';

-- Seed breach event
INSERT INTO public.breach_events (
  id, contract_id, supplier_id, commodity,
  breach_start_date, baseline_price, threshold_price,
  latest_price, peak_price, accumulated_entitlement_inr,
  days_above_threshold, claim_window_recommendation,
  lnn_sustained_prob_30d, notice_deadline, status
)
VALUES (
  'd1b2c3d4-0000-0000-0000-000000000004',
  'c1b2c3d4-0000-0000-0000-000000000003',
  'a1b2c3d4-0000-0000-0000-000000000001',
  'MCX_STEEL_HRC',
  CURRENT_DATE - INTERVAL '28 days',
  54500.00, 58042.50,
  63400.00, 64100.00, 147200.00,
  28, 'CLAIM_NOW',
  0.71,
  CURRENT_DATE + INTERVAL '2 days',
  'ACTIVE'
) ON CONFLICT DO NOTHING;

-- Seed LNN model record
INSERT INTO public.lnn_models (id, commodity, version, onnx_model_path, scaler_path, train_start_date, train_end_date, is_active, directional_accuracy, mase_30d)
VALUES (
  'e1b2c3d4-0000-0000-0000-000000000005',
  'MCX_STEEL_HRC', 'v1.0.0-steel-demo',
  'models/lnn_steel_hrc_v1.onnx',
  'models/lnn_steel_hrc_scaler.pkl',
  '2020-01-01', '2025-12-31',
  TRUE, 0.62, 0.94
) ON CONFLICT DO NOTHING;

-- Seed LNN forecast
INSERT INTO public.lnn_forecasts (
  commodity, lnn_model_id, input_window_start, input_window_end,
  baseline_price_at_forecast,
  horizon_30d_p10, horizon_30d_p50, horizon_30d_p90,
  horizon_60d_p10, horizon_60d_p50, horizon_60d_p90,
  sustained_breach_prob_30d
)
VALUES (
  'MCX_STEEL_HRC',
  'e1b2c3d4-0000-0000-0000-000000000005',
  CURRENT_DATE - INTERVAL '60 days', CURRENT_DATE,
  63400.00,
  61200.00, 64800.00, 68200.00,
  59800.00, 63500.00, 67100.00,
  59200.00, 62800.00, 66400.00,
  0.71
);

-- Seed buyer accountability
INSERT INTO public.buyer_accountability (
  buyer_id, buyer_cin, buyer_name,
  total_valid_claims, claims_honored, claims_disputed,
  honor_rate, avg_resolution_days, data_sufficient, is_publicly_visible
)
VALUES (
  'b1b2c3d4-0000-0000-0000-000000000002',
  'L17110MH1973PLC019786',
  'Tata Motors Limited',
  34, 28, 4,
  0.8235, 19.0, TRUE, TRUE
) ON CONFLICT DO NOTHING;

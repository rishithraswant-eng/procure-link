-- ProcureLink Phase 1 Database Migration Script
-- Target Platform: Supabase PostgreSQL

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. SUPPLIERS TABLE
CREATE TABLE IF NOT EXISTS public.suppliers (
  id                    UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  auth_user_id          UUID          UNIQUE,                   -- FK to auth.users.id if using Supabase Auth
  gstin                 VARCHAR(15)   UNIQUE NOT NULL,
  company_name          VARCHAR(255)  NOT NULL,
  owner_name            VARCHAR(255),
  state                 VARCHAR(50)   NOT NULL DEFAULT 'Maharashtra',
  city                  VARCHAR(100)  DEFAULT 'Mumbai',
  language_preference   VARCHAR(20)   NOT NULL DEFAULT 'hi',    -- hi | ta | en
  mobile                VARCHAR(15)   NOT NULL,
  email                 VARCHAR(255)  NOT NULL,
  whatsapp_number       VARCHAR(15),
  gstin_verified        BOOLEAN       NOT NULL DEFAULT FALSE,
  gstin_verified_at     TIMESTAMPTZ   DEFAULT NOW(),
  stitch_account_id     VARCHAR(255),
  stitch_token_ref      VARCHAR(255),
  onboarding_complete   BOOLEAN       NOT NULL DEFAULT FALSE,
  created_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  deleted_at            TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_suppliers_gstin ON public.suppliers(gstin);
CREATE INDEX IF NOT EXISTS idx_suppliers_auth_user_id ON public.suppliers(auth_user_id);

-- 2. BUYERS TABLE
CREATE TABLE IF NOT EXISTS public.buyers (
  id                    UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  cin                   VARCHAR(21)   UNIQUE NOT NULL,           -- MCA Corporate Identification Number
  company_name          VARCHAR(255)  NOT NULL,
  registered_address    TEXT,
  procurement_email     VARCHAR(255),
  procurement_phone     VARCHAR(15),
  whatsapp_number       VARCHAR(15),
  platform_registered   BOOLEAN       NOT NULL DEFAULT FALSE,
  notification_email    VARCHAR(255),
  created_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_buyers_cin ON public.buyers(cin);

-- 3. CONTRACTS TABLE
CREATE TABLE IF NOT EXISTS public.contracts (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  supplier_id               UUID          NOT NULL REFERENCES public.suppliers(id) ON DELETE CASCADE,
  buyer_id                  UUID          REFERENCES public.buyers(id),
  buyer_cin                 VARCHAR(21),
  buyer_company_name        VARCHAR(255)  NOT NULL,
  buyer_contact_email       VARCHAR(255),
  buyer_contact_phone       VARCHAR(15),

  -- Document storage
  raw_pdf_path              VARCHAR(512),
  raw_docx_path             VARCHAR(512),
  contract_type             VARCHAR(10)   NOT NULL DEFAULT 'draft', -- draft | signed
  is_signed                 BOOLEAN       NOT NULL DEFAULT FALSE,
  contract_ref_number       VARCHAR(100),
  effective_date            DATE,
  expiry_date               DATE,

  -- Extraction pipeline state
  extraction_status         VARCHAR(30)   NOT NULL DEFAULT 'PENDING',
  -- PENDING | PROCESSING | COMPLETE | FAILED | NEEDS_REVIEW
  extraction_started_at     TIMESTAMPTZ,
  extraction_completed_at   TIMESTAMPTZ,
  extraction_method         VARCHAR(20),                          -- PYMUPDF | TESSERACT_OCR
  extraction_quality_score  NUMERIC(5,4),                         -- 0.0000–1.0000
  extraction_confidence     NUMERIC(5,4),                         -- min confidence across all fields

  -- PVC clause presence & type
  pvc_clause_present        BOOLEAN,
  pvc_clause_type           VARCHAR(5),

  -- Extracted formula JSONB
  pvc_formula_json          JSONB,

  -- Key extracted fields
  commodity_index           VARCHAR(50),
  baseline_price            NUMERIC(14,4),
  baseline_price_date       DATE,
  threshold_pct             NUMERIC(8,4),
  adjustment_frequency      VARCHAR(20),
  cap_pct                   NUMERIC(8,4),
  notice_period_days        INTEGER,
  dispute_mechanism         VARCHAR(50),

  -- Fairness scoring
  fairness_score_total      NUMERIC(5,2),                         -- /25
  fairness_breakdown        JSONB,

  negotiation_brief_pdf_path VARCHAR(512),
  negotiation_brief_generated_at TIMESTAMPTZ,

  -- Monitoring state
  monitoring_active         BOOLEAN       NOT NULL DEFAULT FALSE,
  monitoring_activated_at   TIMESTAMPTZ,
  estimated_monthly_volume  INTEGER,
  unit_of_measure           VARCHAR(30),

  anonymized_text_path      VARCHAR(512),

  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  deleted_at                TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_contracts_supplier_id ON public.contracts(supplier_id);
CREATE INDEX IF NOT EXISTS idx_contracts_buyer_id ON public.contracts(buyer_id);
CREATE INDEX IF NOT EXISTS idx_contracts_extraction_status ON public.contracts(extraction_status);

-- 4. CELERY TASK LOG TABLE
CREATE TABLE IF NOT EXISTS public.celery_task_log (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  task_name                 VARCHAR(100)  NOT NULL,
  celery_task_id            VARCHAR(100)  UNIQUE,
  reference_id              UUID,
  reference_type            VARCHAR(30),
  status                    VARCHAR(20)   NOT NULL DEFAULT 'QUEUED',
  attempt_number            SMALLINT      NOT NULL DEFAULT 1,
  error_message             TEXT,
  started_at                TIMESTAMPTZ,
  completed_at              TIMESTAMPTZ,
  duration_ms               INTEGER,
  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_celery_task_log_status ON public.celery_task_log(status);
CREATE INDEX IF NOT EXISTS idx_celery_task_log_reference ON public.celery_task_log(reference_id, task_name);

-- 5. COMMODITY_PRICES (TimescaleDB Hypertable)
CREATE TABLE IF NOT EXISTS public.commodity_prices (
  id                    BIGSERIAL,
  commodity             VARCHAR(50)   NOT NULL,
  exchange              VARCHAR(10)   NOT NULL,
  instrument            VARCHAR(100),
  price                 NUMERIC(14,4) NOT NULL,
  currency              VARCHAR(5)    NOT NULL DEFAULT 'INR',
  price_type            VARCHAR(20)   NOT NULL DEFAULT 'SPOT',
  timestamp             TIMESTAMPTZ   NOT NULL,
  source                VARCHAR(50)   NOT NULL,
  ingestion_lag_ms      INTEGER,
  PRIMARY KEY (id, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_commodity_prices_commodity_ts ON public.commodity_prices(commodity, timestamp DESC);

-- 6. MACRO_INDICATORS
CREATE TABLE IF NOT EXISTS public.macro_indicators (
  id                    BIGSERIAL     PRIMARY KEY,
  indicator             VARCHAR(50)   NOT NULL,
  value                 NUMERIC(14,6) NOT NULL,
  frequency             VARCHAR(10)   NOT NULL,
  reference_date        DATE          NOT NULL,
  source                VARCHAR(50)   NOT NULL,
  created_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_macro_indicators_unique ON public.macro_indicators(indicator, reference_date);

-- 7. LNN_MODELS
CREATE TABLE IF NOT EXISTS public.lnn_models (
  id                    UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  commodity             VARCHAR(50)   NOT NULL,
  version               VARCHAR(50)   NOT NULL,
  onnx_model_path       VARCHAR(512)  NOT NULL,
  scaler_path           VARCHAR(512)  NOT NULL,
  train_start_date      DATE          NOT NULL,
  train_end_date        DATE          NOT NULL,
  mase_30d              NUMERIC(8,4),
  coverage_rate_80pct   NUMERIC(5,4),
  directional_accuracy  NUMERIC(5,4),
  is_active             BOOLEAN       NOT NULL DEFAULT FALSE,
  deployed_at           TIMESTAMPTZ,
  created_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  UNIQUE (commodity, version)
);

-- 8. LNN_FORECASTS
CREATE TABLE IF NOT EXISTS public.lnn_forecasts (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  commodity                 VARCHAR(50)   NOT NULL,
  lnn_model_id              UUID          NOT NULL REFERENCES public.lnn_models(id),
  forecast_generated_at     TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  input_window_start        DATE          NOT NULL,
  input_window_end          DATE          NOT NULL,
  baseline_price_at_forecast NUMERIC(14,4) NOT NULL,
  horizon_30d_p10           NUMERIC(14,4),
  horizon_30d_p50           NUMERIC(14,4),
  horizon_30d_p90           NUMERIC(14,4),
  horizon_60d_p10           NUMERIC(14,4),
  horizon_60d_p50           NUMERIC(14,4),
  horizon_60d_p90           NUMERIC(14,4),
  horizon_90d_p10           NUMERIC(14,4),
  horizon_90d_p50           NUMERIC(14,4),
  horizon_90d_p90           NUMERIC(14,4),
  sustained_breach_prob_30d NUMERIC(5,4),
  inference_latency_ms      INTEGER,
  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_lnn_forecasts_commodity_ts ON public.lnn_forecasts(commodity, forecast_generated_at DESC);

-- 9. BREACH_EVENTS
CREATE TABLE IF NOT EXISTS public.breach_events (
  id                            UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id                   UUID          NOT NULL REFERENCES public.contracts(id),
  supplier_id                   UUID          NOT NULL REFERENCES public.suppliers(id),
  commodity                     VARCHAR(50)   NOT NULL,
  breach_start_date             DATE          NOT NULL,
  breach_end_date               DATE,
  baseline_price                NUMERIC(14,4) NOT NULL,
  threshold_price               NUMERIC(14,4) NOT NULL,
  peak_price                    NUMERIC(14,4),
  latest_price                  NUMERIC(14,4),
  accumulated_entitlement_inr   NUMERIC(14,2) NOT NULL DEFAULT 0,
  days_above_threshold          INTEGER       NOT NULL DEFAULT 0,
  entitlement_per_unit          NUMERIC(12,4),
  per_unit_calculation_json     JSONB,
  claim_window_recommendation   VARCHAR(20)   NOT NULL DEFAULT 'MONITOR',
  lnn_sustained_prob_30d        NUMERIC(5,4),
  lnn_forecast_id               UUID          REFERENCES public.lnn_forecasts(id),
  recommendation_updated_at     TIMESTAMPTZ,
  notice_deadline               DATE,
  notice_days_remaining         INTEGER,
  notice_expired                BOOLEAN       NOT NULL DEFAULT FALSE,
  status                        VARCHAR(20)   NOT NULL DEFAULT 'ACTIVE',
  last_evaluated_at             TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  push_notification_sent        BOOLEAN       NOT NULL DEFAULT FALSE,
  push_sent_at                  TIMESTAMPTZ,
  voice_call_queued             BOOLEAN       NOT NULL DEFAULT FALSE,
  voice_call_queued_at          TIMESTAMPTZ,
  created_at                    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at                    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_breach_events_contract_id ON public.breach_events(contract_id);
CREATE INDEX IF NOT EXISTS idx_breach_events_status ON public.breach_events(status) WHERE status = 'ACTIVE';
CREATE INDEX IF NOT EXISTS idx_breach_events_commodity ON public.breach_events(commodity);

-- 10. CLAIMS (without voice FK first)
CREATE TABLE IF NOT EXISTS public.claims (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  breach_event_id           UUID          NOT NULL REFERENCES public.breach_events(id),
  contract_id               UUID          NOT NULL REFERENCES public.contracts(id),
  supplier_id               UUID          NOT NULL REFERENCES public.suppliers(id),
  buyer_id                  UUID          REFERENCES public.buyers(id),
  buyer_cin                 VARCHAR(21),
  claim_amount_per_unit     NUMERIC(12,4) NOT NULL,
  units_reference_period    INTEGER,
  total_claim_amount        NUMERIC(14,2) NOT NULL,
  claim_basis_json          JSONB,
  notice_pdf_path           VARCHAR(512),
  appendix_pdf_path         VARCHAR(512),
  activation_method         VARCHAR(20)   NOT NULL DEFAULT 'DASHBOARD',
  voice_interaction_id      UUID,
  filed_at                  TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  email_delivery_status     VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
  email_delivery_at         TIMESTAMPTZ,
  sendgrid_message_id       VARCHAR(100),
  whatsapp_delivery_status  VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
  whatsapp_delivery_at      TIMESTAMPTZ,
  whatsapp_message_id       VARCHAR(100),
  buyer_response_deadline   DATE,
  reminder_sent_at          TIMESTAMPTZ,
  buyer_response            VARCHAR(20),
  buyer_response_date       TIMESTAMPTZ,
  buyer_accepted_amount     NUMERIC(14,2),
  settlement_amount         NUMERIC(14,2),
  settlement_date           TIMESTAMPTZ,
  stitch_transaction_id     VARCHAR(100),
  resolution_status         VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
  resolution_completed_at   TIMESTAMPTZ,
  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_claims_supplier_id ON public.claims(supplier_id);
CREATE INDEX IF NOT EXISTS idx_claims_breach_event_id ON public.claims(breach_event_id);
CREATE INDEX IF NOT EXISTS idx_claims_resolution_status ON public.claims(resolution_status);

-- 11. BUYER_ACCOUNTABILITY
CREATE TABLE IF NOT EXISTS public.buyer_accountability (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  buyer_id                  UUID          UNIQUE REFERENCES public.buyers(id),
  buyer_cin                 VARCHAR(21)   UNIQUE NOT NULL,
  buyer_name                VARCHAR(255)  NOT NULL,
  total_valid_claims        INTEGER       NOT NULL DEFAULT 0,
  claims_honored            INTEGER       NOT NULL DEFAULT 0,
  claims_disputed           INTEGER       NOT NULL DEFAULT 0,
  claims_timed_out          INTEGER       NOT NULL DEFAULT 0,
  claims_partial            INTEGER       NOT NULL DEFAULT 0,
  honor_rate                NUMERIC(5,4),
  avg_resolution_days       NUMERIC(6,2),
  total_claimed_inr         NUMERIC(16,2) NOT NULL DEFAULT 0,
  total_honored_inr         NUMERIC(16,2) NOT NULL DEFAULT 0,
  data_sufficient           BOOLEAN       NOT NULL DEFAULT FALSE,
  is_publicly_visible       BOOLEAN       NOT NULL DEFAULT FALSE,
  last_updated              TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_buyer_accountability_cin ON public.buyer_accountability(buyer_cin);

-- 12. VOICE_INTERACTIONS
CREATE TABLE IF NOT EXISTS public.voice_interactions (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  supplier_id               UUID          NOT NULL REFERENCES public.suppliers(id),
  breach_event_id           UUID          REFERENCES public.breach_events(id),
  claim_id                  UUID          REFERENCES public.claims(id),
  call_sid                  VARCHAR(100)  UNIQUE,
  twilio_from_number        VARCHAR(20),
  twilio_to_number          VARCHAR(20),
  elevenlabs_agent_id       VARCHAR(100),
  voice_persona             VARCHAR(20),
  language                  VARCHAR(20)   NOT NULL DEFAULT 'hi',
  initiated_at              TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  answered_at               TIMESTAMPTZ,
  ended_at                  TIMESTAMPTZ,
  duration_seconds          INTEGER,
  attempt_number            SMALLINT      NOT NULL DEFAULT 1,
  raw_transcript            TEXT,
  supplier_utterance        TEXT,
  intent_recognized         VARCHAR(30),
  intent_confidence         NUMERIC(5,4),
  action_taken              VARCHAR(30),
  status                    VARCHAR(20)   NOT NULL DEFAULT 'INITIATED',
  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

-- 13. ADD voice FK to claims
ALTER TABLE public.claims
  ADD CONSTRAINT fk_claims_voice
  FOREIGN KEY (voice_interaction_id) REFERENCES public.voice_interactions(id);

-- 14. NOTIFICATIONS
CREATE TABLE IF NOT EXISTS public.notifications (
  id                        UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
  supplier_id               UUID          NOT NULL REFERENCES public.suppliers(id),
  channel                   VARCHAR(15)   NOT NULL,
  notification_type         VARCHAR(50)   NOT NULL,
  reference_id              UUID,
  reference_type            VARCHAR(30),
  title                     VARCHAR(255),
  body                      TEXT          NOT NULL,
  payload_json              JSONB,
  channel_message_id        VARCHAR(200),
  delivery_status           VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
  sent_at                   TIMESTAMPTZ,
  delivered_at              TIMESTAMPTZ,
  read_at                   TIMESTAMPTZ,
  failure_reason            TEXT,
  created_at                TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_notifications_supplier_id ON public.notifications(supplier_id, created_at DESC);

-- 15. DATA_SOURCE_HEALTH
CREATE TABLE IF NOT EXISTS public.data_source_health (
  id                        BIGSERIAL     PRIMARY KEY,
  source                    VARCHAR(50)   NOT NULL,
  commodity                 VARCHAR(50)   NOT NULL,
  status                    VARCHAR(20)   NOT NULL DEFAULT 'OK',
  last_tick_received_at     TIMESTAMPTZ,
  last_check_at             TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  consecutive_failures      INTEGER       NOT NULL DEFAULT 0,
  failover_active           BOOLEAN       NOT NULL DEFAULT FALSE,
  notes                     TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_data_source_health_unique ON public.data_source_health(source, commodity);

-- 16. RLS POLICIES
ALTER TABLE public.suppliers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.contracts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.breach_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.claims ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.voice_interactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.buyer_accountability ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lnn_forecasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.commodity_prices ENABLE ROW LEVEL SECURITY;

CREATE POLICY suppliers_self ON public.suppliers
  FOR ALL USING (auth_user_id = auth.uid());

CREATE POLICY contracts_self ON public.contracts
  FOR ALL USING (
    supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())
  );

CREATE POLICY breach_events_self ON public.breach_events
  FOR ALL USING (
    supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())
  );

CREATE POLICY claims_self ON public.claims
  FOR ALL USING (
    supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())
  );

CREATE POLICY voice_interactions_self ON public.voice_interactions
  FOR ALL USING (
    supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())
  );

CREATE POLICY notifications_self ON public.notifications
  FOR ALL USING (
    supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())
  );

CREATE POLICY buyer_accountability_read_all ON public.buyer_accountability
  FOR SELECT USING (auth.role() = 'authenticated');

CREATE POLICY lnn_forecasts_read_all ON public.lnn_forecasts
  FOR SELECT USING (auth.role() = 'authenticated');

CREATE POLICY commodity_prices_read_all ON public.commodity_prices
  FOR SELECT USING (auth.role() = 'authenticated');

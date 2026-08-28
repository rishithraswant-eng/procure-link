-- ProcureLink Phase 2 Database Migration Script
-- SupplyIQ Autonomous Agent Schema

-- 1. COMPATIBILITY GROUPS
CREATE TABLE IF NOT EXISTS public.compatibility_groups (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name                    VARCHAR(100) NOT NULL,       -- e.g. "Bearing_SKF_6200_Series"
  description             TEXT,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. SPARE PARTS
CREATE TABLE IF NOT EXISTS public.spare_parts (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sku                     VARCHAR(50) UNIQUE NOT NULL,
  description             VARCHAR(255) NOT NULL,
  category                VARCHAR(100),
  unit_of_measure         VARCHAR(20) NOT NULL,        -- pieces | kg | MT | set
  compatibility_group_id  UUID REFERENCES public.compatibility_groups(id),
  is_active               BOOLEAN NOT NULL DEFAULT TRUE,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. PARTS COMPATIBILITY
CREATE TABLE IF NOT EXISTS public.parts_compatibility (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  primary_sku             VARCHAR(50) NOT NULL,
  substitute_sku          VARCHAR(50) NOT NULL,
  compatibility_score     NUMERIC(4,3) NOT NULL,       -- 0.000–1.000
  notes                   TEXT,
  verified_by             VARCHAR(100),
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (primary_sku, substitute_sku)
);

-- 4. WAREHOUSES
CREATE TABLE IF NOT EXISTS public.warehouses (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  supplier_id             UUID NOT NULL REFERENCES public.suppliers(id),
  name                    VARCHAR(100) NOT NULL,
  city                    VARCHAR(100),
  state                   VARCHAR(50),
  latitude                NUMERIC(9,6),
  longitude               NUMERIC(9,6),
  is_active               BOOLEAN NOT NULL DEFAULT TRUE,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. INVENTORY
CREATE TABLE IF NOT EXISTS public.inventory (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  warehouse_id            UUID NOT NULL REFERENCES public.warehouses(id),
  sku                     VARCHAR(50) NOT NULL,
  available_qty           INTEGER NOT NULL DEFAULT 0,
  reserved_qty            INTEGER NOT NULL DEFAULT 0,
  reorder_point           INTEGER,
  last_updated            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (warehouse_id, sku)
);
CREATE INDEX IF NOT EXISTS idx_inventory_sku ON public.inventory(sku);
CREATE INDEX IF NOT EXISTS idx_inventory_warehouse ON public.inventory(warehouse_id);

-- 6. CUSTOMERS (Needs to be created before orders)
CREATE TABLE IF NOT EXISTS public.customers (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  supplier_id             UUID NOT NULL REFERENCES public.suppliers(id),
  name                    VARCHAR(255) NOT NULL,
  tier                    SMALLINT NOT NULL DEFAULT 2,  -- 1 | 2 | 3
  contact_email           VARCHAR(255),
  contact_phone           VARCHAR(20),
  city                    VARCHAR(100),
  state                   VARCHAR(50),
  sla_days                INTEGER,                      -- standard lead time SLA
  penalty_per_day_inr     NUMERIC(12,2),                -- SLA breach penalty
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. ORDERS
CREATE TABLE IF NOT EXISTS public.orders (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  supplier_id             UUID NOT NULL REFERENCES public.suppliers(id),
  customer_id             UUID NOT NULL REFERENCES public.customers(id),
  sku                     VARCHAR(50) NOT NULL,
  quantity_needed         INTEGER NOT NULL,
  quantity_fulfilled      INTEGER NOT NULL DEFAULT 0,
  unit_price_contracted   NUMERIC(12,4),
  deadline_dt             TIMESTAMPTZ NOT NULL,
  urgency_score           NUMERIC(5,2),
  status                  VARCHAR(20) NOT NULL DEFAULT 'PENDING',
  -- PENDING | AGENT_PROCESSING | AWAITING_APPROVAL | EXECUTING | FULFILLED | FAILED
  priority_notes          TEXT,
  sla_penalty_inr         NUMERIC(12,2),
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_orders_supplier_id ON public.orders(supplier_id);
CREATE INDEX IF NOT EXISTS idx_orders_status      ON public.orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_deadline    ON public.orders(deadline_dt);


-- 8. INVENTORY RESERVATIONS
CREATE TABLE IF NOT EXISTS public.inventory_reservations (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  inventory_id            UUID NOT NULL REFERENCES public.inventory(id),
  order_id                UUID NOT NULL REFERENCES public.orders(id),
  reserved_qty            INTEGER NOT NULL,
  priority_score          NUMERIC(5,2) NOT NULL,
  reserved_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at              TIMESTAMPTZ
);

-- 9. EXTERNAL SUPPLIERS
CREATE TABLE IF NOT EXISTS public.external_suppliers (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name                    VARCHAR(255) NOT NULL,
  gstin                   VARCHAR(15),
  gstin_verified          BOOLEAN NOT NULL DEFAULT FALSE,
  city                    VARCHAR(100),
  state                   VARCHAR(50),
  latitude                NUMERIC(9,6),
  longitude               NUMERIC(9,6),
  contact_email           VARCHAR(255),
  contact_phone           VARCHAR(20),
  reliability_score       NUMERIC(4,3) NOT NULL DEFAULT 0.800,
  past_fulfilment_rate    NUMERIC(4,3),               -- % orders fulfilled on time
  avg_response_hours      NUMERIC(6,2),               -- avg hours to confirm order
  is_verified             BOOLEAN NOT NULL DEFAULT FALSE,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. SUPPLIERS CATALOGUE
CREATE TABLE IF NOT EXISTS public.suppliers_catalogue (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  external_supplier_id    UUID NOT NULL REFERENCES public.external_suppliers(id),
  sku                     VARCHAR(50) NOT NULL,
  price_per_unit          NUMERIC(12,4) NOT NULL,
  currency                VARCHAR(5) NOT NULL DEFAULT 'INR',
  available_qty           INTEGER NOT NULL DEFAULT 0,
  moq                     INTEGER NOT NULL DEFAULT 1,   -- minimum order quantity
  lead_time_days          INTEGER NOT NULL,
  lead_time_express_days  INTEGER,
  express_premium_pct     NUMERIC(5,2),                 -- % premium for express
  last_updated            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (external_supplier_id, sku)
);
CREATE INDEX IF NOT EXISTS idx_catalogue_sku ON public.suppliers_catalogue(sku);

-- 11. FULFILMENT PLANS
CREATE TABLE IF NOT EXISTS public.fulfilment_plans (
  id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id                    UUID NOT NULL REFERENCES public.orders(id),
  supplier_id                 UUID NOT NULL REFERENCES public.suppliers(id),
  rank                        SMALLINT NOT NULL,           -- 1 = recommended

  -- Plan summary
  total_cost_inr              NUMERIC(14,2) NOT NULL,
  total_lead_time_days        INTEGER NOT NULL,
  cost_delta_vs_preferred_inr NUMERIC(14,2),
  can_meet_deadline           BOOLEAN NOT NULL,
  confidence_score            NUMERIC(4,3),

  -- Plan breakdown (array of source objects)
  sources_json                JSONB NOT NULL,

  -- Risk flags
  requires_reallocation       BOOLEAN NOT NULL DEFAULT FALSE,
  requires_alt_part           BOOLEAN NOT NULL DEFAULT FALSE,
  sla_impact_order_ids        JSONB,                        -- orders affected by reallocation
  risk_summary                TEXT,

  -- Explanation
  agent_explanation           TEXT NOT NULL,                -- plain language reasoning

  -- Approval
  requires_human_approval     BOOLEAN NOT NULL DEFAULT FALSE,
  approved_by                 VARCHAR(100),
  approved_at                 TIMESTAMPTZ,
  approval_notes              TEXT,
  rejected_reason             TEXT,

  -- Execution
  status                      VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
  -- DRAFT | APPROVED | REJECTED | EXECUTING | EXECUTED | FAILED
  executed_at                 TIMESTAMPTZ,

  -- Claim augmentation
  claim_augmentation_inr      NUMERIC(14,2) DEFAULT 0,
  augmented_breach_event_id   UUID REFERENCES public.breach_events(id),

  created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_fulfilment_plans_order_id ON public.fulfilment_plans(order_id);
CREATE INDEX IF NOT EXISTS idx_fulfilment_plans_status   ON public.fulfilment_plans(status);

-- 12. AGENT REASONING LOG
CREATE TABLE IF NOT EXISTS public.agent_reasoning_log (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id                UUID NOT NULL REFERENCES public.orders(id),
  fulfilment_plan_id      UUID REFERENCES public.fulfilment_plans(id),
  step_number             SMALLINT NOT NULL,
  tool_name               VARCHAR(50) NOT NULL,
  tool_input_json         JSONB,
  tool_output_json        JSONB,
  reasoning_text          TEXT,                           -- Gemini's reasoning for this step
  duration_ms             INTEGER,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_agent_log_order_id ON public.agent_reasoning_log(order_id);

-- 13. LOGISTICS RATE CARD
CREATE TABLE IF NOT EXISTS public.logistics_rate_card (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  from_state              VARCHAR(50) NOT NULL,
  to_state                VARCHAR(50) NOT NULL,
  weight_band_kg          VARCHAR(20) NOT NULL,            -- e.g. "0-50" | "50-500"
  standard_cost_inr       NUMERIC(10,2) NOT NULL,
  standard_days           INTEGER NOT NULL,
  express_cost_inr        NUMERIC(10,2),
  express_days            INTEGER,
  UNIQUE (from_state, to_state, weight_band_kg)
);

-- ENABLE RLS
ALTER TABLE public.compatibility_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.spare_parts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.parts_compatibility ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.warehouses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inventory ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inventory_reservations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.external_suppliers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.suppliers_catalogue ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.fulfilment_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_reasoning_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.logistics_rate_card ENABLE ROW LEVEL SECURITY;

-- SIMPLE RLS POLICIES FOR NOW (Can be tightened later, currently wide open for authenticated or matching supplier_id)

CREATE POLICY warehouses_self ON public.warehouses
  FOR ALL USING (supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid()));

CREATE POLICY inventory_self ON public.inventory
  FOR ALL USING (warehouse_id IN (SELECT id FROM public.warehouses WHERE supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())));

CREATE POLICY customers_self ON public.customers
  FOR ALL USING (supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid()));

CREATE POLICY orders_self ON public.orders
  FOR ALL USING (supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid()));

CREATE POLICY inventory_reservations_self ON public.inventory_reservations
  FOR ALL USING (order_id IN (SELECT id FROM public.orders WHERE supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())));

CREATE POLICY fulfilment_plans_self ON public.fulfilment_plans
  FOR ALL USING (supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid()));

CREATE POLICY agent_reasoning_log_self ON public.agent_reasoning_log
  FOR ALL USING (order_id IN (SELECT id FROM public.orders WHERE supplier_id IN (SELECT id FROM public.suppliers WHERE auth_user_id = auth.uid())));

-- Global read policies for catalogues and static data
CREATE POLICY spare_parts_read_all ON public.spare_parts FOR SELECT USING (true);
CREATE POLICY compatibility_groups_read_all ON public.compatibility_groups FOR SELECT USING (true);
CREATE POLICY parts_compatibility_read_all ON public.parts_compatibility FOR SELECT USING (true);
CREATE POLICY external_suppliers_read_all ON public.external_suppliers FOR SELECT USING (true);
CREATE POLICY suppliers_catalogue_read_all ON public.suppliers_catalogue FOR SELECT USING (true);
CREATE POLICY logistics_rate_card_read_all ON public.logistics_rate_card FOR SELECT USING (true);

-- End of Phase 2 Schema

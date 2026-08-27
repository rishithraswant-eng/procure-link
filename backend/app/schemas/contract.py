from typing import Optional, Dict, List, Any
from pydantic import BaseModel, Field
from datetime import datetime, date

class PVCFormulaSchema(BaseModel):
    pvc_clause_present: bool = True
    pvc_clause_type: Optional[str] = Field(default="A", description="Template A-F classification")
    commodity_index: Optional[str] = Field(default="MCX_STEEL_HRC", description="Commodity benchmark")
    baseline_price: Optional[float] = Field(default=None, description="Base benchmark price")
    baseline_price_date: Optional[str] = Field(default=None, description="Base date YYYY-MM-DD")
    threshold_pct: Optional[float] = Field(default=0.05, description="Min percentage trigger e.g. 0.05 for 5%")
    threshold_absolute: Optional[float] = None
    adjustment_formula_text: Optional[str] = Field(default=None, description="Raw text of adjustment equation")
    adjustment_frequency: Optional[str] = Field(default="MONTHLY", description="MONTHLY | QUARTERLY | ANNUAL | EVENT")
    cap_pct: Optional[float] = Field(default=0.10, description="Cap percentage e.g. 0.10 for 10%")
    cap_absolute: Optional[float] = None
    notice_period_days: Optional[int] = Field(default=14, description="Days notice required")
    dispute_mechanism: Optional[str] = Field(default="ARBITRATION", description="ARBITRATION | COURT | BUYER_DECIDES")
    baseline_price_source: Optional[str] = Field(default="MCX_HISTORICAL", description="Source of base index price")
    raw_clause_text: Optional[str] = Field(default="", description="Original clause text extracted")

class FieldConfidenceSchema(BaseModel):
    field_confidence_scores: Dict[str, float] = Field(
        default_factory=lambda: {
            "commodity_index": 0.95,
            "baseline_price": 0.90,
            "threshold_pct": 0.88,
            "adjustment_frequency": 0.92,
            "cap_pct": 0.85,
            "notice_period_days": 0.80,
            "dispute_mechanism": 0.90
        }
    )
    flagged_fields: List[str] = Field(default_factory=list)
    validation_notes: Optional[str] = "All required fields parsed successfully."

class ContractUploadResponse(BaseModel):
    contract_id: str
    supplier_id: str
    buyer_company_name: str
    status: str
    message: str

class DimensionScore(BaseModel):
    score: int = Field(ge=1, le=5)
    weight: str = Field(pattern="^(high|medium)$")
    weight_factor: float
    weighted_score: float
    explanation: str
    redline_text: Optional[str] = None

class FairnessBreakdownSchema(BaseModel):
    index_specificity: DimensionScore
    adjustment_frequency: DimensionScore
    cap_structure: DimensionScore
    notice_period: DimensionScore
    dispute_resolution: DimensionScore

class ContractAnalysisResponse(BaseModel):
    id: str
    supplier_id: str
    buyer_company_name: str
    raw_pdf_path: Optional[str] = None
    extraction_status: str
    extraction_quality_score: float
    extraction_method: str
    pvc_clause_present: bool
    pvc_clause_type: Optional[str] = None
    pvc_formula_json: Optional[PVCFormulaSchema] = None
    fairness_score_total: float
    fairness_breakdown: Optional[FairnessBreakdownSchema] = None
    negotiation_brief_pdf_path: Optional[str] = None
    flagged_fields: List[str] = Field(default_factory=list)
    created_at: str

from typing import Dict, Any, Tuple
from app.schemas.contract import PVCFormulaSchema, FairnessBreakdownSchema, DimensionScore

def calculate_fairness_score(pvc: PVCFormulaSchema) -> Tuple[float, FairnessBreakdownSchema]:
    """
    Calculates weighted fairness score /25 across 5 dimensions:
    - Index Specificity (high weight: 1.2x)
    - Adjustment Frequency (high weight: 1.2x)
    - Notice Period (high weight: 1.2x)
    - Cap Structure (medium weight: 0.7x)
    - Dispute Resolution (medium weight: 0.7x)
    """
    
    # 1. Index Specificity
    idx_str = (pvc.commodity_index or "").upper()
    if any(k in idx_str for k in ["MCX", "LME", "BRENT", "ICIS", "PLATTS", "NCDEX"]):
        s_index = 5
        exp_index = f"Uses verifiable public benchmark ({pvc.commodity_index}). High transparency."
        redline_index = None
    elif idx_str and idx_str != "NONE":
        s_index = 3
        exp_index = "Refers to broad commodity category. Specify exact public index ticker (e.g. MCX_STEEL_HRC)."
        redline_index = "Replace 'prevailing market steel price' with 'MCX Steel HRC Monthly Settlement Index (MCX_STEEL_HRC)'."
    else:
        s_index = 1
        exp_index = "Vague or missing index reference. Extreme risk of unilateral buyer pricing."
        redline_index = "The Baseline Price shall be strictly tied to the MCX Steel HRC Official Monthly Closing Price."

    # 2. Adjustment Frequency
    freq_str = (pvc.adjustment_frequency or "MONTHLY").upper()
    if freq_str in ["MONTHLY", "EVENT", "BIWEEKLY"]:
        s_freq = 5
        exp_freq = f"Adjustments occur {freq_str.lower()}. Protects supplier margin against volatile spikes."
        redline_freq = None
    elif freq_str == "QUARTERLY":
        s_freq = 3
        exp_freq = "Quarterly adjustments lag behind raw material market spikes by up to 90 days."
        redline_freq = "Price adjustments shall be calculated monthly on the 1st business day of each calendar month."
    else:
        s_freq = 1
        exp_freq = "Annual or longer revision frequency forces supplier to absorb raw material inflation."
        redline_freq = "Price revision shall be triggered monthly whenever index moves > 3%."

    # 3. Notice Period
    notice_days = pvc.notice_period_days if pvc.notice_period_days is not None else 14
    if notice_days >= 30:
        s_notice = 5
        exp_notice = f"Notice period of {notice_days} days provides ample operational buffer."
        redline_notice = None
    elif 15 <= notice_days < 30:
        s_notice = 3
        exp_notice = f"Notice period of {notice_days} days is moderate; 30 days is standard."
        redline_notice = "Supplier shall submit price adjustment claim within 30 days of published index revision."
    else:
        s_notice = 1
        exp_notice = f"Unfairly short notice period ({notice_days} days) risks forfeiture of entitlement."
        redline_notice = "Notice of price revision may be submitted within 30 days following the end of the affected billing month."

    # 4. Cap Structure
    cap_pct = pvc.cap_pct
    if cap_pct is None or cap_pct == 0:
        s_cap = 5
        exp_cap = "Uncapped revision allows full recovery during severe commodity hyperinflation."
        redline_cap = None
    elif cap_pct > 0.15:
        s_cap = 3
        exp_cap = f"Cap of {cap_pct*100:.1f}% allows reasonable cost pass-through."
        redline_cap = "Increase maximum price revision cap from current limit to 20% per billing cycle."
    else:
        s_cap = 1
        exp_cap = f"Low revision cap ({cap_pct*100:.1f}%) caps supplier recovery while input costs spike."
        redline_cap = "Remove the 5% revision cap, or increase the ceiling to at least 15% per adjustment."

    # 5. Dispute Resolution
    disp_str = (pvc.dispute_mechanism or "ARBITRATION").upper()
    if disp_str in ["ARBITRATION", "FAST_TRACK_ARBITRATION"]:
        s_dispute = 5
        exp_dispute = "Arbitration mechanism provides binding resolution within defined timeline."
        redline_dispute = None
    elif disp_str == "COURT":
        s_dispute = 2
        exp_dispute = "Court litigation in civil courts takes years to resolve commercial claims."
        redline_dispute = "Disputes shall be referred to expedited arbitration under the Arbitration and Conciliation Act (30-day limit)."
    else:
        s_dispute = 1
        exp_dispute = "Unilateral 'Buyer-Decides' clause leaves supplier without independent recourse."
        redline_dispute = "Any dispute regarding PVC calculation shall be submitted to independent MSME Facilitation Council."

    # Calculate weighted scores
    w_index = s_index * 1.2
    w_freq = s_freq * 1.2
    w_notice = s_notice * 1.2
    w_cap = s_cap * 0.7
    w_dispute = s_dispute * 0.7

    total_score = round(w_index + w_freq + w_notice + w_cap + w_dispute, 2)

    breakdown = FairnessBreakdownSchema(
        index_specificity=DimensionScore(
            score=s_index, weight="high", weight_factor=1.2, weighted_score=w_index,
            explanation=exp_index, redline_text=redline_index
        ),
        adjustment_frequency=DimensionScore(
            score=s_freq, weight="high", weight_factor=1.2, weighted_score=w_freq,
            explanation=exp_freq, redline_text=redline_freq
        ),
        notice_period=DimensionScore(
            score=s_notice, weight="high", weight_factor=1.2, weighted_score=w_notice,
            explanation=exp_notice, redline_text=redline_notice
        ),
        cap_structure=DimensionScore(
            score=s_cap, weight="medium", weight_factor=0.7, weighted_score=w_cap,
            explanation=exp_cap, redline_text=redline_cap
        ),
        dispute_resolution=DimensionScore(
            score=s_dispute, weight="medium", weight_factor=0.7, weighted_score=w_dispute,
            explanation=exp_dispute, redline_text=redline_dispute
        )
    )

    return total_score, breakdown

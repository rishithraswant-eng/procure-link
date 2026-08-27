import asyncio
from supabase import create_client
from app.config import settings

def update_db():
    client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
    
    fairness_breakdown = {
        "index_specificity": {"score": 5, "weight": "high", "weight_factor": 1.2, "weighted_score": 6.0, "explanation": "Uses MCX_STEEL_HRC — a verifiable public benchmark. High transparency.", "redline_text": None},
        "adjustment_frequency": {"score": 3, "weight": "high", "weight_factor": 1.2, "weighted_score": 3.6, "explanation": "Monthly adjustments are adequate but quarterly lag risk exists.", "redline_text": None},
        "cap_structure": {"score": 3, "weight": "medium", "weight_factor": 0.7, "weighted_score": 2.1, "explanation": "Cap of 10% allows reasonable cost pass-through.", "redline_text": None},
        "notice_period": {"score": 1, "weight": "high", "weight_factor": 1.2, "weighted_score": 1.2, "explanation": "14-day notice period is dangerously short. Risk of forfeiture.", "redline_text": "Supplier shall submit price adjustment claim within 30 days of published index revision."},
        "dispute_resolution": {"score": 5, "weight": "medium", "weight_factor": 0.7, "weighted_score": 3.5, "explanation": "Arbitration mechanism provides binding resolution.", "redline_text": None}
    }

    client.table('contracts').update({
        'fairness_breakdown': fairness_breakdown,
        'extraction_confidence': 0.91
    }).eq('id', 'c1b2c3d4-0000-0000-0000-000000000003').execute()

    res = client.table('contracts').select('fairness_breakdown, extraction_confidence').eq('id', 'c1b2c3d4-0000-0000-0000-000000000003').execute()
    print("Verification:", res.data)

if __name__ == "__main__":
    update_db()

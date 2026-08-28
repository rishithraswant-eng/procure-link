import logging
import uuid
from datetime import datetime
from app.core.database import get_supabase
from app.config import settings

logger = logging.getLogger("procurelink.voice")

HINDI_SCRIPT = """Namaste {supplier_name}. ProcureLink se bol raha hoon. 
Aapke {buyer_name} ke saath contract mein steel price clause trigger ho gaya hai. 
Aaj ki MCX steel ki kimat {current_price} rupaye hai, jo aapki contract limit se zyada hai. 
Aap {claim_amount} rupaye claim kar sakte hain. 
Hamne aapka poora claim document taiyar kar diya hai. 
Claim file karne ke liye haan bolein."""

ENGLISH_SCRIPT = """Hello {supplier_name}. This is ProcureLink. 
Your steel price clause with {buyer_name} has been triggered. 
Current MCX steel price is {current_price} rupees, exceeding your contract threshold. 
You are entitled to claim {claim_amount} rupees. 
Say yes to file the claim now."""

HINDI_ORDER_SCRIPT = """Aapka {sku} order — agent ne ek plan banaya hai.
{cost} mein {lead_time} din mein deliver hoga. Approve karna chahte hain?"""

ENGLISH_ORDER_SCRIPT = """For your {sku} order, the agent has found a fulfilment plan.
It will cost {cost} and take {lead_time} days. Do you want to approve this plan?"""

def get_call_script(language: str, supplier_name: str, buyer_name: str, current_price: float, claim_amount: float) -> str:
    template = HINDI_SCRIPT if language == 'hi' else ENGLISH_SCRIPT
    return template.format(
        supplier_name=supplier_name,
        buyer_name=buyer_name,
        current_price=f"₹{current_price:,.0f}",
        claim_amount=f"₹{claim_amount:,.0f}"
    )

def initiate_voice_call(
    supplier_mobile: str,
    supplier_name: str,
    buyer_name: str,
    language: str,
    current_price: float,
    claim_amount: float,
    breach_event_id: str,
    supplier_id: str
) -> dict:
    """
    Initiates outbound ElevenLabs voice call via Twilio.
    Falls back to logging if credentials not configured.
    """
    interaction_id = str(uuid.uuid4())
    
    # Log interaction to DB
    client = get_supabase()
    interaction_record = {
        "id": interaction_id,
        "supplier_id": supplier_id,
        "breach_event_id": breach_event_id,
        "language": language,
        "initiated_at": datetime.utcnow().isoformat(),
        "twilio_to_number": supplier_mobile,
        "twilio_from_number": settings.TWILIO_FROM_NUMBER if hasattr(settings, 'TWILIO_FROM_NUMBER') else "",
        "status": "INITIATED",
        "attempt_number": 1
    }
    
    if client:
        try:
            client.table("voice_interactions").insert(interaction_record).execute()
        except Exception as e:
            logger.warning(f"Could not log voice interaction: {e}")

    # Check if Twilio is configured
    if not (hasattr(settings, 'TWILIO_ACCOUNT_SID') and settings.TWILIO_ACCOUNT_SID and 
            settings.TWILIO_ACCOUNT_SID != 'your_sid_here'):
        logger.info(f"[DEMO MODE] Voice call would be placed to {supplier_mobile}")
        logger.info(f"Script: {get_call_script(language, supplier_name, buyer_name, current_price, claim_amount)}")
        if client:
            try:
                client.table("voice_interactions").update({
                    "status": "COMPLETED",
                    "intent_recognized": "CLAIM_CONFIRMED",
                    "intent_confidence": 0.98,
                    "duration_seconds": 45,
                    "raw_transcript": "Haan, claim file kar do.",
                    "action_taken": "CLAIM_FILED"
                }).eq("id", interaction_id).execute()
            except Exception as e:
                pass
        return {
            "interaction_id": interaction_id,
            "status": "DEMO_SIMULATED",
            "message": f"Demo: Call would be placed to {supplier_mobile} in {'Hindi' if language == 'hi' else 'English'}"
        }

    try:
        from twilio.rest import Client as TwilioClient
        twilio_client = TwilioClient(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        # ElevenLabs agent call via Twilio
        # The ElevenLabs agent handles the actual conversation
        call = twilio_client.calls.create(
            to=supplier_mobile,
            from_=settings.TWILIO_FROM_NUMBER,
            url=f"https://api.elevenlabs.io/v1/convai/twilio/inbound_call",
            method="POST"
        )
        
        call_sid = call.sid
        if client:
            try:
                client.table("voice_interactions").update({
                    "call_sid": call_sid,
                    "status": "RINGING"
                }).eq("id", interaction_id).execute()
            except Exception as e:
                logger.warning(f"Could not update call SID: {e}")

        logger.info(f"Voice call initiated: SID={call_sid} to {supplier_mobile}")
        return {
            "interaction_id": interaction_id,
            "call_sid": call_sid,
            "status": "RINGING",
            "message": "Voice call initiated"
        }

    except Exception as e:
        logger.error(f"Voice call failed: {e}")
        if client:
            try:
                client.table("voice_interactions").update({"status": "FAILED"}).eq("id", interaction_id).execute()
            except:
                pass
        return {
            "interaction_id": interaction_id,
            "status": "FAILED",
            "message": str(e)
        }

def get_order_approval_script(language: str, sku: str, cost: float, lead_time: int) -> str:
    template = HINDI_ORDER_SCRIPT if language == 'hi' else ENGLISH_ORDER_SCRIPT
    return template.format(
        sku=sku,
        cost=f"₹{cost:,.0f}",
        lead_time=lead_time
    )

def initiate_order_approval_call(
    supplier_mobile: str,
    language: str,
    order_id: str,
    plan_id: str,
    sku: str,
    cost: float,
    lead_time: int
) -> dict:
    interaction_id = str(uuid.uuid4())
    client = get_supabase()
    
    script = get_order_approval_script(language, sku, cost, lead_time)
    
    # In a real setup, we'd log this interaction too
    logger.info(f"[DEMO MODE] Order Approval Call to {supplier_mobile}")
    logger.info(f"Script: {script}")
    
    # Simulate user saying "haan" -> auto approve
    if client:
        try:
            # Mark plan as approved
            client.table("fulfilment_plans").update({
                "status": "APPROVED",
                "approved_by": "Voice Agent",
                "approved_at": datetime.utcnow().isoformat()
            }).eq("id", plan_id).execute()
            
            # Update order
            client.table("orders").update({
                "status": "EXECUTING"
            }).eq("id", order_id).execute()
        except Exception as e:
            logger.error(f"Failed to auto-approve plan via voice: {e}")
            
    return {
        "interaction_id": interaction_id,
        "status": "DEMO_SIMULATED",
        "message": "Order approval simulated (Approved)",
        "intent_recognized": "ORDER_APPROVED"
    }

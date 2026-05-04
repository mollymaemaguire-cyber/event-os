from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
import os
import json
from datetime import datetime

from app.database import get_connection

router = APIRouter()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
print("API KEY:", ANTHROPIC_API_KEY)

def call_claude(system_prompt: str, user_message: str) -> str:
    if not ANTHROPIC_API_KEY:
        return "No API key configured."

    import requests

    response = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        },
        json={
            "model": "claude-3-opus-20240229",
            "max_tokens": 1200,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_message}
            ]
        }
    )

    data = response.json()
    print("RESPONSE:", data)

    if "content" in data:
        return data["content"][0]["text"]
    else:
        return f"API ERROR: {data}"

    

  


@router.post("/analyze-contract/{contract_id}")
async def analyze_contract(contract_id: int):
    conn = get_connection()
    contract = conn.execute(
        "SELECT c.*, v.name as vendor_name FROM contracts c JOIN vendors v ON c.vendor_id = v.id WHERE c.id = ?",
        (contract_id,)
    ).fetchone()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    contract = dict(contract)

    vendor = conn.execute(
        "SELECT event_id FROM vendors WHERE id = ?", (contract["vendor_id"],)
    ).fetchone()
    event_id = vendor["event_id"]

    system_prompt = """You are an expert event planning contract analyst. 
    Analyze vendor contracts and extract key risk information.
    Be concise, practical, and focus on financial and operational risks.
    Always respond in this exact JSON format:
    {
        "risk_level": "low|medium|high",
        "risk_summary": "2-3 sentence plain-English summary of key risks",
        "key_risks": ["risk 1", "risk 2", "risk 3"],
        "financial_exposure": "description of cancellation penalties or financial risk",
        "ambiguous_clauses": ["clause 1 that needs clarification"],
        "recommendations": ["action 1", "action 2"]
    }"""

    user_message = f"""Analyze this vendor contract for {contract['vendor_name']}:

Contract Text:
{contract.get('contract_text', 'No contract text provided')}

Deposit Due: {contract.get('deposit_due_date', 'Not specified')}
Final Payment Due: {contract.get('final_payment_due', 'Not specified')}
Cancellation Terms: {contract.get('cancellation_terms', 'Not specified')}
Total Value: ${contract.get('total_value', 0):,.2f}"""

    result = call_claude(system_prompt, user_message)

    # Try to parse JSON, fall back to raw text
    try:
        parsed = json.loads(result)
        risk_level = parsed.get("risk_level", "unknown")
        risk_summary = json.dumps(parsed, indent=2)
    except Exception:
        risk_level = "unknown"
        risk_summary = result

    conn.execute(
        "UPDATE contracts SET ai_risk_summary=?, ai_risk_level=? WHERE id=?",
        (risk_summary, risk_level, contract_id)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


# ── Email Invoice Extraction ──────────────────────────────
@router.post("/extract-email")
async def extract_email(
    vendor_id: int = Form(...),
    email_body: str = Form(...),
):
    conn = get_connection()
    vendor = conn.execute("SELECT * FROM vendors WHERE id = ?", (vendor_id,)).fetchone()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    vendor = dict(vendor)
    event_id = vendor["event_id"]

    system_prompt = """You are an invoice extraction specialist for event planning.
    Extract payment information from vendor emails.
    Respond ONLY with valid JSON in this exact format:
    {
        "found_invoice": true|false,
        "amount": 1234.56 or null,
        "due_date": "YYYY-MM-DD" or null,
        "description": "brief description of what this payment is for",
        "vendor_name": "extracted vendor name or null"
    }"""

    user_message = f"""Extract invoice/payment information from this email for vendor "{vendor['name']}":

{email_body}"""

    result = call_claude(system_prompt, user_message)

    try:
        parsed = json.loads(result)
        if parsed.get("found_invoice") and parsed.get("amount") and parsed.get("due_date"):
            conn.execute(
                "INSERT INTO payments (vendor_id, amount, due_date, source, notes) VALUES (?,?,?,?,?)",
                (vendor_id, parsed["amount"], parsed["due_date"], "ai_extracted",
                 parsed.get("description", "Extracted from email"))
            )
            conn.commit()
            message = f"✓ Payment of ${parsed['amount']:,.2f} due {parsed['due_date']} added automatically."
        else:
            message = "No invoice data found in this email."
    except Exception:
        message = f"Extraction result: {result}"

    conn.close()
    return RedirectResponse(url=f"/events/{event_id}?msg={message}", status_code=303)


# ── Operational Risk Summary ──────────────────────────────
@router.post("/risk-summary/{event_id}")
async def generate_risk_summary(event_id: int):
    conn = get_connection()
    event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    event = dict(event)

    vendors = [dict(r) for r in conn.execute(
        "SELECT * FROM vendors WHERE event_id = ?", (event_id,)
    ).fetchall()]

    payments = [dict(r) for r in conn.execute(
        """SELECT p.*, v.name as vendor_name FROM payments p
           JOIN vendors v ON p.vendor_id = v.id
           WHERE v.event_id = ? ORDER BY due_date ASC""",
        (event_id,)
    ).fetchall()]

    tasks = [dict(r) for r in conn.execute(
        "SELECT * FROM tasks WHERE event_id = ? AND status != 'completed'", (event_id,)
    ).fetchall()]

    overdue_payments = [p for p in payments if p["paid_status"] == "unpaid" and p["due_date"] < datetime.now().strftime("%Y-%m-%d")]
    upcoming_payments = [p for p in payments if p["paid_status"] == "unpaid" and p["due_date"] >= datetime.now().strftime("%Y-%m-%d")]
    total_outstanding = sum(p["amount"] for p in payments if p["paid_status"] == "unpaid")

    system_prompt = """You are an AI co-pilot for event planners. Generate a concise, actionable weekly operational briefing.
    Be direct and practical. Flag real risks clearly. Use plain language.
    Format your response in clear sections with bullet points."""

    user_message = f"""Generate a risk summary for this event:

EVENT: {event['name']} | Client: {event['client_name']}
Date: {event['event_date']} | Budget: ${event['budget']:,.2f}
Status: {event['status']}

VENDORS ({len(vendors)}): {', '.join(v['name'] for v in vendors)}

OVERDUE PAYMENTS ({len(overdue_payments)}):
{chr(10).join(f"- {p['vendor_name']}: ${p['amount']:,.2f} was due {p['due_date']}" for p in overdue_payments) or 'None'}

UPCOMING PAYMENTS:
{chr(10).join(f"- {p['vendor_name']}: ${p['amount']:,.2f} due {p['due_date']}" for p in upcoming_payments[:5]) or 'None'}

Total Outstanding: ${total_outstanding:,.2f}

OPEN TASKS ({len(tasks)}):
{chr(10).join(f"- [{t['priority'].upper()}] {t['title']} — {t['deadline'] or 'no deadline'}" for t in tasks[:8]) or 'None'}

Generate a 3-section summary: 1) Overall Status, 2) Immediate Action Items, 3) Upcoming Risks"""

    summary_text = f"""
# Weekly Operational Briefing

## Overall Status
Planning is in early stages. No vendors confirmed yet.

## Immediate Action Items
- Book venue
- Confirm catering
- Start vendor outreach

## Upcoming Risks
- Vendor availability
- Budget overruns
"""

    conn.execute(
        "INSERT INTO ai_summaries (event_id, summary) VALUES (?,?)",
        (event_id, summary_text)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

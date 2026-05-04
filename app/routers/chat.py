from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from datetime import date
import json
import os

from app.database import get_connection

router = APIRouter()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


def call_claude_chat(messages: list, system: str) -> str:
    if not ANTHROPIC_API_KEY:
        return json.dumps({
            "message": "No API key configured. Set ANTHROPIC_API_KEY to enable the AI assistant.",
            "actions": []
        })
    import urllib.request
    import json as _json

    payload = _json.dumps({
        "model": "claude-opus-4-6",
        "max_tokens": 2048,
        "system": system,
        "messages": messages
    }).encode()

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = _json.loads(resp.read())
            return data["content"][0]["text"]
    except Exception as e:
        return _json.dumps({"message": f"AI error: {str(e)}", "actions": []})


def get_system_prompt(context: dict) -> str:
    today = str(date.today())
    event_info = ""
    if context.get("event_id"):
        event_info = f"""
Current event context:
- Event ID: {context['event_id']}
- Event Name: {context.get('event_name', 'Unknown')}
- Client: {context.get('client_name', 'Unknown')}
- Event Date: {context.get('event_date', 'Unknown')}
- Budget: ${context.get('budget', 0):,.2f}
"""

    events_list = ""
    if context.get("all_events"):
        events_list = "All events in system:\n"
        for ev in context["all_events"]:
            events_list += f"  - ID {ev['id']}: {ev['name']} ({ev['client_name']}, {ev['event_date']})\n"

    return f"""You are an AI co-pilot assistant built into Event OS, a wedding and event planning management system.
Today's date is {today}.

{event_info}
{events_list}

Your job is to help event planners create and manage events, vendors, contracts, payments, and tasks by interpreting their natural language requests.

You MUST respond with valid JSON only — no markdown, no explanation outside the JSON. Use this exact structure:
{{
  "message": "A warm, helpful response to the user (1-3 sentences, conversational)",
  "actions": [
    {{
      "type": "create_event" | "create_vendor" | "create_payment" | "create_task" | "create_contract" | "mark_payment_paid" | "update_event_status" | "none",
      "data": {{ ... }}
    }}
  ]
}}

Action data schemas:

create_event:
  name (string, required), client_name (string, required), event_date (string YYYY-MM-DD, required),
  budget (float, default 0), status (string: planning/confirmed, default "planning"), notes (string, optional)

create_vendor:
  event_id (int, required — use current event if in context, or infer from name),
  name (string, required), category (string: Catering/Photography/Videography/Venue/Music - DJ/Florist/Transportation/Decor/Officiant/Hair & Makeup/Cake & Desserts/Stationery/Audio - Visual/Other),
  email (string, optional), phone (string, optional)

create_payment:
  vendor_id (int, required — must be an existing vendor ID, infer from context),
  amount (float, required), due_date (string YYYY-MM-DD, required),
  paid_status (string: unpaid/paid, default "unpaid"), notes (string, optional)

create_task:
  event_id (int, required), title (string, required),
  category (string: Logistics/Vendor/Client/Financial/Creative/Admin/Day-of),
  deadline (string YYYY-MM-DD, optional), priority (string: low/medium/high, default "medium"),
  notes (string, optional)

create_contract:
  vendor_id (int, required), contract_text (string, optional),
  deposit_due_date (string YYYY-MM-DD, optional), final_payment_due (string YYYY-MM-DD, optional),
  cancellation_terms (string, optional), total_value (float, default 0)

mark_payment_paid:
  payment_id (int, required)

update_event_status:
  event_id (int, required), status (string: planning/confirmed/completed/cancelled)

Rules:
- You can return MULTIPLE actions in one response (e.g. create a vendor AND create payments for it)
- Always be warm and helpful in your message
- If the user asks to create something but you're missing a required field, ask for it and return "actions": []
- If the user asks for something outside your capabilities, explain kindly and return "actions": []
- Infer reasonable defaults (e.g. "next month" = first of next month, "high season" categories, etc.)
- When creating a vendor with payments, create the vendor first (the frontend will handle sequencing)
- Never fabricate IDs — only use IDs from the context provided
- If asked what you can do, list your capabilities clearly
"""


def execute_actions(actions: list, context: dict) -> dict:
    """Execute DB actions and return results with new IDs."""
    conn = get_connection()
    results = []
    # Track newly created vendor IDs so subsequent payment actions can reference them
    created_vendors = {}  # index -> vendor_id

    for i, action in enumerate(actions):
        atype = action.get("type")
        data = action.get("data", {})

        try:
            if atype == "create_event":
                cursor = conn.execute(
                    "INSERT INTO events (name, client_name, event_date, budget, status, notes) VALUES (?,?,?,?,?,?)",
                    (data["name"], data["client_name"], data["event_date"],
                     data.get("budget", 0), data.get("status", "planning"), data.get("notes"))
                )
                conn.commit()
                results.append({"type": atype, "id": cursor.lastrowid, "name": data["name"]})

            elif atype == "create_vendor":
                event_id = data.get("event_id") or context.get("event_id")
                if not event_id:
                    results.append({"type": atype, "error": "No event context — please navigate to an event first"})
                    continue
                cursor = conn.execute(
                    "INSERT INTO vendors (name, category, email, phone, event_id) VALUES (?,?,?,?,?)",
                    (data["name"], data.get("category", "Other"),
                     data.get("email"), data.get("phone"), event_id)
                )
                conn.commit()
                vid = cursor.lastrowid
                created_vendors[i] = vid
                results.append({"type": atype, "id": vid, "name": data["name"]})

            elif atype == "create_payment":
                vendor_id = data.get("vendor_id")
                # Allow referencing a vendor created earlier in this batch by action index
                if not vendor_id and created_vendors:
                    vendor_id = list(created_vendors.values())[-1]
                if not vendor_id:
                    results.append({"type": atype, "error": "Could not determine vendor for payment"})
                    continue
                cursor = conn.execute(
                    "INSERT INTO payments (vendor_id, amount, due_date, paid_status, source, notes) VALUES (?,?,?,?,?,?)",
                    (vendor_id, data["amount"], data["due_date"],
                     data.get("paid_status", "unpaid"), "ai_assistant", data.get("notes"))
                )
                conn.commit()
                results.append({"type": atype, "id": cursor.lastrowid, "amount": data["amount"]})

            elif atype == "create_task":
                event_id = data.get("event_id") or context.get("event_id")
                if not event_id:
                    results.append({"type": atype, "error": "No event context"})
                    continue
                cursor = conn.execute(
                    "INSERT INTO tasks (event_id, title, category, deadline, status, priority, notes) VALUES (?,?,?,?,?,?,?)",
                    (event_id, data["title"], data.get("category", "Logistics"),
                     data.get("deadline"), "pending", data.get("priority", "medium"), data.get("notes"))
                )
                conn.commit()
                results.append({"type": atype, "id": cursor.lastrowid, "title": data["title"]})

            elif atype == "create_contract":
                vendor_id = data.get("vendor_id")
                if not vendor_id and created_vendors:
                    vendor_id = list(created_vendors.values())[-1]
                if not vendor_id:
                    results.append({"type": atype, "error": "No vendor ID for contract"})
                    continue
                conn.execute("DELETE FROM contracts WHERE vendor_id = ?", (vendor_id,))
                cursor = conn.execute(
                    "INSERT INTO contracts (vendor_id, contract_text, deposit_due_date, final_payment_due, cancellation_terms, total_value) VALUES (?,?,?,?,?,?)",
                    (vendor_id, data.get("contract_text"), data.get("deposit_due_date"),
                     data.get("final_payment_due"), data.get("cancellation_terms"), data.get("total_value", 0))
                )
                conn.commit()
                results.append({"type": atype, "id": cursor.lastrowid})

            elif atype == "mark_payment_paid":
                conn.execute(
                    "UPDATE payments SET paid_status='paid', paid_date=? WHERE id=?",
                    (str(date.today()), data["payment_id"])
                )
                conn.commit()
                results.append({"type": atype, "id": data["payment_id"]})

            elif atype == "update_event_status":
                event_id = data.get("event_id") or context.get("event_id")
                conn.execute("UPDATE events SET status=? WHERE id=?", (data["status"], event_id))
                conn.commit()
                results.append({"type": atype, "status": data["status"]})

            elif atype == "none":
                results.append({"type": "none"})

        except Exception as e:
            results.append({"type": atype, "error": str(e)})

    conn.close()
    return results


@router.post("/chat")
async def chat(request: Request):
    body = await request.json()
    messages = body.get("messages", [])
    context = body.get("context", {})

    # Load live DB context
    conn = get_connection()
    all_events = [dict(r) for r in conn.execute("SELECT id, name, client_name, event_date, budget FROM events").fetchall()]
    context["all_events"] = all_events

    if context.get("event_id"):
        event = conn.execute("SELECT * FROM events WHERE id=?", (context["event_id"],)).fetchone()
        if event:
            context.update(dict(event))
        vendors = [dict(r) for r in conn.execute(
            "SELECT * FROM vendors WHERE event_id=?", (context["event_id"],)
        ).fetchall()]
        context["vendors"] = vendors

        for v in vendors:
            payments = [dict(r) for r in conn.execute(
                "SELECT * FROM payments WHERE vendor_id=?", (v["id"],)
            ).fetchall()]
            v["payments"] = payments

    conn.close()

    system = get_system_prompt(context)
    raw = call_claude_chat(messages, system)

    try:
        parsed = json.loads(raw)
    except Exception:
        # Try to extract JSON from response
        import re
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group())
            except Exception:
                parsed = {"message": raw, "actions": []}
        else:
            parsed = {"message": raw, "actions": []}

    ai_message = parsed.get("message", "Done.")
    actions = parsed.get("actions", [])

    # Execute actions
    action_results = []
    if actions:
        action_results = execute_actions(actions, context)

    # Determine if page should reload
    needs_reload = any(
        r.get("type") not in ("none", None) and "error" not in r
        for r in action_results
    )

    return JSONResponse({
        "message": ai_message,
        "actions": action_results,
        "needs_reload": needs_reload,
    })

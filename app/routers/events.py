from fastapi import APIRouter, Request, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from typing import Optional
import json

from app.database import get_connection
from app.models import EventCreate, EventUpdate

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def _get_event(conn, event_id: int):
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Event not found")
    return dict(row)


# ── Dashboard ─────────────────────────────────────────────
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    conn = get_connection()
    events = [dict(r) for r in conn.execute(
        "SELECT * FROM events ORDER BY event_date ASC"
    ).fetchall()]

    # Enrich each event with financial summary
    for ev in events:
        payments = conn.execute(
            """SELECT SUM(amount) as total, 
               SUM(CASE WHEN paid_status='paid' THEN amount ELSE 0 END) as paid
               FROM payments p
               JOIN vendors v ON p.vendor_id = v.id
               WHERE v.event_id = ?""",
            (ev["id"],)
        ).fetchone()
        ev["total_owed"] = payments["total"] or 0
        ev["total_paid"] = payments["paid"] or 0
        ev["outstanding"] = ev["total_owed"] - ev["total_paid"]

        # Overdue payments
        overdue = conn.execute(
            """SELECT COUNT(*) as cnt FROM payments p
               JOIN vendors v ON p.vendor_id = v.id
               WHERE v.event_id = ? AND paid_status='unpaid'
               AND due_date < date('now')""",
            (ev["id"],)
        ).fetchone()
        ev["overdue_count"] = overdue["cnt"]

    # Global stats
    stats = {
        "total_events": len(events),
        "active_events": sum(1 for e in events if e["status"] in ("planning", "confirmed")),
        "total_outstanding": sum(e["outstanding"] for e in events),
        "total_overdue": sum(e["overdue_count"] for e in events),
    }

    conn.close()
    return templates.TemplateResponse("pages/dashboard.html", {
        "request": request,
        "events": events,
        "stats": stats,
    })


# ── List / Create ────────────────────────────────────────
@router.get("/", response_class=HTMLResponse)
async def list_events(request: Request):
    conn = get_connection()
    events = [dict(r) for r in conn.execute(
        "SELECT * FROM events ORDER BY event_date ASC"
    ).fetchall()]
    conn.close()
    return templates.TemplateResponse("pages/events_list.html", {
        "request": request,
        "events": events,
    })


@router.post("/create")
async def create_event(
    request: Request,
    name: str = Form(...),
    client_name: str = Form(...),
    event_date: str = Form(...),
    budget: float = Form(0),
    status: str = Form("planning"),
    notes: str = Form(""),
):
    conn = get_connection()
    conn.execute(
        "INSERT INTO events (name, client_name, event_date, budget, status, notes) VALUES (?,?,?,?,?,?)",
        (name, client_name, event_date, budget, status, notes or None)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url="/events/", status_code=303)


# ── Detail ───────────────────────────────────────────────
@router.get("/{event_id}", response_class=HTMLResponse)
async def event_detail(request: Request, event_id: int):
    conn = get_connection()
    event = _get_event(conn, event_id)

    vendors = [dict(r) for r in conn.execute(
        "SELECT * FROM vendors WHERE event_id = ?", (event_id,)
    ).fetchall()]

    for v in vendors:
        payments = [dict(r) for r in conn.execute(
            "SELECT * FROM payments WHERE vendor_id = ? ORDER BY due_date ASC", (v["id"],)
        ).fetchall()]
        v["payments"] = payments
        contract = conn.execute(
            "SELECT * FROM contracts WHERE vendor_id = ?", (v["id"],)
        ).fetchone()
        v["contract"] = dict(contract) if contract else None

    tasks = [dict(r) for r in conn.execute(
        "SELECT * FROM tasks WHERE event_id = ? ORDER BY deadline ASC", (event_id,)
    ).fetchall()]

    ai_summary = conn.execute(
        "SELECT * FROM ai_summaries WHERE event_id = ? ORDER BY generated_at DESC LIMIT 1",
        (event_id,)
    ).fetchone()

    # Financial summary
    fin = conn.execute(
        """SELECT SUM(amount) as total,
           SUM(CASE WHEN paid_status='paid' THEN amount ELSE 0 END) as paid
           FROM payments p JOIN vendors v ON p.vendor_id = v.id
           WHERE v.event_id = ?""",
        (event_id,)
    ).fetchone()

    financials = {
        "total_owed": fin["total"] or 0,
        "total_paid": fin["paid"] or 0,
        "outstanding": (fin["total"] or 0) - (fin["paid"] or 0),
        "budget": event["budget"],
        "profit": event["budget"] - (fin["total"] or 0),
    }

    from datetime import date
    conn.close()
    return templates.TemplateResponse("pages/event_detail.html", {
        "request": request,
        "event": event,
        "vendors": vendors,
        "tasks": tasks,
        "financials": financials,
        "ai_summary": dict(ai_summary) if ai_summary else None,
        "now": str(date.today()),
    })


# ── Update ───────────────────────────────────────────────
@router.post("/{event_id}/update")
async def update_event(
    event_id: int,
    name: str = Form(...),
    client_name: str = Form(...),
    event_date: str = Form(...),
    budget: float = Form(0),
    status: str = Form("planning"),
    notes: str = Form(""),
):
    conn = get_connection()
    _get_event(conn, event_id)
    conn.execute(
        "UPDATE events SET name=?, client_name=?, event_date=?, budget=?, status=?, notes=? WHERE id=?",
        (name, client_name, event_date, budget, status, notes or None, event_id)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


# ── Delete ───────────────────────────────────────────────
@router.post("/{event_id}/delete")
async def delete_event(event_id: int):
    conn = get_connection()
    _get_event(conn, event_id)
    conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/events/", status_code=303)

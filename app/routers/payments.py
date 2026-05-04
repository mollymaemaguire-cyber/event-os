from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import RedirectResponse

from app.database import get_connection

router = APIRouter()


def _vendor_event_id(conn, vendor_id: int) -> int:
    row = conn.execute("SELECT event_id FROM vendors WHERE id = ?", (vendor_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return row["event_id"]


@router.post("/create")
async def create_payment(
    vendor_id: int = Form(...),
    amount: float = Form(...),
    due_date: str = Form(...),
    paid_status: str = Form("unpaid"),
    paid_date: str = Form(""),
    source: str = Form("manual"),
    notes: str = Form(""),
):
    conn = get_connection()
    event_id = _vendor_event_id(conn, vendor_id)
    conn.execute(
        "INSERT INTO payments (vendor_id, amount, due_date, paid_status, paid_date, source, notes) VALUES (?,?,?,?,?,?,?)",
        (vendor_id, amount, due_date, paid_status, paid_date or None, source, notes or None)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{payment_id}/mark-paid")
async def mark_paid(payment_id: int, paid_date: str = Form("")):
    conn = get_connection()
    row = conn.execute(
        "SELECT vendor_id FROM payments WHERE id = ?", (payment_id,)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Payment not found")
    event_id = _vendor_event_id(conn, row["vendor_id"])
    from datetime import date
    conn.execute(
        "UPDATE payments SET paid_status='paid', paid_date=? WHERE id=?",
        (paid_date or str(date.today()), payment_id)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{payment_id}/delete")
async def delete_payment(payment_id: int):
    conn = get_connection()
    row = conn.execute(
        "SELECT vendor_id FROM payments WHERE id = ?", (payment_id,)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Payment not found")
    event_id = _vendor_event_id(conn, row["vendor_id"])
    conn.execute("DELETE FROM payments WHERE id = ?", (payment_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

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
async def create_contract(
    vendor_id: int = Form(...),
    contract_text: str = Form(""),
    deposit_due_date: str = Form(""),
    final_payment_due: str = Form(""),
    cancellation_terms: str = Form(""),
    total_value: float = Form(0),
):
    conn = get_connection()
    event_id = _vendor_event_id(conn, vendor_id)

    # Remove existing contract for vendor (one contract per vendor)
    conn.execute("DELETE FROM contracts WHERE vendor_id = ?", (vendor_id,))

    conn.execute(
        """INSERT INTO contracts
           (vendor_id, contract_text, deposit_due_date, final_payment_due, cancellation_terms, total_value)
           VALUES (?,?,?,?,?,?)""",
        (vendor_id, contract_text or None, deposit_due_date or None,
         final_payment_due or None, cancellation_terms or None, total_value)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{contract_id}/update")
async def update_contract(
    contract_id: int,
    contract_text: str = Form(""),
    deposit_due_date: str = Form(""),
    final_payment_due: str = Form(""),
    cancellation_terms: str = Form(""),
    total_value: float = Form(0),
):
    conn = get_connection()
    row = conn.execute(
        "SELECT vendor_id FROM contracts WHERE id = ?", (contract_id,)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Contract not found")
    event_id = _vendor_event_id(conn, row["vendor_id"])

    conn.execute(
        """UPDATE contracts SET contract_text=?, deposit_due_date=?,
           final_payment_due=?, cancellation_terms=?, total_value=? WHERE id=?""",
        (contract_text or None, deposit_due_date or None, final_payment_due or None,
         cancellation_terms or None, total_value, contract_id)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{contract_id}/delete")
async def delete_contract(contract_id: int):
    conn = get_connection()
    row = conn.execute(
        "SELECT vendor_id FROM contracts WHERE id = ?", (contract_id,)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Contract not found")
    event_id = _vendor_event_id(conn, row["vendor_id"])
    conn.execute("DELETE FROM contracts WHERE id = ?", (contract_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

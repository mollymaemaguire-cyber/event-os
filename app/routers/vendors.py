from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import RedirectResponse

from app.database import get_connection

router = APIRouter()


@router.post("/create")
async def create_vendor(
    name: str = Form(...),
    category: str = Form(...),
    email: str = Form(""),
    phone: str = Form(""),
    event_id: int = Form(...),
):
    conn = get_connection()
    conn.execute(
        "INSERT INTO vendors (name, category, email, phone, event_id) VALUES (?,?,?,?,?)",
        (name, category, email or None, phone or None, event_id)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{vendor_id}/update")
async def update_vendor(
    vendor_id: int,
    name: str = Form(...),
    category: str = Form(...),
    email: str = Form(""),
    phone: str = Form(""),
):
    conn = get_connection()
    row = conn.execute("SELECT event_id FROM vendors WHERE id = ?", (vendor_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Vendor not found")
    event_id = row["event_id"]
    conn.execute(
        "UPDATE vendors SET name=?, category=?, email=?, phone=? WHERE id=?",
        (name, category, email or None, phone or None, vendor_id)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{vendor_id}/delete")
async def delete_vendor(vendor_id: int):
    conn = get_connection()
    row = conn.execute("SELECT event_id FROM vendors WHERE id = ?", (vendor_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Vendor not found")
    event_id = row["event_id"]
    conn.execute("DELETE FROM vendors WHERE id = ?", (vendor_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

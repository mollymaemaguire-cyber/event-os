from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import RedirectResponse

from app.database import get_connection

router = APIRouter()


@router.post("/create")
async def create_task(
    event_id: int = Form(...),
    title: str = Form(...),
    category: str = Form(...),
    deadline: str = Form(""),
    status: str = Form("pending"),
    priority: str = Form("medium"),
    notes: str = Form(""),
):
    conn = get_connection()
    conn.execute(
        "INSERT INTO tasks (event_id, title, category, deadline, status, priority, notes) VALUES (?,?,?,?,?,?,?)",
        (event_id, title, category, deadline or None, status, priority, notes or None)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{task_id}/update-status")
async def update_task_status(task_id: int, status: str = Form(...)):
    conn = get_connection()
    row = conn.execute("SELECT event_id FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    event_id = row["event_id"]
    conn.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)


@router.post("/{task_id}/delete")
async def delete_task(task_id: int):
    conn = get_connection()
    row = conn.execute("SELECT event_id FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    event_id = row["event_id"]
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

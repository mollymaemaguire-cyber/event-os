# Event OS
### AI-Augmented Event Planning System

---

## Quick Start

### 1. Install dependencies
```bash
cd event_os
pip install -r requirements.txt
```

### 2. Run the server
```bash
uvicorn main:app --reload
```

### 3. Open in browser
```
http://localhost:8000
```

---

## Enable AI Features

Event OS uses Claude for contract analysis, email extraction, and risk summaries.

Set your Anthropic API key before starting:

**Windows (PowerShell):**
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
uvicorn main:app --reload
```

**Mac / Linux:**
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
uvicorn main:app --reload
```

Get your key at: https://console.anthropic.com

---

## Project Structure

```
event_os/
├── main.py                    # FastAPI app entry point
├── requirements.txt
├── data/
│   └── event_os.db            # SQLite database (auto-created)
└── app/
    ├── database.py            # DB connection + schema init
    ├── models.py              # Pydantic request models
    ├── routers/
    │   ├── events.py          # Event CRUD + dashboard
    │   ├── vendors.py         # Vendor CRUD
    │   ├── contracts.py       # Contract CRUD
    │   ├── payments.py        # Payment CRUD + mark paid
    │   ├── tasks.py           # Task CRUD + status toggle
    │   └── ai_analysis.py     # AI contract, email, risk summary
    ├── static/
    │   ├── css/main.css
    │   └── js/main.js
    └── templates/
        ├── base.html
        └── pages/
            ├── dashboard.html
            ├── events_list.html
            └── event_detail.html
```

---

## Features

### Phase 1 — Data Management
- Create, edit, delete events
- Add vendors with category + contact info
- Full CRUD for all entities

### Phase 2 — Payments & Finance
- Track payments per vendor (amount, due date, status)
- One-click mark as paid
- Financial summary: budget vs owed vs paid vs profit
- Outstanding balance tracking

### Phase 3 — AI Contract Analysis
- Paste contract text → AI extracts risk level, key risks, financial exposure
- Color-coded risk indicators (low / medium / high)
- Recommendations surfaced automatically

### Phase 4 — AI Email Extraction
- Paste vendor email → AI detects invoice language
- Auto-creates payment record with amount + due date

### Phase 5 — AI Risk Summary
- One-click weekly operational briefing per event
- Flags overdue payments, upcoming deadlines, open tasks
- Stored with timestamp, regenerate anytime

---

## API Docs

FastAPI auto-generates interactive docs:
```
http://localhost:8000/docs
```

---

## Database

SQLite database is created automatically at `data/event_os.db` on first run.
Foreign keys are enforced. Cascade deletes clean up related records.

To reset: delete `data/event_os.db` and restart.

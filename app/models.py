from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


# ── Events ──────────────────────────────────────────────
class EventCreate(BaseModel):
    name: str
    client_name: str
    event_date: str
    budget: float = 0
    status: str = "planning"
    notes: Optional[str] = None


class EventUpdate(BaseModel):
    name: Optional[str] = None
    client_name: Optional[str] = None
    event_date: Optional[str] = None
    budget: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


# ── Vendors ─────────────────────────────────────────────
class VendorCreate(BaseModel):
    name: str
    category: str
    email: Optional[str] = None
    phone: Optional[str] = None
    event_id: int


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


# ── Contracts ───────────────────────────────────────────
class ContractCreate(BaseModel):
    vendor_id: int
    contract_text: Optional[str] = None
    deposit_due_date: Optional[str] = None
    final_payment_due: Optional[str] = None
    cancellation_terms: Optional[str] = None
    total_value: float = 0


class ContractUpdate(BaseModel):
    contract_text: Optional[str] = None
    deposit_due_date: Optional[str] = None
    final_payment_due: Optional[str] = None
    cancellation_terms: Optional[str] = None
    total_value: Optional[float] = None


# ── Payments ────────────────────────────────────────────
class PaymentCreate(BaseModel):
    vendor_id: int
    amount: float
    due_date: str
    paid_status: str = "unpaid"
    paid_date: Optional[str] = None
    source: str = "manual"
    notes: Optional[str] = None


class PaymentUpdate(BaseModel):
    amount: Optional[float] = None
    due_date: Optional[str] = None
    paid_status: Optional[str] = None
    paid_date: Optional[str] = None
    notes: Optional[str] = None


# ── Tasks ────────────────────────────────────────────────
class TaskCreate(BaseModel):
    event_id: int
    title: str
    category: str
    deadline: Optional[str] = None
    status: str = "pending"
    priority: str = "medium"
    notes: Optional[str] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    deadline: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    notes: Optional[str] = None


# ── AI ───────────────────────────────────────────────────
class ContractAnalysisRequest(BaseModel):
    contract_id: int


class EmailExtractionRequest(BaseModel):
    email_body: str
    vendor_id: int


class RiskSummaryRequest(BaseModel):
    event_id: int

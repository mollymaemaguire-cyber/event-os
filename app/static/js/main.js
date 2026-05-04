// ── Modal System ───────────────────────────────────────────
function openModal(title, contentHtml) {
  document.getElementById('modal-content').innerHTML =
    `<h2 class="modal-title">${title}</h2>${contentHtml}`;
  document.getElementById('modal-overlay').classList.remove('hidden');
  // focus first input
  setTimeout(() => {
    const first = document.querySelector('#modal-content input, #modal-content textarea, #modal-content select');
    if (first) first.focus();
  }, 50);
}

function closeModal() {
  document.getElementById('modal-overlay').classList.add('hidden');
}

document.getElementById('modal-overlay')?.addEventListener('click', function(e) {
  if (e.target === this) closeModal();
});

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') closeModal();
});

// ── Vendor Accordion ───────────────────────────────────────
function toggleVendor(id) {
  const body = document.getElementById('vendor-body-' + id);
  const chevron = document.getElementById('chevron-' + id);
  const isOpen = body.classList.toggle('open');
  if (chevron) chevron.style.transform = isOpen ? 'rotate(180deg)' : '';
}

// ── Confirm Delete ─────────────────────────────────────────
function confirmDelete(formId, message) {
  if (confirm(message || 'Are you sure?')) {
    document.getElementById(formId).submit();
  }
}

// ── Add Event ──────────────────────────────────────────────
function showAddEvent() {
  openModal('New Event', `
    <form method="POST" action="/events/create">
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Event Name</label>
          <input name="name" class="form-control" required placeholder="The Harrison Wedding">
        </div>
        <div class="form-group">
          <label class="form-label">Client Name</label>
          <input name="client_name" class="form-control" required placeholder="Emily & James Harrison">
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Event Date</label>
          <input name="event_date" type="date" class="form-control" required>
        </div>
        <div class="form-group">
          <label class="form-label">Budget ($)</label>
          <input name="budget" type="number" step="0.01" class="form-control" placeholder="25000.00">
        </div>
      </div>
      <div class="form-group">
        <label class="form-label">Status</label>
        <select name="status" class="form-control">
          <option value="planning">Planning</option>
          <option value="confirmed">Confirmed</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>
      <div class="form-group">
        <label class="form-label">Notes</label>
        <textarea name="notes" class="form-control" placeholder="Any initial notes about this event..."></textarea>
      </div>
      <div class="form-actions">
        <button type="submit" class="btn btn-primary">Create Event</button>
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
      </div>
    </form>
  `);
}

// ── Add Vendor ─────────────────────────────────────────────
function showAddVendor(eventId) {
  openModal('Add Vendor', `
    <form method="POST" action="/vendors/create">
      <input type="hidden" name="event_id" value="${eventId}">
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Vendor Name</label>
          <input name="name" class="form-control" required placeholder="Magnolia Catering Co.">
        </div>
        <div class="form-group">
          <label class="form-label">Category</label>
          <select name="category" class="form-control">
            <option>Catering</option>
            <option>Photography</option>
            <option>Videography</option>
            <option>Venue</option>
            <option>Music / DJ</option>
            <option>Florist</option>
            <option>Transportation</option>
            <option>Decor</option>
            <option>Officiant</option>
            <option>Hair & Makeup</option>
            <option>Cake & Desserts</option>
            <option>Stationery</option>
            <option>Security</option>
            <option>Audio / Visual</option>
            <option>Other</option>
          </select>
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Email</label>
          <input name="email" type="email" class="form-control" placeholder="hello@vendor.com">
        </div>
        <div class="form-group">
          <label class="form-label">Phone</label>
          <input name="phone" class="form-control" placeholder="(555) 000-0000">
        </div>
      </div>
      <div class="form-actions">
        <button type="submit" class="btn btn-primary">Add Vendor</button>
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
      </div>
    </form>
  `);
}

// ── Add Payment ────────────────────────────────────────────
function showAddPayment(vendorId, vendorName) {
  openModal(`Add Payment — ${vendorName}`, `
    <form method="POST" action="/payments/create">
      <input type="hidden" name="vendor_id" value="${vendorId}">
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Amount ($)</label>
          <input name="amount" type="number" step="0.01" class="form-control" required placeholder="1500.00">
        </div>
        <div class="form-group">
          <label class="form-label">Due Date</label>
          <input name="due_date" type="date" class="form-control" required>
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Status</label>
          <select name="paid_status" class="form-control">
            <option value="unpaid">Unpaid</option>
            <option value="paid">Paid</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Source</label>
          <select name="source" class="form-control">
            <option value="manual">Manual Entry</option>
            <option value="contract">From Contract</option>
          </select>
        </div>
      </div>
      <div class="form-group">
        <label class="form-label">Notes</label>
        <input name="notes" class="form-control" placeholder="e.g. Deposit, Final balance...">
      </div>
      <div class="form-actions">
        <button type="submit" class="btn btn-primary">Add Payment</button>
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
      </div>
    </form>
  `);
}

// ── Add Contract ───────────────────────────────────────────
function showAddContract(vendorId, vendorName) {
  openModal(`Contract — ${vendorName}`, `
    <form method="POST" action="/contracts/create">
      <input type="hidden" name="vendor_id" value="${vendorId}">
      <div class="form-group">
        <label class="form-label">Contract Text</label>
        <textarea name="contract_text" class="form-control" style="min-height:130px" 
          placeholder="Paste the full contract text here for AI risk analysis..."></textarea>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Deposit Due Date</label>
          <input name="deposit_due_date" type="date" class="form-control">
        </div>
        <div class="form-group">
          <label class="form-label">Final Payment Due</label>
          <input name="final_payment_due" type="date" class="form-control">
        </div>
      </div>
      <div class="form-group">
        <label class="form-label">Cancellation Terms</label>
        <textarea name="cancellation_terms" class="form-control" style="min-height:70px"
          placeholder="e.g. 50% non-refundable if cancelled within 60 days..."></textarea>
      </div>
      <div class="form-group">
        <label class="form-label">Total Contract Value ($)</label>
        <input name="total_value" type="number" step="0.01" class="form-control" placeholder="0.00">
      </div>
      <div class="form-actions">
        <button type="submit" class="btn btn-primary">Save Contract</button>
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
      </div>
    </form>
  `);
}

// ── Add Task ───────────────────────────────────────────────
function showAddTask(eventId) {
  openModal('Add Task', `
    <form method="POST" action="/tasks/create">
      <input type="hidden" name="event_id" value="${eventId}">
      <div class="form-group">
        <label class="form-label">Task Title</label>
        <input name="title" class="form-control" required placeholder="Confirm seating chart with couple">
      </div>
      <div class="form-row">
        <div class="form-group">
          <label class="form-label">Category</label>
          <select name="category" class="form-control">
            <option>Logistics</option>
            <option>Vendor</option>
            <option>Client</option>
            <option>Financial</option>
            <option>Creative</option>
            <option>Admin</option>
            <option>Day-of</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Priority</label>
          <select name="priority" class="form-control">
            <option value="low">Low</option>
            <option value="medium" selected>Medium</option>
            <option value="high">High</option>
          </select>
        </div>
      </div>
      <div class="form-group">
        <label class="form-label">Deadline</label>
        <input name="deadline" type="date" class="form-control">
      </div>
      <div class="form-group">
        <label class="form-label">Notes</label>
        <input name="notes" class="form-control" placeholder="Optional context...">
      </div>
      <div class="form-actions">
        <button type="submit" class="btn btn-primary">Add Task</button>
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
      </div>
    </form>
  `);
}

// ── Email Invoice Extract ──────────────────────────────────
function showEmailExtract(vendorId, vendorName) {
  openModal(`Extract Invoice — ${vendorName}`, `
    <p style="font-size:13px;color:var(--text3);margin-bottom:18px;font-style:italic">
      Paste a vendor email below. The AI will detect any invoice or payment details and create a payment record automatically.
    </p>
    <form method="POST" action="/ai/extract-email">
      <input type="hidden" name="vendor_id" value="${vendorId}">
      <div class="form-group">
        <label class="form-label">Email Content</label>
        <textarea name="email_body" class="form-control" style="min-height:200px" required
          placeholder="Paste the full email text here..."></textarea>
      </div>
      <div class="form-actions">
        <button type="submit" class="btn btn-ai">✦ Extract with AI</button>
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Cancel</button>
      </div>
    </form>
  `);
}

// ── Risk Analysis Detail ───────────────────────────────────
function showRiskDetail(jsonStr) {
  try {
    const d = JSON.parse(jsonStr);
    const riskColor = d.risk_level === 'high' ? 'var(--danger)'
                    : d.risk_level === 'medium' ? 'var(--warn)'
                    : 'var(--success)';
    let html = `
      <div style="margin-bottom:18px">
        <span style="color:${riskColor};font-size:10px;font-weight:400;text-transform:uppercase;letter-spacing:2px">
          ● ${d.risk_level || 'unknown'} risk
        </span>
        <p style="font-size:13px;color:var(--text2);margin-top:8px;line-height:1.7">${d.risk_summary || ''}</p>
      </div>`;

    if (d.key_risks?.length) {
      html += `<div style="margin-bottom:16px">
        <p class="form-label" style="margin-bottom:8px">Key Risks</p>
        ${d.key_risks.map(r => `<p style="font-size:12px;color:var(--text2);margin-bottom:4px">• ${r}</p>`).join('')}
      </div>`;
    }

    if (d.financial_exposure) {
      html += `<div style="margin-bottom:16px">
        <p class="form-label" style="margin-bottom:8px">Financial Exposure</p>
        <p style="font-size:12px;color:var(--text2)">${d.financial_exposure}</p>
      </div>`;
    }

    if (d.recommendations?.length) {
      html += `<div>
        <p class="form-label" style="margin-bottom:8px">Recommendations</p>
        ${d.recommendations.map(r => `<p style="font-size:12px;color:var(--gold-deep);margin-bottom:4px">→ ${r}</p>`).join('')}
      </div>`;
    }

    openModal('Contract Risk Analysis', html);
  } catch(e) {
    openModal('AI Analysis', `<pre style="white-space:pre-wrap;font-size:12px;color:var(--text2);line-height:1.6">${jsonStr}</pre>`);
  }
}

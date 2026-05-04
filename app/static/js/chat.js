/* ── Event OS AI Chat Co-pilot ─────────────────────────── */
(function() {
  'use strict';

  let isOpen = false;
  let isLoading = false;
  let conversationHistory = [];
  let unreadCount = 0;

  // Detect current page context
  function getPageContext() {
    const path = window.location.pathname;
    const ctx = {};

    // Extract event_id from /events/123
    const match = path.match(/\/events\/(\d+)/);
    if (match && path !== '/events/') {
      ctx.event_id = parseInt(match[1]);
      // Grab event name from page title if available
      const titleEl = document.querySelector('.page-title');
      if (titleEl) ctx.event_name = titleEl.textContent.trim();
      const subtitleEl = document.querySelector('.page-subtitle');
      if (subtitleEl) {
        const parts = subtitleEl.textContent.split('·').map(s => s.trim());
        if (parts[0]) ctx.client_name = parts[0];
        if (parts[1]) ctx.event_date = parts[1];
      }
      // Budget from fin-grid
      const finItems = document.querySelectorAll('.fin-item');
      if (finItems.length > 0) {
        const budgetText = finItems[0].querySelector('.value')?.textContent.replace(/[$,]/g, '').trim();
        if (budgetText) ctx.budget = parseFloat(budgetText) || 0;
      }
    }
    return ctx;
  }

  function getContextBadgeText(ctx) {
    if (ctx.event_id && ctx.event_name) return ctx.event_name;
    return 'All Events';
  }

  function getSuggestions(ctx) {
    if (ctx.event_id) {
      return [
        'Add a florist vendor',
        'Create a payment reminder',
        'Add 3 tasks for next week',
        'Add catering with deposit',
        'What can you help with?',
      ];
    }
    return [
      'Create a new event',
      'Add a wedding for next summer',
      'What can you do?',
      'Create an event with vendors',
    ];
  }

  // ── DOM Build ────────────────────────────────────────────
  function buildWidget() {
    const ctx = getPageContext();

    const widget = document.createElement('div');
    widget.id = 'chat-widget';
    widget.innerHTML = `
      <!-- Toggle button -->
      <button class="chat-toggle" id="chat-toggle" aria-label="Open AI assistant" title="AI Co-pilot">
        <span class="chat-toggle-icon">✦</span>
        <span class="chat-unread" id="chat-unread"></span>
      </button>

      <!-- Chat panel -->
      <div class="chat-panel" id="chat-panel" role="dialog" aria-label="AI Event Assistant">

        <!-- Header -->
        <div class="chat-header">
          <div class="chat-header-top">
            <span class="chat-title">AI Co-pilot</span>
            <span class="chat-context-badge" id="chat-ctx-badge">${getContextBadgeText(ctx)}</span>
          </div>
          <div class="chat-subtitle" style="display:flex;justify-content:space-between;align-items:center">
            <span>Describe what you'd like to create</span>
            <button class="chat-clear" id="chat-clear" title="Clear conversation">Clear</button>
          </div>
        </div>

        <!-- Messages -->
        <div class="chat-messages" id="chat-messages">
          <div class="chat-msg assistant">
            <div class="chat-bubble">
              Hello! I'm your Event OS co-pilot. I can create events, vendors, payments, tasks, and contracts for you — just describe what you need in plain English.
            </div>
          </div>
        </div>

        <!-- Typing indicator -->
        <div class="chat-typing" id="chat-typing">
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>

        <!-- Suggestions -->
        <div class="chat-suggestions" id="chat-suggestions">
          ${getSuggestions(ctx).map(s =>
            `<button class="suggestion-chip" onclick="chatSuggest('${s.replace(/'/g, "\\'")}')">${s}</button>`
          ).join('')}
        </div>

        <!-- Input -->
        <div class="chat-input-area">
          <div class="chat-input-row">
            <textarea
              class="chat-input"
              id="chat-input"
              placeholder="e.g. Add a florist named Rose &amp; Ivory with a $2,500 deposit due June 1st…"
              rows="1"
            ></textarea>
            <button class="chat-send" id="chat-send" title="Send (Enter)">
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
                <path d="M1 13L13 7L1 1V5.5L9 7L1 8.5V13Z" fill="currentColor"/>
              </svg>
            </button>
          </div>
          <p class="chat-hint">Press Enter to send · Shift+Enter for new line</p>
        </div>
      </div>
    `;

    document.body.appendChild(widget);
    bindEvents(ctx);
  }

  function bindEvents(ctx) {
    const toggle = document.getElementById('chat-toggle');
    const panel  = document.getElementById('chat-panel');
    const input  = document.getElementById('chat-input');
    const send   = document.getElementById('chat-send');
    const clear  = document.getElementById('chat-clear');

    toggle.addEventListener('click', () => {
      isOpen = !isOpen;
      panel.classList.toggle('open', isOpen);
      toggle.classList.toggle('open', isOpen);
      if (isOpen) {
        clearUnread();
        input.focus();
        scrollMessages();
        // Hide suggestions after first user message
        if (conversationHistory.length > 0) {
          hideSuggestions();
        }
      }
    });

    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage(ctx);
      }
    });

    // Auto-resize textarea
    input.addEventListener('input', () => {
      input.style.height = 'auto';
      input.style.height = Math.min(input.scrollHeight, 110) + 'px';
    });

    send.addEventListener('click', () => sendMessage(ctx));

    clear.addEventListener('click', () => {
      conversationHistory = [];
      const msgs = document.getElementById('chat-messages');
      msgs.innerHTML = `
        <div class="chat-msg assistant">
          <div class="chat-bubble">Conversation cleared. What would you like to create?</div>
        </div>`;
      document.getElementById('chat-suggestions').style.display = 'flex';
    });
  }

  // ── Send ─────────────────────────────────────────────────
  async function sendMessage(ctx) {
    if (isLoading) return;
    const input = document.getElementById('chat-input');
    const text = input.value.trim();
    if (!text) return;

    input.value = '';
    input.style.height = 'auto';
    hideSuggestions();

    appendMessage('user', text);
    conversationHistory.push({ role: 'user', content: text });

    setLoading(true);

    try {
      // Refresh context in case user navigated
      const freshCtx = { ...ctx, ...getPageContext() };

      const res = await fetch('/chat/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: conversationHistory,
          context: freshCtx,
        }),
      });

      const data = await res.json();
      const assistantMsg = data.message || 'Done.';
      const actions = data.actions || [];
      const needsReload = data.needs_reload || false;

      conversationHistory.push({ role: 'assistant', content: assistantMsg });
      appendMessage('assistant', assistantMsg, actions);

      if (!isOpen) {
        unreadCount++;
        const badge = document.getElementById('chat-unread');
        badge.textContent = unreadCount;
        badge.classList.add('visible');
      }

      if (needsReload) {
        setTimeout(() => {
          window.location.reload();
        }, 900);
      }

    } catch (err) {
      appendMessage('assistant', `Sorry, something went wrong: ${err.message}`);
    } finally {
      setLoading(false);
    }
  }

  // ── UI Helpers ────────────────────────────────────────────
  function appendMessage(role, text, actions = []) {
    const msgs = document.getElementById('chat-messages');

    const msgEl = document.createElement('div');
    msgEl.className = `chat-msg ${role}`;

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble';
    bubble.textContent = text;
    msgEl.appendChild(bubble);

    // Show action results as pills
    if (actions.length > 0) {
      const pills = document.createElement('div');
      pills.className = 'chat-actions-done';
      actions.forEach(a => {
        if (a.type === 'none') return;
        const pill = document.createElement('span');
        pill.className = a.error ? 'action-pill error' : 'action-pill';
        pill.textContent = a.error
          ? `✗ ${a.error}`
          : formatActionLabel(a);
        pills.appendChild(pill);
      });
      if (pills.children.length > 0) msgEl.appendChild(pills);
    }

    msgs.appendChild(msgEl);
    scrollMessages();
  }

  function formatActionLabel(action) {
    const labels = {
      create_event:         `✓ Event created`,
      create_vendor:        `✓ Vendor: ${action.name || ''}`,
      create_payment:       `✓ Payment: $${action.amount ? Number(action.amount).toLocaleString() : ''}`,
      create_task:          `✓ Task: ${action.title || ''}`,
      create_contract:      `✓ Contract saved`,
      mark_payment_paid:    `✓ Marked paid`,
      update_event_status:  `✓ Status → ${action.status || ''}`,
    };
    return labels[action.type] || `✓ ${action.type}`;
  }

  function setLoading(loading) {
    isLoading = loading;
    document.getElementById('chat-typing').classList.toggle('visible', loading);
    document.getElementById('chat-send').disabled = loading;
    if (loading) scrollMessages();
  }

  function scrollMessages() {
    const msgs = document.getElementById('chat-messages');
    if (msgs) msgs.scrollTop = msgs.scrollHeight;
  }

  function hideSuggestions() {
    const s = document.getElementById('chat-suggestions');
    if (s) s.style.display = 'none';
  }

  function clearUnread() {
    unreadCount = 0;
    const badge = document.getElementById('chat-unread');
    if (badge) badge.classList.remove('visible');
  }

  // Global for suggestion chips
  window.chatSuggest = function(text) {
    const input = document.getElementById('chat-input');
    if (input) {
      input.value = text;
      input.focus();
      input.dispatchEvent(new Event('input'));
    }
  };

  // Init on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', buildWidget);
  } else {
    buildWidget();
  }

})();

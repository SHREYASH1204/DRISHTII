// ─── Utility helpers ──────────────────────────────────────────────

/**
 * Format a Firestore timestamp or ISO string into a readable string.
 */
function formatTime(val) {
  if (!val) return '—';
  let d;
  if (val && typeof val.toDate === 'function') d = val.toDate();
  else if (typeof val === 'string') d = new Date(val);
  else return '—';
  if (isNaN(d.getTime())) return '—';
  const now = new Date();
  const diff = Math.floor((now - d) / 1000);
  if (diff < 60)  return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff/60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff/3600)}h ago`;
  return d.toLocaleDateString('en-IN', { day:'numeric', month:'short', year:'2-digit', hour:'2-digit', minute:'2-digit' });
}

/**
 * Show a toast notification.
 * @param {string} message
 * @param {'success'|'error'|'warn'|''} type
 */
function showToast(message, type = '') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type ? 'toast-' + type : ''}`;
  const icon = type === 'error' ? '🔴' : type === 'success' ? '🟢' : type === 'warn' ? '🟡' : 'ℹ️';
  toast.innerHTML = `<span>${icon}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(20px)'; toast.style.transition = '0.3s'; }, 3500);
  setTimeout(() => toast.remove(), 3900);
}

/**
 * Escape HTML to safely display user data.
 */
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/**
 * Create an empty state element.
 */
function emptyState(icon, text) {
  return `<div class="empty-state">
    <div style="font-size:2.5rem;margin-bottom:8px">${icon}</div>
    <p>${text}</p>
  </div>`;
}

/**
 * Truncate a string.
 */
function truncate(str, n = 100) {
  if (!str) return '—';
  return str.length > n ? str.slice(0, n) + '…' : str;
}

// Live clock
function startClock() {
  const el = document.getElementById('live-clock');
  if (!el) return;
  const tick = () => {
    const now = new Date();
    el.textContent = now.toLocaleTimeString('en-IN', { hour12: false });
  };
  tick();
  setInterval(tick, 1000);
}

window.UTILS = { formatTime, showToast, escapeHtml, emptyState, truncate, startClock };

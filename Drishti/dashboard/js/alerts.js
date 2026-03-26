// ─── Alerts Module ────────────────────────────────────────────────
// Listens to Firestore 'alerts' collection in real-time.

const AlertsModule = (() => {
  let allAlerts  = [];
  let activeFilter = 'all';
  let unsubscribe  = null;

  const ICONS = { RED: '🚨', YELLOW: '⚠️' };

  function buildCard(doc) {
    const d    = doc.data ? doc.data() : doc;
    const id   = doc.id || d.id || Math.random();
    const type = (d.alert_type || 'RED').toUpperCase();
    const icon = ICONS[type] || '🔔';
    const area = UTILS.escapeHtml(d.area || d.location_name || d.camera_source || '—');
    const msg  = UTILS.escapeHtml(UTILS.truncate(d.message || '', 120));
    const time = UTILS.formatTime(d.timestamp || d.created_at);
    const cam  = UTILS.escapeHtml(d.camera_source || '');

    return `
      <div class="event-card" id="alert-${id}" data-type="${type}">
        <div class="event-badge badge-${type}">${icon}</div>
        <div class="event-content">
          <div class="event-title">${UTILS.escapeHtml(d.title || `${type} Alert — Crowd Emergency`)}</div>
          <div class="event-meta">
            <span>📍 ${area}</span>
            ${cam ? `<span>📷 ${cam}</span>` : ''}
            <span>🕐 ${time}</span>
          </div>
          ${msg ? `<div class="event-desc">${msg}</div>` : ''}
          ${d.imageUrl ? `<img src="${UTILS.escapeHtml(d.imageUrl)}" style="margin-top:8px;max-height:120px;border-radius:8px;object-fit:cover;" />` : ''}
        </div>
        <span class="event-tag tag-${type}">${type}</span>
      </div>`;
  }

  function render() {
    const list = document.getElementById('alerts-list');
    if (!list) return;

    const filtered = activeFilter === 'all'
      ? allAlerts
      : allAlerts.filter(a => (a.data ? a.data() : a).alert_type?.toUpperCase() === activeFilter);

    if (filtered.length === 0) {
      list.innerHTML = UTILS.emptyState('🔔', 'No alerts yet. All clear!');
      return;
    }

    list.innerHTML = filtered.map(buildCard).join('');
  }

  function updateBadge(count) {
    const badge = document.getElementById('badge-alerts');
    const statEl = document.getElementById('val-total-alerts');
    const redEl  = document.getElementById('val-red-alerts');
    if (badge) { badge.textContent = count; badge.classList.toggle('visible', count > 0); }
    if (statEl) statEl.textContent = count;
    if (redEl) {
      const redCount = allAlerts.filter(a => {
        const d = a.data ? a.data() : a;
        return (d.alert_type || '').toUpperCase() === 'RED';
      }).length;
      redEl.textContent = redCount;
    }
  }

  function init() {
    if (!FIREBASE.ready()) {
      useDemoData();
      return;
    }

    const col = FIREBASE.collection('alerts');
    if (!col) { useDemoData(); return; }

    unsubscribe = col
      .orderBy('timestamp', 'desc')
      .limit(100)
      .onSnapshot(snapshot => {
        const wasEmpty = allAlerts.length === 0;
        allAlerts = [];
        snapshot.forEach(doc => allAlerts.push(doc));

        if (!wasEmpty && snapshot.docChanges) {
          snapshot.docChanges().forEach(change => {
            if (change.type === 'added') {
              const d = change.doc.data();
              UTILS.showToast(`🚨 New ${d.alert_type || 'ALERT'} from ${d.camera_source || d.area || 'unknown'}`, 'error');
            }
          });
        }

        updateBadge(allAlerts.length);
        render();

        // Update Firebase status
        document.getElementById('fb-status-dot').className  = 'status-dot connected';
        document.getElementById('fb-status-text').textContent = 'Firebase Live';
      }, err => {
        console.warn('[Alerts] Firestore error:', err);
        useDemoData();
      });

    // Filter pills
    document.querySelectorAll('#alert-filter .pill').forEach(pill => {
      pill.addEventListener('click', () => {
        document.querySelectorAll('#alert-filter .pill').forEach(p => p.classList.remove('active'));
        pill.classList.add('active');
        activeFilter = pill.dataset.filter;
        render();
      });
    });
  }

  function useDemoData() {
    console.warn('[Alerts] Using demo data — configure Firebase API key');
    document.getElementById('fb-status-dot').className   = 'status-dot error';
    document.getElementById('fb-status-text').textContent = 'Firebase Offline';

    const now = new Date();
    const demoAlerts = [
      { id: 'd1', alert_type: 'RED',    title: 'RED Alert — Crowd Emergency', area: 'Gate A',    camera_source: 'cam_gate',     message: 'Crowd density 38% — immediate action required.', timestamp: new Date(now - 2 * 60000) },
      { id: 'd2', alert_type: 'YELLOW', title: 'YELLOW Alert — High Density',  area: 'Platform 3', camera_source: 'cam_platform', message: 'Sustained density above 15% for 30 frames.',    timestamp: new Date(now - 8 * 60000) },
      { id: 'd3', alert_type: 'RED',    title: 'RED Alert — Spike Detected',   area: 'Entry Hall', camera_source: 'cam_entry',   message: 'Spike density 45% — entry hall critical.',      timestamp: new Date(now - 22 * 60000) },
      { id: 'd4', alert_type: 'YELLOW', title: 'YELLOW Alert — Crowd Build-up', area: 'Exit B',   camera_source: 'cam_exit',    message: 'Increasing crowd density near Exit B.',          timestamp: new Date(now - 45 * 60000) },
    ];

    allAlerts = demoAlerts.map(a => ({ id: a.id, data: () => a }));
    updateBadge(allAlerts.length);

    document.getElementById('val-red-alerts').textContent =
      demoAlerts.filter(a => a.alert_type === 'RED').length;

    render();
  }

  function destroy() { if (unsubscribe) unsubscribe(); }

  return { init, destroy };
})();

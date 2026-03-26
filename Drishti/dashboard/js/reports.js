// ─── Reports Module ───────────────────────────────────────────────
// Listens to Firestore 'reports' collection in real-time.

const ReportsModule = (() => {
  let allReports = [];
  let unsubscribe = null;

  const STATUS_TAGS = {
    open:       '<span class="event-tag tag-open">Open</span>',
    closed:     '<span class="event-tag tag-closed">Closed</span>',
    resolved:   '<span class="event-tag tag-closed">Resolved</span>',
    pending:    '<span class="event-tag tag-open">Pending</span>',
  };

  function buildRow(doc, index) {
    const d    = doc.data ? doc.data() : doc;
    const id   = (doc.id || d.id || index).toString().slice(-6).toUpperCase();
    const type = UTILS.escapeHtml(d.reportType || d.type || 'Incident');
    const desc = UTILS.escapeHtml(UTILS.truncate(d.description || d.details || '—', 60));
    const loc  = UTILS.escapeHtml(d.location || d.area || '—');
    const status = (d.status || 'open').toLowerCase();
    const time = UTILS.formatTime(d.timestamp || d.createdAt || d.created_at);
    const tag  = STATUS_TAGS[status] || STATUS_TAGS.open;
    const typeIcon = type.toLowerCase().includes('crowd') ? '👥'
                   : type.toLowerCase().includes('fire')  ? '🔥'
                   : type.toLowerCase().includes('medic')  ? '🏥'
                   : type.toLowerCase().includes('miss')  ? '🔍'
                   : '📋';

    return `
      <tr>
        <td style="font-family:'JetBrains Mono',monospace;font-size:0.75rem;color:var(--text3)">#${id}</td>
        <td>${typeIcon} ${type}</td>
        <td style="max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${desc}</td>
        <td>📍 ${loc}</td>
        <td>${tag}</td>
        <td style="white-space:nowrap">${time}</td>
      </tr>`;
  }

  function render() {
    const tbody = document.getElementById('reports-tbody');
    if (!tbody) return;

    if (allReports.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="table-loading" style="color:var(--text3)">No reports found.</td></tr>`;
      return;
    }
    tbody.innerHTML = allReports.map((r, i) => buildRow(r, i)).join('');

    const statEl = document.getElementById('val-reports');
    if (statEl) statEl.textContent = allReports.length;
  }

  function init() {
    if (!FIREBASE.ready()) { useDemoData(); return; }

    const col = FIREBASE.collection('reports');
    if (!col) { useDemoData(); return; }

    unsubscribe = col
      .orderBy('timestamp', 'desc')
      .limit(200)
      .onSnapshot(snapshot => {
        allReports = [];
        snapshot.forEach(doc => allReports.push(doc));
        const statEl = document.getElementById('val-reports');
        if (statEl) statEl.textContent = allReports.length;
        render();
      }, err => {
        console.warn('[Reports] Firestore error:', err);
        useDemoData();
      });
  }

  function useDemoData() {
    const now = new Date();
    const demo = [
      { id: 'r1', reportType: 'Crowd Surge',     description: 'Crowd surging near Gate A, density spike at 38%.',           location: 'Gate A',     status: 'open',     timestamp: new Date(now - 2*60000) },
      { id: 'r2', reportType: 'Medical Emergency', description: 'Person collapsed near platform 2, requested ambulance.',      location: 'Platform 2', status: 'resolved', timestamp: new Date(now - 18*60000) },
      { id: 'r3', reportType: 'Missing Child',    description: 'Child (Age 8) in red cap missing since 7:45 PM.',             location: 'Entry Hall', status: 'open',     timestamp: new Date(now - 5*60000) },
      { id: 'r4', reportType: 'Crowd Control',    description: 'Volunteers deployed, situation normalised.',                   location: 'Exit B',     status: 'closed',   timestamp: new Date(now - 60*60000) },
      { id: 'r5', reportType: 'Stampede Alert',   description: 'Z-score spike detected, RED alert fired automatically.',       location: 'Main Gate',  status: 'open',     timestamp: new Date(now - 3*60000) },
      { id: 'r6', reportType: 'Lost Property',    description: 'Brown wallet found at Gate C, handed to security.',           location: 'Gate C',     status: 'pending',  timestamp: new Date(now - 35*60000) },
    ];
    allReports = demo.map(d => ({ id: d.id, data: () => d }));
    const statEl = document.getElementById('val-reports');
    if (statEl) statEl.textContent = demo.length;
    render();
  }

  function destroy() { if (unsubscribe) unsubscribe(); }

  return { init, destroy };
})();

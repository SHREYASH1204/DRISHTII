// ─── Overview Module ──────────────────────────────────────────────
// Aggregates data from Firebase in real-time for the command center overview.

const OverviewModule = (() => {
  let alertsUnsub  = null;
  let missingUnsub = null;

  // ── build mini alert card ────────────────────────────────────────
  function buildAlertRow(doc) {
    const d    = doc.data ? doc.data() : doc;
    const type = (d.alert_type || 'RED').toUpperCase();
    const area = UTILS.escapeHtml(d.location_name || d.camera_source || d.area || '—');
    const time = UTILS.formatTime(d.timestamp || d.created_at);
    const color = type === 'RED' ? 'var(--red)' : 'var(--yellow)';
    return `
      <div class="mini-row" style="border-left:3px solid ${color}">
        <span class="mini-badge" style="background:${color}20;color:${color}">${type}</span>
        <span class="mini-area">${area}</span>
        <span class="mini-time">${time}</span>
      </div>`;
  }

  // ── build mini missing person row ────────────────────────────────
  function buildMissingRow(doc) {
    const d     = doc.data ? doc.data() : doc;
    const name  = UTILS.escapeHtml(d.name || 'Unknown');
    const found = MissingModule.isFound(d);
    const img   = d.imageUrl || d.photoUrl || null;
    const cam   = d.foundByCam ? ` via ${UTILS.escapeHtml(d.foundByCam)}` : '';
    return `
      <div class="mini-person-row ${found ? 'mini-person-found' : ''}">
        ${img
          ? `<img class="mini-avatar" src="${UTILS.escapeHtml(img)}" alt="${name}" onerror="this.style.display='none'">`
          : `<div class="mini-avatar-ph">👤</div>`
        }
        <span class="mini-person-name">${name}</span>
        <span class="mini-person-status ${found ? 'mp-found' : 'mp-missing'}">${found ? `Found${cam}` : 'Missing'}</span>
      </div>`;
  }

  function init() {
    if (!FIREBASE.ready()) {
      loadDemoOverview();
      return;
    }

    // ── Alerts feed ─────────────────────────────────────────────────
    alertsUnsub = FIREBASE.collection('alerts')
      .orderBy('timestamp', 'desc')
      .limit(200)
      .onSnapshot(snapshot => {
        const all = [];
        let red = 0, yellow = 0;
        snapshot.forEach(doc => {
          all.push(doc);
          const t = (doc.data().alert_type || '').toUpperCase();
          if (t === 'RED')    red++;
          if (t === 'YELLOW') yellow++;
        });

        // Update stat cards
        const sv = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
        sv('ov-val-red',    red);
        sv('ov-val-yellow', yellow);

        // Red alerting pulse
        const pulse = document.getElementById('ov-pulse-red');
        const strip = document.getElementById('topbar-alert-strip');
        if (red > 0) {
          if (pulse) pulse.classList.add('pulsing');
          if (strip) strip.style.display = 'flex';
        } else {
          if (pulse) pulse.classList.remove('pulsing');
          if (strip) strip.style.display = 'none';
        }

        // Mini feed (latest 6)
        const feed = document.getElementById('ov-alerts-feed');
        if (feed) {
          if (all.length === 0) {
            feed.innerHTML = `<div class="mini-empty">No alerts yet 🎉</div>`;
          } else {
            feed.innerHTML = all.slice(0, 6).map(buildAlertRow).join('');
          }
        }
      }, err => {
        console.warn('[Overview] Alerts error:', err);
      });

    // ── Missing persons feed ─────────────────────────────────────────
    missingUnsub = FIREBASE.collection('missing_persons')
      .orderBy('timestamp', 'desc')
      .limit(50)
      .onSnapshot(snapshot => {
        const all = [];
        let missing = 0, found = 0;
        snapshot.forEach(doc => {
          all.push(doc);
          if (MissingModule.isFound(doc.data())) found++;
          else missing++;
        });

        const sv = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
        sv('ov-val-missing', missing);
        sv('ov-val-found',   found);
        sv('ov-val-lf',     '—'); // will be filled by lostfound module

        const feed = document.getElementById('ov-missing-feed');
        if (feed) {
          if (all.length === 0) {
            feed.innerHTML = `<div class="mini-empty">No persons registered</div>`;
          } else {
            feed.innerHTML = all.slice(0, 8).map(buildMissingRow).join('');
          }
        }
      }, err => {
        console.warn('[Overview] Missing error:', err);
      });

    // ── Lost & Found count ───────────────────────────────────────────
    FIREBASE.collection('lost_and_found')
      .onSnapshot(snap => {
        const sv = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
        sv('ov-val-lf', snap.size);
        sv('val-lostfound', snap.size);
        const badge = document.getElementById('badge-lostfound');
        if (badge) { badge.textContent = snap.size; badge.classList.toggle('visible', snap.size > 0); }
      }, () => {});
  }

  function loadDemoOverview() {
    const sv = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    sv('ov-val-red',     4);
    sv('ov-val-yellow',  3);
    sv('ov-val-missing', 3);
    sv('ov-val-found',   2);
    sv('ov-val-lf',      5);

    const af = document.getElementById('ov-alerts-feed');
    if (af) af.innerHTML = `<div class="mini-empty">Demo mode — configure Firebase API key</div>`;
    const mf = document.getElementById('ov-missing-feed');
    if (mf) mf.innerHTML = `<div class="mini-empty">Demo mode — configure Firebase API key</div>`;
  }

  function destroy() {
    if (alertsUnsub)  alertsUnsub();
    if (missingUnsub) missingUnsub();
  }

  return { init, destroy };
})();

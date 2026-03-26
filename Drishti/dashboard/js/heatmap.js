// ─── Heatmap Module ───────────────────────────────────────────────
// Reads Firestore 'alerts' and plots them on canvas using:
//   1. lat/lng from the Firestore document  (best — needs location_config.json set)
//   2. camera_source name → predefined camera position map
//   3. location_name text → keyword matching to a zone
//   4. Random scatter (last resort)

const HeatmapModule = (() => {
  let canvas, ctx;
  let alertPoints = [];   // [{ x:0-1, y:0-1, intensity, type, label, time }]
  let unsubscribe = null;

  // ── Bounding box for the venue (Dadar Station, Mumbai) ───────────
  // These match the lat/lng stored in location_config.json.
  // Adjust if your venue is elsewhere.
  const GEO = {
    minLat: 19.0165, maxLat: 19.0190,
    minLng: 72.8410, maxLng: 72.8440,
  };

  // ── Camera-name → normalised canvas position ─────────────────────
  // Mirrors the camera_locations in location_config.json but as x/y
  // so we work even without GPS in alerts.
  const CAM_POS = {
    'cam0':        { x: 0.20, y: 0.20, label: 'Gate A — Entry' },
    'cam1':        { x: 0.40, y: 0.55, label: 'Platform 1'     },
    'cam2':        { x: 0.60, y: 0.55, label: 'Platform 2'     },
    'cam3':        { x: 0.80, y: 0.80, label: 'Exit B'         },
    'cam4':        { x: 0.50, y: 0.25, label: 'Foot-over Bridge'},
    'direct_sync': { x: 0.50, y: 0.50, label: 'Dadar Station'  },
  };

  // ── Keyword → zone position (for location_name text matching) ────
  const KEYWORD_ZONES = [
    { keys: ['gate a', 'entry', 'entrance'], x: 0.20, y: 0.20, label: 'Gate A — Entry' },
    { keys: ['gate b'],                      x: 0.80, y: 0.20, label: 'Gate B'          },
    { keys: ['platform 1', 'plat 1'],        x: 0.35, y: 0.55, label: 'Platform 1'      },
    { keys: ['platform 2', 'plat 2'],        x: 0.55, y: 0.55, label: 'Platform 2'      },
    { keys: ['platform 3', 'plat 3'],        x: 0.72, y: 0.55, label: 'Platform 3'      },
    { keys: ['exit a'],                      x: 0.20, y: 0.80, label: 'Exit A'           },
    { keys: ['exit b'],                      x: 0.80, y: 0.80, label: 'Exit B'           },
    { keys: ['foot', 'bridge', 'fob'],       x: 0.50, y: 0.25, label: 'Foot-over Bridge' },
    { keys: ['food', 'court'],               x: 0.50, y: 0.75, label: 'Food Court'       },
    { keys: ['dadar', 'station', 'main'],    x: 0.50, y: 0.50, label: 'Dadar Station'    },
  ];

  // Visual zone dots (always drawn as reference)
  const ZONES = [
    { label: 'Gate A',     x: 0.20, y: 0.20 },
    { label: 'Gate B',     x: 0.80, y: 0.20 },
    { label: 'Platform 1', x: 0.35, y: 0.55 },
    { label: 'Platform 2', x: 0.55, y: 0.55 },
    { label: 'Platform 3', x: 0.72, y: 0.55 },
    { label: 'Exit A',     x: 0.20, y: 0.80 },
    { label: 'Exit B',     x: 0.80, y: 0.80 },
    { label: 'Bridge',     x: 0.50, y: 0.25 },
    { label: 'Food Court', x: 0.50, y: 0.75 },
  ];

  // ── Resolve (x, y) from a Firestore alert document ───────────────
  function resolvePosition(d) {
    // 1. Real GPS
    const lat = parseFloat(d.lat),  lng = parseFloat(d.lng);
    if (!isNaN(lat) && !isNaN(lng) && lat !== 0 && lng !== 0) {
      const x = (lng - GEO.minLng) / (GEO.maxLng - GEO.minLng);
      const y = 1 - (lat - GEO.minLat) / (GEO.maxLat - GEO.minLat);
      return {
        x: Math.max(0.05, Math.min(0.95, x)),
        y: Math.max(0.05, Math.min(0.95, y)),
        label: d.location_name || d.camera_source || 'Alert',
      };
    }

    // 2. camera_source name lookup
    const cam = (d.camera_source || '').toLowerCase().trim();
    if (cam && CAM_POS[cam]) {
      const cp = CAM_POS[cam];
      // Tiny jitter so overlapping cameras don't stack exactly
      return {
        x: cp.x + (Math.random() - 0.5) * 0.04,
        y: cp.y + (Math.random() - 0.5) * 0.04,
        label: d.location_name || cp.label,
      };
    }

    // 3. location_name / area keyword match
    const hay = (d.location_name || d.area || '').toLowerCase();
    if (hay) {
      for (const z of KEYWORD_ZONES) {
        if (z.keys.some(k => hay.includes(k))) {
          return {
            x: z.x + (Math.random() - 0.5) * 0.05,
            y: z.y + (Math.random() - 0.5) * 0.05,
            label: d.location_name || z.label,
          };
        }
      }
    }

    // 4. Scatter across the canvas (last resort)
    return {
      x: 0.15 + Math.random() * 0.70,
      y: 0.15 + Math.random() * 0.70,
      label: d.location_name || d.camera_source || 'Unknown',
    };
  }

  // ── Drawing ───────────────────────────────────────────────────────
  function drawBase() {
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;

    ctx.fillStyle = '#05060f';
    ctx.fillRect(0, 0, W, H);

    // Grid
    ctx.strokeStyle = 'rgba(255,255,255,0.04)';
    ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 60) { ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,H); ctx.stroke(); }
    for (let y = 0; y < H; y += 60) { ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(W,y); ctx.stroke(); }

    // Venue outline
    ctx.strokeStyle = 'rgba(99,102,241,0.12)';
    ctx.lineWidth = 2;
    ctx.strokeRect(W * 0.10, H * 0.10, W * 0.80, H * 0.80);

    // Zone reference dots & labels
    ctx.font = '11px Inter, sans-serif';
    ctx.textAlign = 'center';
    ZONES.forEach(z => {
      const px = z.x * W, py = z.y * H;
      ctx.fillStyle = 'rgba(99,102,241,0.25)';
      ctx.beginPath();
      ctx.arc(px, py, 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,0.30)';
      ctx.fillText(z.label, px, py + 18);
    });
  }

  function drawHeat() {
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;

    alertPoints.forEach(pt => {
      const px = pt.x * W, py = pt.y * H;
      const radius = 70 + pt.intensity * 55;
      const alpha  = 0.28 + pt.intensity * 0.38;
      const grad   = ctx.createRadialGradient(px, py, 0, px, py, radius);

      if (pt.type === 'RED') {
        grad.addColorStop(0,   `rgba(239,68,68,${alpha})`);
        grad.addColorStop(0.4, `rgba(249,115,22,${alpha * 0.6})`);
        grad.addColorStop(1,   'rgba(239,68,68,0)');
      } else {
        grad.addColorStop(0,   `rgba(234,179,8,${alpha})`);
        grad.addColorStop(0.4, `rgba(234,179,8,${alpha * 0.5})`);
        grad.addColorStop(1,   'rgba(234,179,8,0)');
      }

      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(px, py, radius, 0, Math.PI * 2);
      ctx.fill();

      // Outer ring
      ctx.strokeStyle = pt.type === 'RED'
        ? 'rgba(239,68,68,0.5)'
        : 'rgba(234,179,8,0.5)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(px, py, 10, 0, Math.PI * 2);
      ctx.stroke();

      // Core dot
      ctx.fillStyle = pt.type === 'RED' ? '#ef4444' : '#eab308';
      ctx.beginPath();
      ctx.arc(px, py, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#fff';
      ctx.beginPath();
      ctx.arc(px, py, 2.5, 0, Math.PI * 2);
      ctx.fill();

      // Location label above pin
      ctx.font = '11px Inter, sans-serif';
      ctx.textAlign = 'center';
      const lbl = pt.label.length > 20 ? pt.label.slice(0, 18) + '…' : pt.label;
      ctx.fillStyle = 'rgba(15,16,30,0.75)';
      const tw = ctx.measureText(lbl).width + 10;
      ctx.fillRect(px - tw / 2, py - 32, tw, 16);
      ctx.fillStyle = pt.type === 'RED' ? '#fca5a5' : '#fde68a';
      ctx.fillText(lbl, px, py - 20);
    });
  }

  function redraw() {
    if (!ctx) return;
    drawBase();
    drawHeat();
  }

  // ── Event list panel ──────────────────────────────────────────────
  function buildEventList() {
    const el = document.getElementById('heatmap-event-list');
    if (!el) return;
    if (alertPoints.length === 0) {
      el.innerHTML = '<p style="color:var(--text3);font-size:0.8rem;padding:8px 0">No alerts yet.</p>';
      return;
    }
    el.innerHTML = [...alertPoints]
      .reverse()
      .slice(0, 12)
      .map(pt => `
        <div class="heatmap-event-item ${pt.type === 'YELLOW' ? 'yellow' : ''}">
          <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px">
            <span>${pt.type === 'RED' ? '🚨' : '⚠️'}</span>
            <strong style="font-size:0.8rem;color:${pt.type === 'RED' ? 'var(--red)' : 'var(--yellow)'}">${pt.type}</strong>
          </div>
          <div style="font-size:0.78rem;color:var(--text)">📍 ${UTILS.escapeHtml(pt.label)}</div>
          ${pt.cam ? `<div style="font-size:0.72rem;color:var(--text3)">📷 ${UTILS.escapeHtml(pt.cam)}</div>` : ''}
          ${pt.time ? `<div style="font-size:0.7rem;color:var(--text3);margin-top:2px">🕐 ${UTILS.formatTime(pt.time)}</div>` : ''}
        </div>`)
      .join('');
  }

  // ── Init ──────────────────────────────────────────────────────────
  function init() {
    canvas = document.getElementById('heatmap-canvas');
    if (!canvas) return;
    const wrap = canvas.parentElement;
    canvas.width  = wrap.clientWidth  || 640;
    canvas.height = Math.max(wrap.clientHeight || 420, 420);
    ctx = canvas.getContext('2d');
    drawBase();

    try {
      new ResizeObserver(() => {
        canvas.width  = wrap.clientWidth;
        canvas.height = Math.max(wrap.clientHeight, 420);
        redraw();
      }).observe(wrap);
    } catch(e) {}

    if (!FIREBASE.ready()) { useDemoPoints(); return; }
    const col = FIREBASE.collection('alerts');
    if (!col) { useDemoPoints(); return; }

    unsubscribe = col
      .orderBy('timestamp', 'desc')
      .limit(50)
      .onSnapshot(snapshot => {
        alertPoints = [];
        snapshot.forEach(doc => {
          const d   = doc.data();
          const pos = resolvePosition(d);
          alertPoints.push({
            x:         pos.x,
            y:         pos.y,
            intensity: (d.alert_type || 'RED').toUpperCase() === 'RED' ? 1 : 0.6,
            type:      (d.alert_type || 'RED').toUpperCase(),
            label:     pos.label,
            cam:       d.camera_source || '',
            time:      d.timestamp || null,
          });
        });
        redraw();
        buildEventList();
      }, () => useDemoPoints());
  }

  // ── Demo (no Firebase) ────────────────────────────────────────────
  function useDemoPoints() {
    const demo = [
      { lat: 19.0180, lng: 72.8421, alert_type: 'RED',    location_name: 'Gate A — Entry',  camera_source: 'cam0' },
      { lat: 19.0175, lng: 72.8425, alert_type: 'YELLOW', location_name: 'Platform 1',      camera_source: 'cam1' },
      { lat: 19.0173, lng: 72.8428, alert_type: 'RED',    location_name: 'Platform 2',      camera_source: 'cam2' },
      { lat: 19.0170, lng: 72.8432, alert_type: 'YELLOW', location_name: 'Exit B',           camera_source: 'cam3' },
      { lat: 19.0178, lng: 72.8418, alert_type: 'RED',    location_name: 'Foot-over Bridge', camera_source: 'cam4' },
    ];
    alertPoints = demo.map(d => {
      const pos = resolvePosition(d);
      return { ...pos, intensity: d.alert_type === 'RED' ? 1 : 0.6, type: d.alert_type, cam: d.camera_source };
    });
    redraw();
    buildEventList();
  }

  function destroy() { if (unsubscribe) unsubscribe(); }
  return { init, destroy };
})();

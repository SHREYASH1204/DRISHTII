// ─── Camera Manager ───────────────────────────────────────────────
// Handles adding live IP webcam / MJPEG stream tiles to the grid.

const CameraManager = (() => {
  const STORAGE_KEY = 'drishti_cameras';
  let cameras = [];       // [{ id, label, url }]
  let densityIntervals = {};  // cam id → interval

  function load() {
    try {
      cameras = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    } catch { cameras = []; }
  }

  function save() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(cameras));
  }

  function renderAll() {
    const grid = document.getElementById('camera-grid');
    const empty = document.getElementById('cam-empty');
    if (!grid) return;

    // Clear old tiles (keep empty state)
    const oldTiles = grid.querySelectorAll('.cam-tile');
    oldTiles.forEach(t => t.remove());

    if (cameras.length === 0) {
      if (empty) empty.style.display = 'flex';
      return;
    }
    if (empty) empty.style.display = 'none';

    cameras.forEach(cam => {
      grid.appendChild(buildTile(cam));
    });
  }

  function buildTile(cam) {
    const tile = document.createElement('div');
    tile.className = 'cam-tile';
    tile.id = `tile-${cam.id}`;

    tile.innerHTML = `
      <img class="cam-feed" id="feed-${cam.id}" src="${escapeHtml(cam.url)}" 
           alt="${escapeHtml(cam.label)}" 
           onerror="CameraManager.onFeedError('${cam.id}')"
           onload="CameraManager.onFeedLoad('${cam.id}')" />
      <div class="cam-no-signal" id="nosignal-${cam.id}" style="display:none">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="40" height="40">
          <line x1="1" y1="1" x2="23" y2="23"/>
          <path d="M16.72 11.06A10.94 10.94 0 0 1 19 12.55"/>
          <path d="M5 12.55a10.94 10.94 0 0 1 5.17-2.39"/>
          <path d="M10.71 5.05A16 16 0 0 1 22.56 9"/>
          <path d="M1.42 9a15.91 15.91 0 0 1 4.7-2.88"/>
          <path d="M8.53 16.11a6 6 0 0 1 6.95 0"/>
          <line x1="12" y1="20" x2="12.01" y2="20"/>
        </svg>
        <span>No signal</span>
      </div>
      <div class="cam-overlay"></div>
      <div class="cam-label">
        <span class="cam-live-dot" id="dot-${cam.id}"></span>
        <span>${escapeHtml(cam.label)}</span>
      </div>
      <div class="cam-density-bar-wrap">
        <div class="cam-density-info">
          <span class="cam-density-val" id="density-val-${cam.id}" style="color:#22c55e">—</span>
          <span class="cam-tier tier-GREEN" id="tier-${cam.id}">LIVE</span>
        </div>
        <div class="cam-bar-track">
          <div class="cam-bar-fill" id="bar-${cam.id}" style="width:0%"></div>
        </div>
      </div>
      <button class="cam-remove" title="Remove camera" onclick="CameraManager.remove('${cam.id}')">✕</button>
    `;

    return tile;
  }

  function onFeedError(id) {
    const nosignal = document.getElementById(`nosignal-${id}`);
    const feed     = document.getElementById(`feed-${id}`);
    const dot      = document.getElementById(`dot-${id}`);
    if (nosignal) nosignal.style.display = 'flex';
    if (feed)     feed.style.display = 'none';
    if (dot)      { dot.style.background = 'var(--red)'; dot.style.animation = 'none'; }
    
    // Setup retry logic, especially for the local python port which takes a while to boot
    const cam = cameras.find(c => c.id === id);
    if (cam) {
      setTimeout(() => {
        const feedElement = document.getElementById(`feed-${id}`);
        // Reset src to force a fresh reconnect attempt
        if (feedElement) feedElement.src = cam.url + '?reconnect=' + Date.now();
      }, 2500); // retry every 2.5 seconds permanently until connection works!
    }
  }

  function onFeedLoad(id) {
    const nosignal = document.getElementById(`nosignal-${id}`);
    const feed     = document.getElementById(`feed-${id}`);
    const dot      = document.getElementById(`dot-${id}`);
    if (nosignal) nosignal.style.display = 'none';
    if (feed)     feed.style.display = 'block';
    if (dot)      { dot.style.background = 'var(--green)'; }
  }

  /** Simulate density update from backend; replace with actual polling. */
  function updateDensity(id, density, tier) {
    const valEl  = document.getElementById(`density-val-${id}`);
    const tierEl = document.getElementById(`tier-${id}`);
    const barEl  = document.getElementById(`bar-${id}`);
    const tile   = document.getElementById(`tile-${id}`);

    if (!valEl) return;

    const pct = Math.min(100, Math.round(density * 100));
    valEl.textContent = `${pct}%`;

    const colors = { GREEN: '#22c55e', YELLOW: '#eab308', RED: '#ef4444' };
    valEl.style.color = colors[tier] || '#22c55e';

    if (tierEl) { tierEl.className = `cam-tier tier-${tier}`; tierEl.textContent = tier; }
    if (barEl)  {
      barEl.style.width = `${pct}%`;
      barEl.style.background = tier === 'RED' ? 'var(--red)'
                              : tier === 'YELLOW' ? 'var(--yellow)'
                              : 'var(--green)';
    }
    if (tile) {
      tile.className = `cam-tile ${tier !== 'GREEN' ? 'alert-' + tier.toLowerCase() : ''}`;
    }

    // Show topbar alert strip if any cam is RED
    const strip = document.getElementById('topbar-alert-strip');
    const anyRed = cameras.some(c => {
      const t = document.getElementById(`tier-${c.id}`);
      return t && t.textContent === 'RED';
    });
    if (strip) strip.style.display = anyRed ? 'flex' : 'none';
  }

  function add(label, url) {
    if (!label || !url) return false;
    const id = 'cam_' + Date.now();
    cameras.push({ id, label, url });
    save();
    renderAll();
    UTILS.showToast(`Camera "${label}" added`, 'success');
    return true;
  }

  function remove(id) {
    cameras = cameras.filter(c => c.id !== id);
    save();
    renderAll();
    UTILS.showToast('Camera removed');
  }

  function init() {
    load();
    renderAll();

    const btnRunDensity = document.getElementById('btn-run-density');
    if (btnRunDensity) {
      btnRunDensity.addEventListener('click', async () => {
        try {
          btnRunDensity.disabled = true;
          btnRunDensity.innerHTML = '<div class="spinner" style="width:16px;height:16px;border-width:2px;display:inline-block;vertical-align:middle;margin-right:6px;"></div> Starting...';
          const res = await fetch('http://localhost:5000/api/run/density_alert', { method: 'POST' });
          const data = await res.json();
          if (data.success) {
            UTILS.showToast('Density detection started! Feed will appear shortly.', 'success');
            // Add the stream tile instantly (reconnect logic will handle engine boot time)
            setTimeout(() => {
              if (!cameras.some(c => c.url === 'http://localhost:5001/video_feed')) {
                add('Drishti Multi-Cam Feed', 'http://localhost:5001/video_feed');
              }
            }, 1000);
          } else {
            UTILS.showToast('Failed to start: ' + data.error, 'error');
          }
        } catch (e) {
          UTILS.showToast('Could not reach API. Is start_server.py running?', 'error');
        } finally {
          btnRunDensity.disabled = false;
          btnRunDensity.textContent = '🚀 Run Density Module';
        }
      });
    }

    // Grid selector
    const sel = document.getElementById('grid-select');
    if (sel) {
      sel.addEventListener('change', () => {
        const grid = document.getElementById('camera-grid');
        grid.className = `camera-grid cols-${sel.value}`;
      });
    }

    // Add camera modal
    const btnAdd    = document.getElementById('btn-add-cam');
    const modal     = document.getElementById('add-cam-modal');
    const btnClose  = document.getElementById('modal-close-cam');
    const btnCancel = document.getElementById('modal-cancel-cam');
    const btnConfirm= document.getElementById('modal-add-cam');

    if (btnAdd)     btnAdd.addEventListener('click',    () => modal.style.display = 'flex');
    if (btnClose)   btnClose.addEventListener('click',  () => modal.style.display = 'none');
    if (btnCancel)  btnCancel.addEventListener('click', () => modal.style.display = 'none');
    if (btnConfirm) btnConfirm.addEventListener('click', () => {
      const label = document.getElementById('cam-label').value.trim();
      const url   = document.getElementById('cam-url').value.trim();
      if (!label) { UTILS.showToast('Please enter a camera label', 'error'); return; }
      if (!url)   { UTILS.showToast('Please enter a stream URL', 'error'); return; }
      if (add(label, url)) {
        document.getElementById('cam-label').value = '';
        document.getElementById('cam-url').value   = '';
        modal.style.display = 'none';
      }
    });

    // Close modal when clicking outside
    if (modal) modal.addEventListener('click', e => { if (e.target === modal) modal.style.display = 'none'; });
  }

  return { init, add, remove, onFeedError, onFeedLoad, updateDensity };
})();

function escapeHtml(s) { return UTILS ? UTILS.escapeHtml(s) : String(s); }

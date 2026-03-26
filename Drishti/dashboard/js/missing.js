// ─── Missing Persons Module ───────────────────────────────────────
// Real-time listener on Firestore 'missing_persons'.
// Shows found/not-found split, updates live when Python marks someone found.

const MissingModule = (() => {
  let allPersons  = [];
  let activeFilter = 'all';  // 'all' | 'missing' | 'found'
  let unsubscribe  = null;

  function isFound(d) {
    // Firebase stores:  found: true/false  OR  status: 'found'
    return d.found === true || (d.status || '').toLowerCase() === 'found';
  }

  function buildCard(doc) {
    const d    = doc.data ? doc.data() : doc;
    const id   = doc.id || d.id || Math.random();
    const name = UTILS.escapeHtml(d.name || d.personName || 'Unknown');
    const age  = d.age ? `Age ${d.age}` : '';
    const desc = UTILS.escapeHtml(UTILS.truncate(d.description || d.details || '', 100));
    const loc  = UTILS.escapeHtml(d.lastSeenLocation || d.location || '—');
    const time = UTILS.formatTime(d.timestamp || d.reportedAt || d.created_at);
    const img  = d.imageUrl || d.photoUrl || null;

    const found      = isFound(d);
    const foundAt    = d.foundAt    ? `Found at: ${UTILS.formatTime(d.foundAt)}` : '';
    const foundByCam = d.foundByCam ? `Camera: ${UTILS.escapeHtml(d.foundByCam)}` : '';

    const statusClass = found ? 'status-found' : 'status-missing';
    const statusLabel = found ? 'Found ✓' : 'Missing';

    const imgHtml = img
      ? `<img class="person-img" src="${UTILS.escapeHtml(img)}" alt="${name}" onerror="this.style.display='none';this.nextElementSibling.style.display='flex'" /><div class="person-img-placeholder" style="display:none">👤</div>`
      : `<div class="person-img-placeholder">👤</div>`;

    return `
      <div class="person-card ${found ? 'person-found' : 'person-missing'}" id="person-${id}">
        <div class="person-card-top">
          ${imgHtml}
          <span class="person-status-badge ${statusClass}">${statusLabel}</span>
        </div>
        <div class="person-info">
          <div class="person-name">${name}</div>
          <div class="person-detail">
            ${age ? `<span>🎂 ${age}</span>` : ''}
            <span>📍 Last seen: ${loc}</span>
            <span>🕐 Reported: ${time}</span>
            ${desc ? `<span style="margin-top:4px;color:var(--text3)">${desc}</span>` : ''}
            ${found && foundAt    ? `<span class="found-meta">✅ ${foundAt}</span>` : ''}
            ${found && foundByCam ? `<span class="found-meta">📷 ${foundByCam}</span>` : ''}
          </div>
        </div>
      </div>`;
  }

  function updateSummary() {
    const total   = allPersons.length;
    const nFound  = allPersons.filter(p => isFound(p.data ? p.data() : p)).length;
    const nMissing = total - nFound;

    const el = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    el('ms-count-total',   total);
    el('ms-count-found',   nFound);
    el('ms-count-missing', nMissing);

    // Sidebar badge shows only still-missing
    const badge  = document.getElementById('badge-missing');
    if (badge) { badge.textContent = nMissing; badge.classList.toggle('visible', nMissing > 0); }

    // Stat cards (overview page uses ov- ids)
    el('ov-val-missing', nMissing);
    el('ov-val-found',   nFound);
  }

  function render(searchText = '') {
    const grid = document.getElementById('missing-grid');
    if (!grid) return;

    let list = allPersons;

    // Apply status filter
    if (activeFilter === 'missing') {
      list = list.filter(p => !isFound(p.data ? p.data() : p));
    } else if (activeFilter === 'found') {
      list = list.filter(p => isFound(p.data ? p.data() : p));
    }

    // Apply search
    if (searchText) {
      const q = searchText.toLowerCase();
      list = list.filter(p => {
        const d = p.data ? p.data() : p;
        return (d.name || '').toLowerCase().includes(q)
            || (d.personName || '').toLowerCase().includes(q);
      });
    }

    if (list.length === 0) {
      grid.innerHTML = UTILS.emptyState('🔍', searchText ? 'No results found.' : 'No persons in this category.');
      return;
    }
    grid.innerHTML = list.map(buildCard).join('');
  }

  function init() {
    const search = document.getElementById('search-missing');
    if (search) search.addEventListener('input', () => render(search.value));

    // Filter pills
    document.querySelectorAll('#missing-filter .pill').forEach(pill => {
      pill.addEventListener('click', () => {
        document.querySelectorAll('#missing-filter .pill').forEach(p => p.classList.remove('active'));
        pill.classList.add('active');
        activeFilter = pill.dataset.filter;
        render(search ? search.value : '');
      });
    });

    // Run missing person trigger
    const btnRunMissing = document.getElementById('btn-run-missing');
    if (btnRunMissing) {
      btnRunMissing.addEventListener('click', async () => {
        try {
          btnRunMissing.disabled = true;
          btnRunMissing.innerHTML = '<div class="spinner" style="width:16px;height:16px;border-width:2px;"></div> Starting...';
          const res = await fetch('http://localhost:5000/api/run/missing_persons', { method: 'POST' });
          const data = await res.json();
          if (data.success) {
            UTILS.showToast('Missing person detection sequence initiated!', 'success');
          } else {
            UTILS.showToast('Failed to start detection: ' + data.error, 'error');
          }
        } catch (e) {
          UTILS.showToast('Could not reach local API server. Make sure start_server.py is running!', 'error');
        } finally {
          btnRunMissing.disabled = false;
          btnRunMissing.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg> Find Missing Persons';
        }
      });
    }

    if (!FIREBASE.ready()) { useDemoData(); return; }

    const col = FIREBASE.collection('missing_persons');
    if (!col) { useDemoData(); return; }

    unsubscribe = col
      .orderBy('timestamp', 'desc')
      .limit(100)
      .onSnapshot(snapshot => {
        const prev = allPersons.length;
        allPersons = [];
        snapshot.forEach(doc => allPersons.push(doc));

        // Toast when someone is newly marked as found
        if (prev > 0 && snapshot.docChanges) {
          snapshot.docChanges().forEach(change => {
            if (change.type === 'modified') {
              const d = change.doc.data();
              if (isFound(d)) {
                UTILS.showToast(`✅ FOUND: ${d.name || 'Unknown'} detected by ${d.foundByCam || 'system'}`, 'success');
              }
            }
          });
        }

        updateSummary();
        render(search ? search.value : '');
      }, err => {
        console.warn('[Missing] Firestore error:', err);
        useDemoData();
      });
  }

  function useDemoData() {
    const now = new Date();
    const demo = [
      { id: 'm1', name: 'Rahul Sharma',  age: 12, lastSeenLocation: 'Gate C', found: false, timestamp: new Date(now - 15*60000), description: 'Wearing blue shirt.' },
      { id: 'm2', name: 'Priya Mehta',   age: 45, lastSeenLocation: 'Platform 2', found: true, foundAt: new Date(now - 5*60000).toISOString(), foundByCam: 'cam0', timestamp: new Date(now - 40*60000) },
      { id: 'm3', name: 'Arun Kumar',    age: 8,  lastSeenLocation: 'Entry Hall', found: false, timestamp: new Date(now - 5*60000),  description: 'Child, red cap.' },
      { id: 'm4', name: 'Lalita Devi',   age: 70, lastSeenLocation: 'Exit A', found: true, foundAt: new Date(now - 10*60000).toISOString(), foundByCam: 'cam1', timestamp: new Date(now - 80*60000) },
    ];
    allPersons = demo.map(d => ({ id: d.id, data: () => d }));
    updateSummary();
    render();
  }

  // Called from overview module for the mini feed
  function getMiniList(limit = 5) { return allPersons.slice(0, limit); }
  function getAll() { return allPersons; }

  function destroy() { if (unsubscribe) unsubscribe(); }

  return { init, destroy, getMiniList, getAll, isFound };
})();

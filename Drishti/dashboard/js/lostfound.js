// ─── Lost & Found Module ──────────────────────────────────────────
// Listens to Firestore 'lost_found' collection in real-time.

const LostFoundModule = (() => {
  let allItems   = [];
  let activeFilter = 'all';
  let unsubscribe  = null;

  function buildCard(doc) {
    const d    = doc.data ? doc.data() : doc;
    const id   = doc.id || d.id || Math.random();
    const type = (d.type || d.itemType || 'lost').toLowerCase();
    const name = UTILS.escapeHtml(d.itemName || d.title || d.name || 'Unknown item');
    const desc = UTILS.escapeHtml(UTILS.truncate(d.description || '', 100));
    const loc  = UTILS.escapeHtml(d.location || d.foundAt || d.lostAt || '—');
    const time = UTILS.formatTime(d.timestamp || d.reportedAt || d.created_at);
    const img  = d.imageUrl || d.photoUrl || null;
    const icon = type === 'found' ? '🟢' : '🟠';
    const contact = UTILS.escapeHtml(d.contact || d.reporterContact || '');

    return `
      <div class="event-card" data-lf-type="${type}">
        <div class="event-badge badge-${type}">${icon}</div>
        <div class="event-content">
          <div class="event-title">${name}</div>
          <div class="event-meta">
            <span>📍 ${loc}</span>
            <span>🕐 ${time}</span>
            ${contact ? `<span>📞 ${contact}</span>` : ''}
          </div>
          ${desc ? `<div class="event-desc">${desc}</div>` : ''}
          ${img ? `<img src="${UTILS.escapeHtml(img)}" style="margin-top:8px;max-height:100px;border-radius:8px;object-fit:cover;" onerror="this.remove()" />` : ''}
        </div>
        <span class="event-tag tag-${type}">${type.charAt(0).toUpperCase()+type.slice(1)}</span>
      </div>`;
  }

  function render() {
    const list = document.getElementById('lostfound-list');
    if (!list) return;

    const filtered = activeFilter === 'all'
      ? allItems
      : allItems.filter(item => {
          const d = item.data ? item.data() : item;
          return (d.type || '').toLowerCase() === activeFilter;
        });

    if (filtered.length === 0) {
      list.innerHTML = UTILS.emptyState('📦', 'No lost & found items yet.');
      return;
    }
    list.innerHTML = filtered.map(buildCard).join('');
  }

  function updateStats() {
    const badge  = document.getElementById('badge-lostfound');
    const statEl = document.getElementById('val-lostfound');
    const count  = allItems.length;
    if (badge)  { badge.textContent = count; badge.classList.toggle('visible', count > 0); }
    if (statEl) statEl.textContent = count;
  }

  function init() {
    // Filter pills
    document.querySelectorAll('#lf-filter .pill').forEach(pill => {
      pill.addEventListener('click', () => {
        document.querySelectorAll('#lf-filter .pill').forEach(p => p.classList.remove('active'));
        pill.classList.add('active');
        activeFilter = pill.dataset.filter;
        render();
      });
    });

    if (!FIREBASE.ready()) { useDemoData(); return; }

    const col = FIREBASE.collection('lost_found');
    if (!col) { useDemoData(); return; }

    unsubscribe = col
      .orderBy('timestamp', 'desc')
      .limit(80)
      .onSnapshot(snapshot => {
        allItems = [];
        snapshot.forEach(doc => allItems.push(doc));
        updateStats();
        render();
      }, err => {
        console.warn('[LostFound] Firestore error:', err);
        useDemoData();
      });
  }

  function useDemoData() {
    const now = new Date();
    const demo = [
      { id: 'lf1', type: 'lost',  itemName: 'Brown Leather Wallet',    location: 'Gate A',     timestamp: new Date(now - 10*60000), description: 'Contains ID cards and cash. Reward offered.' },
      { id: 'lf2', type: 'found', itemName: 'Pink Backpack',           location: 'Platform 3', timestamp: new Date(now - 25*60000), description: 'Found near ticketing counter. Contains books.' },
      { id: 'lf3', type: 'lost',  itemName: 'Black Umbrella',          location: 'Exit B',     timestamp: new Date(now - 55*60000), description: 'Handle has a red ribbon.' },
      { id: 'lf4', type: 'found', itemName: 'Samsung Galaxy (Black)',  location: 'Food Court',  timestamp: new Date(now - 90*60000), description: 'Phone found on bench, screen cracked.' },
      { id: 'lf5', type: 'lost',  itemName: 'Child\'s Red Cap',         location: 'Entry Hall', timestamp: new Date(now - 5*60000),  description: 'Small size, has Doraemon print.' },
    ];
    allItems = demo.map(d => ({ id: d.id, data: () => d }));
    updateStats();
    render();
  }

  function destroy() { if (unsubscribe) unsubscribe(); }

  return { init, destroy };
})();

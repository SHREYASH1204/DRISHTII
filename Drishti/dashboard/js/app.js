// ─── App Router — wires everything together ────────────────────────

const APP = {};

document.addEventListener('DOMContentLoaded', () => {

  // ── Start clock ──────────────────────────────────────────────────
  UTILS.startClock();

  // ── Sidebar navigation ───────────────────────────────────────────
  const navItems = document.querySelectorAll('.nav-item');
  const pages    = document.querySelectorAll('.page');

  const pageModules = {
    overview:  { title: 'Overview',            subtitle: 'Organizer Command Center',    init: () => OverviewModule.init()   },
    cameras:   { title: 'Live Cameras',         subtitle: 'CCTV Feed Management',        init: () => CameraManager.init()    },
    alerts:    { title: 'Crowd Density Alerts', subtitle: 'Real-time alert stream',      init: () => AlertsModule.init()     },
    missing:   { title: 'Missing Persons',      subtitle: 'Face detection tracker',      init: () => MissingModule.init()    },
    lostfound: { title: 'Lost & Found',         subtitle: 'Item & person registry',      init: () => LostFoundModule.init()  },
    reports:   { title: 'Incident Reports',     subtitle: 'Field volunteer submissions', init: () => ReportsModule.init()    },
    map:       { title: 'Crowd Density Heatmap',subtitle: 'Spatial alert distribution',  init: () => HeatmapModule.init()    },
  };

  const initialised = new Set();

  function navigate(pageId) {
    navItems.forEach(n => n.classList.toggle('active', n.dataset.page === pageId));
    pages.forEach(p => p.classList.toggle('active', p.id === `page-${pageId}`));

    const meta = pageModules[pageId];
    if (meta) {
      const title    = document.getElementById('page-title');
      const subtitle = document.getElementById('page-subtitle');
      if (title)    title.textContent    = meta.title;
      if (subtitle) subtitle.textContent = meta.subtitle;

      if (!initialised.has(pageId)) {
        initialised.add(pageId);
        meta.init();
      }
    }
  }

  // Expose navigate globally for inline onclick buttons
  APP.navigate = navigate;
  window.APP   = APP;

  navItems.forEach(item => {
    item.addEventListener('click', () => navigate(item.dataset.page));
  });

  // ── Mobile sidebar toggle ────────────────────────────────────────
  const menuToggle = document.getElementById('menu-toggle');
  const sidebar    = document.getElementById('sidebar');
  if (menuToggle && sidebar) {
    menuToggle.addEventListener('click', () => sidebar.classList.toggle('open'));
    document.addEventListener('click', e => {
      if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }

  // ── Initialise default page (Overview) ──────────────────────────
  navigate('overview');

  // Lazy-load all other Firebase modules in background
  setTimeout(() => {
    ['alerts', 'missing', 'lostfound', 'reports'].forEach(page => {
      if (!initialised.has(page)) {
        initialised.add(page);
        pageModules[page].init();
      }
    });
  }, 1000);

  // ── Firebase connection status indicator ────────────────────────
  if (FIREBASE.ready()) {
    FIREBASE.db.collection('alerts').limit(1).get()
      .then(() => {
        document.getElementById('fb-status-dot').className   = 'status-dot connected';
        document.getElementById('fb-status-text').textContent = 'Firebase Live';
        UTILS.showToast('Connected to Firebase — live data active', 'success');
      })
      .catch(() => {
        document.getElementById('fb-status-dot').className   = 'status-dot error';
        document.getElementById('fb-status-text').textContent = 'Firebase Error';
        UTILS.showToast('Firebase connection error', 'warn');
      });
  } else {
    document.getElementById('fb-status-dot').className   = 'status-dot error';
    document.getElementById('fb-status-text').textContent = 'Firebase Offline';
    UTILS.showToast('Firebase not configured — showing demo data', 'warn');
  }

  // ── Keyboard shortcuts ───────────────────────────────────────────
  document.addEventListener('keydown', e => {
    if (e.altKey) {
      const map = { '1':'overview','2':'cameras','3':'alerts','4':'missing','5':'lostfound','6':'reports','7':'map' };
      if (map[e.key]) { e.preventDefault(); navigate(map[e.key]); }
    }
  });

});

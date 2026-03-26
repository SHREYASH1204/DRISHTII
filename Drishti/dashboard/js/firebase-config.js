// ─── Firebase Config — drishti-2e6d4 ───────────────────────────────
const firebaseConfig = {
  apiKey:            "AIzaSyBK_rK4q4WaxT2zE9BIb01LP-TrMgDK9so",
  authDomain:        "drishti-2e6d4.firebaseapp.com",
  projectId:         "drishti-2e6d4",
  storageBucket:     "drishti-2e6d4.firebasestorage.app",
  messagingSenderId: "317901724057",
  appId:             "1:317901724057:web:48d440a3e05463a4649b08",
  measurementId:     "G-ZZTT1NLMW1"
};

let db = null;
let firebaseReady = false;

try {
  firebase.initializeApp(firebaseConfig);
  db = firebase.firestore();
  firebaseReady = true;
  console.log('[Firebase] Connected to drishti-2e6d4');
} catch (e) {
  console.warn('[Firebase] Init failed:', e.message);
}

window.FIREBASE = {
  db,
  ready: () => firebaseReady,
  collection: (name) => db ? db.collection(name) : null,
};

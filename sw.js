/* The service worker of the site, so that it opens offline and can be installed: the page and the code of
   How to say it are kept when it is installed; the words, the dictionaries and the translations of the page
   are kept as they are opened, shown from the cache and refreshed in the background; the page itself always
   comes from the network first, so that a new version is seen as soon as it is published. The translator
   (run.app) and every other site are left alone, except the fonts of Google: the recordings of the forms,
   on Wikimedia Commons, are not kept, so that the cache does not grow with every one listened to. Bump V
   when the code of How to say it or the shape of its data change: the caches of the old version are then
   deleted. */
var V = '2', SHELL = 'shell-' + V, RUN = 'run-' + V;
var PRE = ['./', 'come-si-dice/csd.js', 'come-si-dice/meta.json', 'come-si-dice/map.svg', 'come-si-dice/rand.json',
           'logo/mark.svg', 'logo/icon-192.png', 'manifest.webmanifest'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(SHELL).then(function (c) {
    return c.addAll(PRE.map(function (u) { return new Request(u, { cache: 'reload' }); }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== SHELL && k !== RUN; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

// the copy in the cache at once, and the one of the network for the next time
function fresh(e) {
  return caches.open(RUN).then(function (c) {
    return c.match(e.request).then(function (hit) {
      var net = fetch(e.request).then(function (r) {
        if (r.ok || r.type === 'opaque') c.put(e.request, r.clone());
        return r;
      });
      if (hit) { e.waitUntil(net.catch(function () {})); return hit; }
      return net;
    });
  });
}

self.addEventListener('fetch', function (e) {
  var r = e.request, u = new URL(r.url);
  if (r.method !== 'GET') return;
  if (u.origin !== location.origin) {
    if (u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com') e.respondWith(fresh(e));
    return;
  }
  if (r.mode === 'navigate') {
    e.respondWith(fetch(r).then(function (res) {
      if (res.ok) { var copy = res.clone(); caches.open(SHELL).then(function (c) { c.put(r, copy); }); }
      return res;
    }).catch(function () {
      return caches.match(r, { ignoreSearch: true }).then(function (hit) { return hit || caches.match('./'); });
    }));
    return;
  }
  // the shell from its own cache, refreshed in the background; everything else of the site as it is opened
  e.respondWith(caches.open(SHELL).then(function (c) {
    return c.match(r).then(function (hit) {
      if (!hit) return fresh(e);
      e.waitUntil(fetch(r).then(function (res) { if (res.ok) return c.put(r, res); }).catch(function () {}));
      return hit;
    });
  }));
});

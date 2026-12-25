/* The service worker of the site, so that it opens offline and can be installed. The pages, the code of How
   to say it and the files that must agree with it (meta.json, the lists abc/ and v/, which give places in each
   other, rand.json) always come from the network first, past the cache of the browser, so that a new version is
   seen whole as soon as it is published; the copy kept is used only offline. The words (d/), the search (q/)
   and the dictionaries (dict/, one file per initial) are kept as they are opened (those of padella, the
   word the page opens on, at once, so that a first visit opens offline too), shown from the cache and refreshed
   in the background, also past the cache of the browser. What a first visit loaded before this worker took the
   page over (the page itself, a page of a variety too, the words it opened on and the fonts) is sent here by the page
   and kept the same way. A page of a variety never opened, offline, gets a short page that says so. The translator (run.app) and every other site are left alone, except the fonts of Google, kept
   only when their answer can be read (the stylesheet and the font files the page asks for); the recordings of
   the forms, on Wikimedia Commons, are not kept, so that the cache does not grow with every one listened to.
   Bump V when the code of How to say it or the shape of its data change: the caches of the old version are
   then deleted. */
var V = '5', SHELL = 'shell-' + V, RUN = 'run-' + V;
var PRE = ['./', 'come-si-dice/csd.js', 'come-si-dice/meta.json', 'come-si-dice/map.svg', 'come-si-dice/rand.json',
           'come-si-dice/d/pa.json', 'come-si-dice/q/pa.json', 'logo/mark.svg', 'logo/icon-192.png', 'manifest.webmanifest'];
// the files that go together with the page and the code: from the network first
// the fonts of Google, the only files of another site that are kept
var FONTS = /^fonts\.(googleapis|gstatic)\.com$/;
var FIRST = /\/come-si-dice\/(csd\.js|meta\.json|rand\.json|abc\/|v\/)/;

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

// a copy is kept only of an answer that can be read: an opaque one would count for megabytes in the quota
// (the copy is taken at once, before the page reads the answer)
function keep(name, r, res) {
  if (!res.ok || res.type === 'opaque') return Promise.resolve();
  var copy = res.clone(), u = new URL(r.url);
  // a file of the site whose address carries its version (csd.js?v=...) replaces the copies of the versions before
  return caches.open(name).then(function (c) {
    return (u.search && u.origin === location.origin ? c.delete(r, { ignoreSearch: true }) : Promise.resolve()).then(function () { return c.put(r, copy); });
  });
}

// the files of the site that a page loaded before this worker controlled it (the page itself, its words, ...): kept in the
// cache where their own requests would have put them, unless a copy is there already
self.addEventListener('message', function (e) {
  var urls = e.data && e.data.keep;
  if (!Array.isArray(urls)) return;
  e.waitUntil(Promise.all(urls.map(function (u) {
    var url = new URL(u, location.href), font = FONTS.test(url.hostname);
    if (url.origin !== location.origin && !font || /\/sw\.js$/.test(url.pathname)) return null;
    url.hash = '';
    // the fonts go where fresh() looks for them
    var r = new Request(url.href), name = font || /\/come-si-dice\/(d|q)\/|\/dict\/|\/i18n\/|\/conj\//.test(url.pathname) ? RUN : SHELL;
    return caches.match(r).then(function (hit) {
      if (!hit) return fetch(r, { cache: 'no-cache' }).then(function (res) { return keep(name, r, res); });
    }).catch(function () {});
  })));
});

// the network first, past the cache of the browser; offline, the copy kept in any of the caches
function first(e, name) {
  var r = e.request;
  return fetch(r, { cache: 'no-cache' }).then(function (res) {
    e.waitUntil(keep(name, r, res));
    return res;
  }).catch(function (err) {
    return caches.match(r, { ignoreSearch: true }).then(function (hit) { if (hit) return hit; throw err; });
  });
}

// the copy in the cache at once, and the one of the network for the next time
function fresh(e) {
  var r = e.request;
  return caches.open(RUN).then(function (c) {
    return c.match(r).then(function (hit) {
      var net = fetch(r, { cache: 'no-cache' }).then(function (res) { e.waitUntil(keep(RUN, r, res)); return res; });
      if (hit) { e.waitUntil(net.catch(function () {})); return hit; }
      return net;
    });
  });
}

// a page of a variety that was never opened, offline: a short page that says so, rather than the home page
function away() {
  return new Response('<!DOCTYPE html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
    '<title>Offline · Vernacvla Italiæ</title><style>body{font:1.1rem/1.5 Georgia,serif;max-width:32em;margin:3em auto;padding:0 1em;color:#2a2438;background:#f6f3fa}a{color:#6b3fa8}' +
    '@media (prefers-color-scheme: dark){body{color:#e8e2f3;background:#1d1a28}a{color:#c9b3ee}}</style>' +
    '<h1>Sei offline</h1><p>Questa pagina non è ancora salvata sul dispositivo: si salva quando la si apre in linea.</p>' +
    '<p lang="en">You are offline: this page is not saved on this device yet; it is saved when it is opened online.</p>' +
    '<p><a href="./">Pagina principale <span lang="en">/ Home page</span></a></p></html>',
    { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
}

self.addEventListener('fetch', function (e) {
  var r = e.request, u = new URL(r.url);
  if (r.method !== 'GET') return;
  if (u.origin !== location.origin) {
    if (FONTS.test(u.hostname)) e.respondWith(fresh(e));
    return;
  }
  if (r.mode === 'navigate') {
    e.respondWith(fetch(r, { cache: 'no-cache' }).then(function (res) {
      e.waitUntil(keep(SHELL, r, res));
      return res;
    }).catch(function () {
      // the home page answers to its own address only, with or without a query or index.html; a page of a variety to its
      // address with or without .html (siciliano.html and siciliano are the same page)
      var home = /\/(index\.html)?$/.test(u.pathname),
          twin = /\.html$/.test(u.pathname) ? u.pathname.replace(/\.html$/, '') : u.pathname + '.html';
      return caches.match(r, { ignoreSearch: true }).then(function (hit) {
        return hit || (home ? caches.match('./') : caches.match(new Request(location.origin + twin), { ignoreSearch: true }));
      })
        .then(function (hit) { return hit || away(); });
    }));
    return;
  }
  if (FIRST.test(u.pathname)) { e.respondWith(first(e, SHELL)); return; }
  // the rest of the shell from its own cache, refreshed in the background; everything else of the site as it is opened
  e.respondWith(caches.open(SHELL).then(function (c) {
    return c.match(r).then(function (hit) {
      if (!hit) return fresh(e);
      e.waitUntil(fetch(r, { cache: 'no-cache' }).then(function (res) { return keep(SHELL, r, res); }).catch(function () {}));
      return hit;
    });
  }));
});

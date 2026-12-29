/* How to say it: draws a word of come-si-dice/d/ in the section #words of the home page, which loads
   this file only when the section is near (or a link asks for a word). The data are written by
   scripts/words.py; the language and the theme are those of the home page. */
(function () {
  var B = 'come-si-dice/', root = document.documentElement, out = document.getElementById('wout');
  var META = fetch(B + 'meta.json').then(function (r) { return r.json(); });
  var SVG = fetch(B + 'map.svg').then(function (r) { return r.text(); });
  var cache = {}, VAR, CIT, SRC, MAIL, SPK = [], WHERE = {}, shown = null, last = null, asked = 0;
  var NS = 'http://www.w3.org/2000/svg', COLOURS = 7;

  function esc(x) { return String(x == null ? '' : x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function bi(it, en) { return '<span data-l="en">' + en + '</span><span data-l="it" lang="it">' + it + '</span>'; }
  // a message written after the page was translated: its Italian through the translation of the interface (window.T), as
  // the messages of the dictionary, in the language of the page when there is one
  function biT(it, en) {
    var t = window.T ? window.T(it) : it;
    return t === it ? bi(it, en) : '<span data-l="en">' + en + '</span><span data-l="it" lang="' + document.documentElement.lang + '">' + t + '</span>';
  }
  function en() { return root.getAttribute('data-base') === 'en'; }
  // the place of a form, in English when the data give it (Tuscany for Toscana)
  function place(p) { return en() && WHERE[p] || p; }
  function fc(i) { return i >= 0 && i < COLOURS ? String(i + 1) : 'q'; }
  function src(r, x) { return typeof r === 'number' ? SRC[r] : x.src[r]; }
  function star(refs, x) { return refs.every(function (r) { var s = src(r, x); return s && s[6]; }); }
  // a shard that is not there has no words; one that cannot be fetched (offline) is an error, asked again next time
  function shard(slug) {
    var p = slug.slice(0, 2);
    if (!cache[p]) cache[p] = fetch(B + 'd/' + p + '.json').then(function (r) { return r.ok ? r.json() : {}; })
      .catch(function (e) { delete cache[p]; throw e; });
    return cache[p];
  }
  // the page of the variety, open on the same word
  function vlink(c, slug) { return '<a href="' + VAR[c][3] + '#w=' + encodeURIComponent(slug) + '">' + bi(esc(VAR[c][0]), esc(VAR[c][1])) + '</a>'; }
  function mail(it, c) {
    return '<a class="pr" href="mailto:' + MAIL + '?subject=' + encodeURIComponent('Come si dice ' + it + ' in ' + VAR[c][0]) + '">' +
      bi('conosci la forma? scrivici', 'do you know the form? write to us') + '</a>';
  }
  function srcLinks(refs, x, url) {
    return refs.map(function (r, i) {
      var s = src(r, x), u = i === 0 && url ? url : s[3], st = s[6] ? '*' : '';
      var t = s[7] && s[7] !== s[0] ? bi(esc(s[0] + st), esc(s[7] + st)) : esc(s[0] + st);   // Petronella e / and Fiorenzo
      var title = (en() ? s[2] : s[1]) + (s[4] ? ' (' + (en() ? s[5] : s[4]) + ')' : '');
      return u ? '<a href="' + esc(u) + '" title="' + esc(title) + '">' + t + '</a>' : '<span title="' + esc(title) + '">' + t + '</span>';
    }).join(', ');
  }

  // the recordings of the forms (w[5]), on Wikimedia Commons: AUD[variety][form] = [first two letters of the md5 of
  // the file, rest of its name after the prefix of its speaker (null or left out: the form), speaker (left out: the
  // first)]; played as the MP3 that Commons makes of every file, or as the file itself
  var AUD = {}, AU = null, playing = null;
  function rec(c, f) {
    var r = AUD[c] && AUD[c][f];
    if (!r) return null;
    var s = SPK[r[2] || 0];
    return { h: r[0], s: s, name: (s[6] + (r[1] == null ? f + s[7] : r[1])).replace(/ /g, '_') };
  }
  function rurl(r, mp3) {
    var n = encodeURIComponent(r.name), h = r.h;
    return 'https://upload.wikimedia.org/wikipedia/commons/' + (mp3 ? 'transcoded/' : '') + h[0] + '/' + h + '/' + n + (mp3 ? '/' + n + '.mp3' : '');
  }
  function rpage(r) { return 'https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(r.name); }
  // who speaks, the license and the source; as HTML, with the profile of the speaker and the page of the file
  function credit(r, html) {
    var s = r.s, at = s[2] ? ' (' + (en() ? s[3] : s[2]) + ')' : '', who = html && s[4] ? '<a href="' + esc(s[4]) + '">' + esc(s[0]) + '</a>' : esc(s[0]);
    return (en() ? 'Recording: ' : 'Registrazione: ') + who + esc(at + ', ' + s[1] + ', ' + s[5]) + (html ? ', <a href="' + esc(rpage(r)) + '">Commons</a>' : '');
  }
  function play(c, f) {
    var r = rec(c, f);
    if (!r) return '';
    var t = en() ? 'Listen to ' + f : 'Ascolta ' + f;
    return '<button type="button" class="play" data-v="' + c + '" data-f="' + esc(f) + '" aria-label="' + esc(t) + '" title="' + credit(r) + '">▶\uFE0E</button>';
  }
  function stop() {
    if (!playing) return;
    playing.textContent = '▶\uFE0E'; playing.setAttribute('aria-label', playing.dataset.l); playing = null;
  }
  out.addEventListener('click', function (e) {
    var b = e.target.closest('.play'), r = b && rec(b.dataset.v, b.dataset.f);
    if (!r) return;
    if (playing === b) { AU.pause(); return; }
    if (!AU) {
      AU = new Audio(); AU.preload = 'none';
      // a pause of the recording before is seen only after the next one has started: then it is not paused
      var idle = function () { if (AU.paused) stop(); };
      AU.addEventListener('ended', idle); AU.addEventListener('pause', idle);
      // the MP3 of Commons missing, the file itself
      AU.addEventListener('error', function () { if (AU.mp3 && playing) { AU.mp3 = false; AU.src = rurl(AU.r, false); AU.play().catch(stop); } else stop(); });
    }
    if (playing) AU.pause();
    stop();
    playing = b; b.dataset.l = b.getAttribute('aria-label'); b.textContent = '■'; b.setAttribute('aria-label', en() ? 'Stop' : 'Ferma');
    AU.r = r; AU.mp3 = true; AU.src = rurl(r, true); AU.play().catch(function () {});
    // who speaks, under the form, so that it is seen on a phone too
    var box = b.closest('.tip') || b.parentNode;
    if (!box.querySelector('.rec')) box.insertAdjacentHTML('beforeend', ' <span class="rec">' + credit(r, true) + '</span>');
  });

  var now = null;   // the word on screen, for the buttons copy and correct of the section
  function draw(slug, w) {
    now = w; AUD = w[5] || {};
    if (playing) { AU.pause(); stop(); }
    var it = w[0], nv = w[1], fams = w[2], forms = w[3], x = w[4] || { src: {} }, hand = !!w[4], h = '', key = '', rows = '', gaps = [];
    var ten = x.en || it;
    var cnt = function (n) { return bi(n + ' varietà', n + (n === 1 ? ' variety' : ' varieties')); };
    h += '<h3 class="wt">' + (hand ? bi(esc(it), esc(ten)) + '<small>' + bi(esc(ten), esc(it)) + ' · ' + cnt(nv) + '</small>'
      : esc(it) + '<small>' + bi('', 'Italian · ') + cnt(nv) + '</small>') + '</h3>';
    h += hand && x.intro.it ? '<p class="story" data-l="it" lang="it">' + x.intro.it + '</p><p class="story" data-l="en">' + x.intro.en + '</p>'
      : '<p class="story">' + bi('Le forme di «' + esc(it) + '» nei dizionari del sito, varietà per varietà, con la fonte di ognuna.',
        'The forms of Italian “' + esc(it) + '” in the dictionaries of the site, variety by variety, each with its source.') + '</p>';
    // the key of the map
    if (hand) fams.forEach(function (f, i) {
      key += '<li><i class="sw f' + fc(i) + '"></i><a href="#fam-' + slug + '-' + i + '">' + bi(esc(f[0].it), esc(f[0].en)) + '</a>' +
        (f[2].etymon ? ' <em>' + bi(esc(f[2].etymon), esc(f[2].etymon_en || f[2].etymon)) + '</em>' : '') + ' <span class="small">' + f[1] + '</span></li>';
    });
    else {
      fams.slice(0, COLOURS).forEach(function (f, i) { key += '<li><i class="sw f' + (i + 1) + '"></i><i>' + esc(f[0]) + '</i> <span class="small">' + f[1] + '</span></li>'; });
      if (fams.length > COLOURS) key += '<li><i class="sw fq"></i>' + bi('altre forme (' + (fams.length - COLOURS) + ' gruppi)', 'other forms (' + (fams.length - COLOURS) + ' groups)') + '</li>';
    }
    // the striped and the hatched shapes are in the key only when the map has them
    var pl = {};
    Object.keys(forms).forEach(function (c) { forms[c].forEach(function (f) { var k = c + (c === 'cit' && f[2] ? '|' + f[2] : ''); (pl[k] = pl[k] || {})[fc(f[3])] = 1; }); });
    var striped = Object.keys(pl).some(function (k) { return Object.keys(pl[k]).length > 1; });
    var hatched = Object.keys(VAR).some(function (c) { return c !== 'cit' && !forms[c]; }) || Object.keys(CIT).some(function (r) { return !pl['cit|' + r]; });
    if (striped) key += '<li><i class="sw mixsw"></i>' + bi(hand ? 'a righe: forme di due famiglie nella stessa varietà' : 'a righe: forme di due gruppi nella stessa varietà',
      hand ? 'striped: forms of two families in the same variety' : 'striped: forms of two groups in the same variety') + '</li>';
    if (hatched) key += '<li><i class="sw gap"></i>' + bi('nessuna forma nelle fonti che abbiamo', 'no form in the sources we have') + '</li>';
    var anyStar = Object.keys(forms).some(function (c) { return forms[c].some(function (f) { return star(f[1], x); }); });
    if (anyStar) key += '<li><i class="sw f1 faint"></i>' + bi('* forma da una fonte che possiamo citare solo per la ricerca', '* form from a source we may cite for research only') + '</li>';
    h += '<figure class="wmap"></figure><ul class="keyl">' + key + '</ul><p class="small">' +
      (hand ? bi('Accanto a ogni famiglia, il numero di varietà che la hanno.', 'Next to each family, the number of varieties that have it.')
        : bi('Colori dati in automatico per somiglianza delle forme, senza etimologia; accanto a ogni gruppo, il numero di varietà che lo hanno.',
          'Colors given automatically by likeness of the forms, with no etymology; next to each group, the number of varieties that have it.')) + '</p>';
    if (x.ais) h += '<p class="small">' + bi('La stessa parola su 407 punti d’inchiesta', 'The same word on 407 survey points') + ': <a href="' + esc(x.ais.url) + '">AIS, ' +
      bi('carta', 'map') + ' ' + esc(x.ais.map) + ', ' + esc(x.ais.title) + '</a> (' + bi('Jaberg e Jud', 'Jaberg and Jud') + ', 1928-1940, NavigAIS).</p>';
    // the families, with their story (hand-made words only)
    if (hand) {
      h += '<h4>' + bi('Famiglie', 'Families') + '</h4>';
      fams.forEach(function (f, i) {
        var g = f[2], members = [];
        Object.keys(VAR).forEach(function (c) {
          var fs = (forms[c] || []).filter(function (r) { return r[3] === i; }), seen = [];
          fs.forEach(function (r) { var t = r[0] + (star(r[1], x) ? '*' : ''); if (seen.indexOf(t) < 0) seen.push(t); });
          if (seen.length) members.push(bi(esc(VAR[c][0]), esc(VAR[c][1])) + ' <i>' + esc(seen.join(', ')) + '</i>');
        });
        var one = members.length === 1 && members[0].indexOf(',') < 0;
        h += '<div class="fam" id="fam-' + slug + '-' + i + '" style="border-left-color: var(--c' + fc(i) + ')"><h5><i class="sw f' + fc(i) + '"></i>' +
          bi(esc(f[0].it), esc(f[0].en)) + (g.etymon ? ' <span class="et">' + bi(esc(g.etymon), esc(g.etymon_en || g.etymon)) + '</span>' : '') + '</h5>' +
          (g.note && g.note.it ? '<p data-l="it" lang="it">' + g.note.it + '</p><p data-l="en">' + g.note.en + '</p>'
            : '<p class="small">' + (one ? bi('Non abbiamo trovato una fonte per l’origine di questa forma.', 'We found no source for the origin of this form.')
              : bi('Non abbiamo trovato una fonte per l’origine di queste forme.', 'We found no source for the origin of these forms.')) + '</p>') +
          (g.sources ? '<p class="src">' + bi('fonti', 'sources') + ': ' + g.sources.map(function (s) { return '<a href="' + esc(s.url) + '">' + esc(s.title) + '</a>'; }).join(' · ') + '</p>' : '') +
          (g.cognates ? '<p class="cog">' + bi('Parole della stessa origine', 'Words of the same origin') + ': ' + g.cognates.map(function (c) {
            var gl = c.gloss ? (c.gloss.split(' / ').concat([c.gloss])).slice(0, 2) : null;
            return '<span>' + bi(esc(c.lang_it), esc(c.lang_en)) + ' <a href="' + esc(c.url) + '"><i>' + esc(c.form) + '</i></a>' + (gl ? ' ' + bi(esc(gl[0]), esc(gl[1])) : '') + '</span>';
          }).join(', ') + '</p>' : '') +
          (members.length ? '<p class="members">' + members.join('; ') + '</p>' : '') + '</div>';
      });
    }
    // the forms, variety by variety
    var vn = en() ? 1 : 0;   // in the alphabetical order of the language of the page
    Object.keys(VAR).sort(function (a, b) { return VAR[a][vn].localeCompare(VAR[b][vn], vn ? 'en' : 'it'); }).forEach(function (c) {
      var fs = forms[c];
      if (!fs) {
        if (!hand) { gaps.push(c); return; }
        var g = x.gaps[c];
        rows += '<tr class="gap" data-v="' + c + '"><td class="v">' + vlink(c, slug) + '</td><td>— <span class="src">' + (g ? bi(g.it, g.en) + ' ' : '') + mail(it, c) + '</span></td></tr>';
        return;
      }
      rows += '<tr data-v="' + c + '"><td class="v">' + vlink(c, slug) + '</td><td>' + fs.map(function (f) {
        var k = fc(f[3]), s = star(f[1], x), note = f[5];
        return '<div><i class="sw f' + k + '"></i><i class="f">' + esc(f[0]) + (s ? '*' : '') + '</i>' + play(c, f[0]) +
          (f[2] ? ' <span class="small">(' + esc(place(f[2])) + ')</span>' : '') + ' <span class="src">' + srcLinks(f[1], x, f[4]) + '</span>' +
          (note ? ' <span class="small">' + bi(note.it, note.en) + '</span>' : '') + '</div>';
      }).join('') + '</td></tr>';
    });
    h += '<h4>' + bi('Forme', 'Forms') + '</h4><table class="forms"><tr><th>' + biT('varietà', 'variety') + '</th><th>' + bi('forme e fonti', 'forms and sources') + '</th></tr>' + rows + '</table>';
    if (gaps.length) h += '<p class="gaps">' + bi('Nessuna forma nei dizionari che abbiamo per', 'No form in the dictionaries we have for') + ' ' +
      gaps.map(function (c) {
        return '<a class="pr" href="mailto:' + MAIL + '?subject=' + encodeURIComponent('Come si dice ' + it + ' in ' + VAR[c][0]) + '">' + bi(esc(VAR[c][0]), esc(VAR[c][1])) + '</a>';
      }).join(', ') + ' ' + bi('(conosci la forma? scrivici)', '(do you know the form? write to us)') + '.</p>';
    h += '<p class="small">' + bi('Le forme vengono dai dizionari del sito e dai vocabolari citati accanto, nella grafia della loro fonte; un asterisco segna le fonti che possiamo citare solo per la ricerca, e ogni forma va ancora controllata da chi parla la varietà.',
      'The forms come from the dictionaries of the site and from the vocabularies cited next to them, in the spelling of their source; an asterisk marks the sources we may cite for research only, and every form is still to be checked by a speaker of the variety.') + '</p>';
    if (Object.keys(AUD).length) {
      var one = !AUD.scn || Object.keys(AUD.scn).every(function (f) { return !AUD.scn[f][2]; });
      h += '<p class="small">' + bi('Le registrazioni (▶) vengono da Lingua Libre e da Wikimedia Commons' +
        (AUD.scn ? (one ? '; quelle in siciliano sono di un parlante di Gela' : '; quelle in siciliano sono quasi tutte di un parlante di Gela') + ', e altrove la parola si può pronunciare diversamente' : '') + '.',
        'The recordings (▶) come from Lingua Libre and Wikimedia Commons' +
        (AUD.scn ? (one ? '; the Sicilian ones are of a speaker from Gela' : '; the Sicilian ones are almost all of a speaker from Gela') + ', and other places may pronounce the word differently' : '') + '.') + '</p>';
    }
    // a new word cross-fades into the old one where the browser can do it and the reader allows motion
    var swap = function () {
      out.innerHTML = h; out.removeAttribute('aria-busy');
      return SVG.then(function (svg) { if (shown === slug) paint(out.querySelector('.wmap'), svg, forms, x, it, slug); });
    };
    var fade = document.startViewTransition && drawn && drawn !== slug && !matchMedia('(prefers-reduced-motion: reduce)').matches;
    drawn = slug;
    // only the entry takes part in the cross-fade (root.wvt in the style), so that the rest of the page is not redrawn
    if (fade) {
      root.classList.add('wvt');
      var vt = document.startViewTransition(swap);
      vt.ready.catch(function () {});   // skipped when the next word comes first
      vt.finished.then(function () { if (drawn === slug) root.classList.remove('wvt'); }, function () { root.classList.remove('wvt'); });
    } else swap();
  }
  var drawn = null;

  // the map: every shape takes the colour of the family of its first form, striped when it has two
  var FORMS = {};
  function paint(fig, svg, forms, x, it, slug) {
    FORMS = forms;
    fig.innerHTML = svg + '<p class="hint">' + bi('tocca una regione per vederne le forme', 'tap a region to see its forms') + '</p>';
    var s = fig.querySelector('svg'), defs = s.querySelector('defs'), places = {};
    s.setAttribute('role', 'group'); s.setAttribute('aria-label', (en() ? 'Map: ' : 'Carta: ') + it);
    Object.keys(forms).forEach(function (c) {
      forms[c].forEach(function (f) {
        var k = c + (c === 'cit' && f[2] ? '|' + f[2] : '');
        (places[k] = places[k] || []).push([fc(f[3]), f[0], star(f[1], x)]);
      });
    });
    s.querySelectorAll('[data-v]').forEach(function (e) {
      var v = e.dataset.v, t = e.querySelector('title'), fs = places[v === 'cit' && t ? v + '|' + t.textContent : v];
      if (!fs) { e.setAttribute('class', 'gap'); return; }
      var fams = [], faint = fs[0][2];
      fs.forEach(function (f) { if (fams.indexOf(f[0]) < 0) { fams.push(f[0]); if (fams.length <= 2 && f[2]) faint = faint || fams.length === 2; } });
      if (fams.length > 1) {
        var id = 'm' + fams[0] + fams[1];
        if (!s.getElementById(id)) {
          var p = document.createElementNS(NS, 'pattern');
          p.setAttribute('id', id); p.setAttribute('width', 6); p.setAttribute('height', 6);
          p.setAttribute('patternUnits', 'userSpaceOnUse'); p.setAttribute('patternTransform', 'rotate(45)');
          p.innerHTML = '<rect width="6" height="6" class="f' + fams[0] + '"/><rect width="3" height="6" class="f' + fams[1] + '"/>';
          defs.appendChild(p);
        }
        e.setAttribute('class', 'mix' + (faint ? ' star' : '')); e.style.fill = 'url(#' + id + ')';
      } else e.setAttribute('class', 'f' + fams[0] + (fs[0][2] ? ' star' : ''));
    });
    Object.keys(places).forEach(function (k) {
      var v = k.split('|')[0], w = k.split('|')[1], pos = w ? CIT[w] : VAR[v] && VAR[v][2];
      if (!pos || !pos[1]) return;
      var p = pos[0], l = pos[1], seen = [], txt = [];
      places[k].forEach(function (f) { if (seen.indexOf(f[0]) < 0 && txt.length < 2) { seen.push(f[0]); txt.push(f[1] + (f[2] ? '*' : '')); } });
      var g = document.createElementNS(NS, 'g'), a = l[2];
      g.setAttribute('class', 'lab'); g.dataset.v = v; if (w) g.dataset.w = w;
      if (Math.abs(l[0] - p[0]) + Math.abs(l[1] - p[1]) > 10) {
        var ln = document.createElementNS(NS, 'line');
        ln.setAttribute('x1', p[0]); ln.setAttribute('y1', p[1]);
        ln.setAttribute('x2', l[0] + (a === 'start' ? 2 : a === 'end' ? -2 : 0)); ln.setAttribute('y2', l[1] - 2);
        g.appendChild(ln);
      }
      var tx = document.createElementNS(NS, 'text');
      // two forms when they fit, so that a label does not reach the next variety
      tx.setAttribute('x', l[0]); tx.setAttribute('y', l[1]); tx.setAttribute('text-anchor', a); tx.textContent = txt.join(' · ').length > 20 ? txt[0] : txt.join(' · ');
      g.appendChild(tx); s.appendChild(g);
    });
    // each region is a button, named with its variety and its forms, that Enter and Space press too; a small
    // dot has a wider invisible circle around it, which is easier to tap (a rect, so that phone() below does not see it)
    s.querySelectorAll('[data-v]').forEach(function (e) {
      var v = e.dataset.v, t = e.querySelector('title'), w = v === 'cit' ? (t ? t.textContent : e.dataset.w || null) : null, fs = here(forms[v], w);
      e.addEventListener('click', function () { mark(v, false, w); });
      if (e.tagName === 'g') return;   // a label: a click marks its variety, the keyboard goes by the regions
      e.setAttribute('tabindex', '0'); e.setAttribute('role', 'button');
      e.setAttribute('aria-label', (VAR[v] ? VAR[v][en() ? 1 : 0] : v) + (t && v === 'cit' ? ' (' + place(t.textContent) + ')' : '') + ': ' +
        (fs.length ? fs.map(function (f) { return f[0]; }).join(', ') : en() ? 'no form in the sources' : 'nessuna forma nelle fonti'));
      e.addEventListener('keydown', function (k) { if (k.key === 'Enter' || k.key === ' ') { k.preventDefault(); mark(v, true, w); } });
      // a focused region comes on top of the others, so that its outline is seen whole
      e.addEventListener('focus', function () { if (window.liftRegion) window.liftRegion(e); });
      if (e.tagName === 'circle') {
        var r = document.createElementNS(NS, 'rect'), cx = +e.getAttribute('cx'), cy = +e.getAttribute('cy');
        r.setAttribute('x', cx - 10); r.setAttribute('y', cy - 10); r.setAttribute('width', 20); r.setAttribute('height', 20); r.setAttribute('rx', 10);
        r.setAttribute('class', 'hit'); r.setAttribute('aria-hidden', 'true');
        r.addEventListener('click', function () { mark(v); });
        e.parentNode.insertBefore(r, e);
      }
    });
    if (window.rove) window.rove(s);
    // when the map is narrower than its full width (a phone, a tablet), the labels above would be too small to read:
    // they are hidden and the map is cut to Italy, the labels of the phone are laid out again for its width (phone
    // below), and a tap on a region shows all its forms above it
    var wide = 0;
    var fit = function () {
      var w = s.getBoundingClientRect().width, small = w > 0 && w < FULL;
      fig.classList.toggle('ph', small);
      s.setAttribute('viewBox', small ? PHONE.join(' ') : s.dataset.view);
      phone(s, small ? places : null, slug);
    };
    s.dataset.view = s.getAttribute('viewBox'); fit(); wide = s.getBoundingClientRect().width;
    if (window.ResizeObserver) new ResizeObserver(function () {
      var w = s.getBoundingClientRect().width;
      if (s.isConnected && Math.abs(w - wide) > 1) { wide = w; fit(); }
    }).observe(s);
  }

  // the labels of the phone: the first form of each variety ("…" when it has more), at a size readable on the screen,
  // each in the first free place around its region (the sea first) with a line from the region; a label that finds
  // no place without covering another label, a line or the land of another variety is left out, and the tap shows it
  var PHONE = [-8, -26, 316, 402], GRID = null, RES = 2, FULL = 735, LAID = {}, MINE = null, ADD = {};
  function grid(s) {
    // the map drawn once on a canvas, RES cells a unit: in each cell the index of the shape that covers it, or -1;
    // and the count of the cells with land in each rectangle from the top left corner (a summed-area table)
    if (GRID) return GRID;
    var W = PHONE[2] * RES, H = PHONE[3] * RES, own = new Int16Array(W * H).fill(-1);
    var cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    var cx = cv.getContext('2d', { willReadFrequently: true });
    s.querySelectorAll('path, circle').forEach(function (e, i) {
      var b = e.getBBox(), x0 = Math.max(0, Math.floor((b.x - PHONE[0]) * RES) - 1), y0 = Math.max(0, Math.floor((b.y - PHONE[1]) * RES) - 1);
      var x1 = Math.min(W, Math.ceil((b.x + b.width - PHONE[0]) * RES) + 1), y1 = Math.min(H, Math.ceil((b.y + b.height - PHONE[1]) * RES) + 1);
      if (x1 <= x0 || y1 <= y0) return;
      cx.setTransform(1, 0, 0, 1, 0, 0); cx.clearRect(x0, y0, x1 - x0, y1 - y0);
      cx.setTransform(RES, 0, 0, RES, -PHONE[0] * RES, -PHONE[1] * RES);
      if (e.tagName === 'circle') { cx.beginPath(); cx.arc(+e.getAttribute('cx'), +e.getAttribute('cy'), +e.getAttribute('r'), 0, 7); cx.fill(); }
      else cx.fill(new Path2D(e.getAttribute('d')));
      var d = cx.getImageData(x0, y0, x1 - x0, y1 - y0).data;
      for (var y = y0; y < y1; y++) for (var x = x0; x < x1; x++) if (d[((y - y0) * (x1 - x0) + x - x0) * 4 + 3] > 96) own[y * W + x] = i;
    });
    var land = new Uint8Array(s.querySelectorAll('path, circle').length + 1).fill(1); land[0] = 0;
    return (GRID = { own: own, W: W, H: H, land: table(own, W, H, land, null) });
  }
  // a summed-area table of the cells whose shape i has on[i + 1] (the sea is -1): t[(j + 1) * (W + 1) + i + 1] counts
  // those in rows 0..j, columns 0..i
  function table(own, W, H, on, t) {
    var W1 = W + 1, j, i, row, k = 0;
    t = t || new Int32Array(W1 * (H + 1));
    for (j = 0; j < H; j++) {
      row = 0;
      for (i = 0; i < W; i++, k++) { row += on[own[k] + 1]; t[(j + 1) * W1 + i + 1] = t[j * W1 + i + 1] + row; }
    }
    return t;
  }
  function sum(t, W, i0, i1, j0, j1) {
    var W1 = W + 1;
    return t[(j1 + 1) * W1 + i1 + 1] - t[j0 * W1 + i1 + 1] - t[(j1 + 1) * W1 + i0] + t[j0 * W1 + i0];
  }
  // c + 3 + 3 + ... (n times), added one by one as the cells were counted before, so that the costs are the same to the last bit
  function add3(c, n) { var t = ADD[c] || (ADD[c] = [c]); while (t.length <= n) t.push(t[t.length - 1] + 3); return t[n]; }
  // the labels are laid out after the map is drawn, when the browser is idle, and kept for the word and the width,
  // so that a change of language draws them again at once
  function later(f) { if (window.requestIdleCallback) requestIdleCallback(f, { timeout: 300 }); else setTimeout(f, 0); }
  function phone(s, places, slug) {
    s.querySelectorAll('.plab').forEach(function (e) { e.remove(); });
    s.removeAttribute('data-laid');
    var job = s._job = {}, w = s.getBoundingClientRect().width, px = w / PHONE[2];
    if (!places || !px) { s.dataset.laid = 1; return; }
    var key = slug + '|' + Math.round(w);
    if (LAID[key]) { put(s, LAID[key], false); return; }
    later(function () {
      if (s._job !== job || !s.isConnected) return;
      put(s, LAID[key] = layout(s, places, px), true);
    });
  }
  function put(s, lay, fresh) {
    lay.labs.forEach(function (l) {
      var g = document.createElementNS(NS, 'g'), tx = document.createElementNS(NS, 'text');
      g.setAttribute('class', 'plab' + (fresh ? ' new' : '')); g.dataset.v = l.v; g.style.fontSize = lay.fs + 'px'; g.style.strokeWidth = (lay.fs * .3) + 'px';
      // the line over a thin edge of the colour of the page, so that it shows on every colour of the land
      [['h', 2.6], ['', 1]].forEach(function (k) {
        var ln = document.createElementNS(NS, 'line');
        ln.setAttribute('x1', l.L[0]); ln.setAttribute('y1', l.L[1]); ln.setAttribute('x2', l.L[2]); ln.setAttribute('y2', l.L[3]);
        if (k[0]) ln.setAttribute('class', k[0]);
        ln.style.strokeWidth = (k[1] / lay.px) + 'px'; g.appendChild(ln);
      });
      tx.setAttribute('x', l.x); tx.setAttribute('y', l.y); tx.textContent = l.txt;
      g.appendChild(tx); s.appendChild(g);
      g.addEventListener('click', function () { mark(l.v, false, l.w); });
    });
    s.dataset.laid = 1;
  }
  function layout(s, places, px) {
    var G = grid(s), shapes = s.querySelectorAll('path, circle'), fs = 9.6 / px, gap = 1.2, items = [];
    var at = function (x, y) {
      var i = Math.floor((x - PHONE[0]) * RES), j = Math.floor((y - PHONE[1]) * RES);
      return i < 0 || j < 0 || i >= G.W || j >= G.H ? -2 : G.own[j * G.W + i];
    };
    var box = document.createElementNS(NS, 'g'), probe = document.createElementNS(NS, 'text');
    box.setAttribute('class', 'plab'); box.style.fontSize = fs + 'px'; box.appendChild(probe); s.appendChild(box);
    Object.keys(places).forEach(function (k) {
      var v = k.split('|')[0], w = k.split('|')[1], pos = w ? CIT[w] : VAR[v] && VAR[v][2];
      if (!pos || !pos[1]) return;
      var mine = {}, p = pos[0].slice();
      shapes.forEach(function (e, i) {
        var t = e.querySelector('title');
        if (e.dataset.v === v && (!w || t && t.textContent === w)) {
          mine[i] = 1;
          if (e.tagName === 'circle') p = [+e.getAttribute('cx'), +e.getAttribute('cy')];
        }
      });
      var fs0 = places[k], seen = [];
      fs0.forEach(function (f) { if (seen.indexOf(f[1]) < 0) seen.push(f[1]); });
      var txt = fs0[0][1] + (fs0[0][2] ? '*' : '') + (seen.length > 1 ? '…' : '');
      probe.textContent = txt;
      items.push({ v: v, w: w, p: p, mine: mine, txt: txt, len: probe.getComputedTextLength() || txt.length * fs * .6 });
    });
    // the box of a line of text, from its top to its bottom, and the distance from its top to the baseline
    probe.textContent = 'Àg'; var tb = probe.getBBox(), th = tb.height || fs * 1.2, top = tb.height ? -tb.y : fs * .9;
    box.remove();
    // the free places of each label against the map: the label on the sea (or on its own land, which costs more), the
    // line from the region, which costs little on its own land, more on the sea and most where it crosses another variety;
    // the cells of land under a label are counted from the summed-area tables of all the land and of its own land
    var mineT = MINE = MINE || new Int32Array((G.W + 1) * (G.H + 1)), on = new Uint8Array(shapes.length + 1);
    items.forEach(function (it) {
      var c = [], a, r;
      on.fill(0); Object.keys(it.mine).forEach(function (i) { on[+i + 1] = 1; });
      table(G.own, G.W, G.H, on, mineT);
      for (a = 0; a < 360; a += 15) for (r = 5; r <= 90; r += r < 20 ? 3 : 6) {
        var ca = Math.cos(a * Math.PI / 180), sa = Math.sin(a * Math.PI / 180), ex = it.p[0] + r * ca, ey = it.p[1] + r * sa;
        var x = ca > .35 ? ex + gap : ca < -.35 ? ex - gap - it.len : ex - it.len / 2;
        var y = sa > .35 ? ey + gap : sa < -.35 ? ey - gap - th : ey - th / 2;
        var R = [x - 1.2, y - .4, it.len + 2.4, th + .8];
        if (R[0] < PHONE[0] + 1 || R[1] < PHONE[1] + 1 || R[0] + R[2] > PHONE[0] + PHONE[2] - 1 || R[1] + R[3] > PHONE[1] + PHONE[3] - 1) continue;
        var cost = 4 * Math.abs(sa), ok = true, u, q, o, ci = [], cj = [];
        // the cells the label covers: the columns and rows met in steps of a cell from its corner
        for (u = R[0]; u <= R[0] + R[2]; u += 1 / RES) ci.push(Math.floor((u - PHONE[0]) * RES));
        for (q = R[1]; q <= R[1] + R[3]; q += 1 / RES) cj.push(Math.floor((q - PHONE[1]) * RES));
        var i0 = ci[0], i1 = ci[ci.length - 1], j0 = cj[0], j1 = cj[cj.length - 1];
        if (i1 - i0 === ci.length - 1 && j1 - j0 === cj.length - 1 && i0 >= 0 && j0 >= 0 && i1 < G.W && j1 < G.H) {
          var land = sum(G.land, G.W, i0, i1, j0, j1), own = sum(mineT, G.W, i0, i1, j0, j1);
          if (land !== own) continue;
          cost = add3(cost, own);
        } else {
          for (u = R[0]; u <= R[0] + R[2] && ok; u += 1 / RES) for (q = R[1]; q <= R[1] + R[3]; q += 1 / RES) {
            o = at(u, q);
            if (o === -1) continue;
            if (!it.mine[o]) { ok = false; break; }
            cost += 3;
          }
          if (!ok) continue;
        }
        for (u = 0; u <= r; u += .5) { o = at(it.p[0] + u * ca, it.p[1] + u * sa); cost += it.mine[o] ? .15 : o === -1 ? .5 : 2; }
        // the line ends at the letters, not at the empty top or bottom of the box of the text
        var ly = sa > .35 ? y + top - fs * .72 - .6 : sa < -.35 ? y + top + .6 : y + top - fs * .33;
        c.push({ R: R, L: [it.p[0], it.p[1], ex, ly], cost: cost, x: x, y: y + top });
      }
      it.c = c.sort(function (m, n) { return m.cost - n.cost; });
    });
    // the labels with the fewest places first, each in its cheapest place that clashes with no label put before;
    // then a label left out may take the place of another one that can move elsewhere
    var meet = function (A, B) { return A[0] < B[0] + B[2] && B[0] < A[0] + A[2] && A[1] < B[1] + B[3] && B[1] < A[1] + A[3]; };
    var cross = function (L, M) {
      var d = function (a, b, c) { return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); };
      var a = [L[0], L[1]], b = [L[2], L[3]], c = [M[0], M[1]], e = [M[2], M[3]];
      return d(a, b, c) * d(a, b, e) < 0 && d(c, e, a) * d(c, e, b) < 0;
    };
    var hits = function (L, R) {
      for (var t = 0; t <= 1; t += .04) { var x = L[0] + (L[2] - L[0]) * t, y = L[1] + (L[3] - L[1]) * t; if (x > R[0] && x < R[0] + R[2] && y > R[1] && y < R[1] + R[3]) return true; }
      return false;
    };
    var clash = function (m, n) { return meet(m.R, n.R) || hits(m.L, n.R) || hits(n.L, m.R) || cross(m.L, n.L); };
    var free = function (it, cand, skip) { return items.every(function (o) { return o === it || o === skip || !o.at || !clash(cand, o.at); }); };
    items.sort(function (m, n) { return m.c.length - n.c.length; }).forEach(function (it) {
      for (var i = 0; i < it.c.length; i++) if (free(it, it.c[i])) { it.at = it.c[i]; return; }
    });
    for (var round = 0, moved = true; moved && round < 3; round++) {
      moved = false;
      items.forEach(function (it) {
        if (it.at) return;
        it.c.some(function (cand) {
          var them = items.filter(function (o) { return o !== it && o.at && clash(cand, o.at); });
          if (them.length !== 1) return false;
          var o = them[0], old = o.at;
          o.at = null;
          var to = o.c.filter(function (oc) { return !clash(oc, cand) && free(o, oc, it); })[0];
          if (!to) { o.at = old; return false; }
          o.at = to; it.at = cand; moved = true;
          return true;
        });
      });
    }
    return { px: px, fs: fs, labs: items.filter(function (it) { return it.at; }).map(function (it) { return { v: it.v, w: it.w, txt: it.txt, x: it.at.x, y: it.at.y, L: it.at.L }; }) };
  }
  // a tap outside the map, or Escape, closes the tooltip; a tap inside it leaves it open, to select its words
  document.addEventListener('click', function (e) {
    var t = out && out.querySelector('.wmap .tip');
    if (t && !t.hidden && !e.target.closest('.wmap')) { t.hidden = true; unhide(out); }
  });
  // Escape from inside the tooltip gives the focus back to its region
  document.addEventListener('keydown', function (e) {
    var t = out && out.querySelector('.wmap .tip');
    if (e.key !== 'Escape' || !t || t.hidden) return;
    var back = t.contains(document.activeElement) && (t._reg || out.querySelector('.wmap .map [data-v="' + t.dataset.v + '"][tabindex]'));
    t.hidden = true; unhide(out);
    if (back) back.focus();
  });
  // a click on a variety of the map marks its row in the forms
  // the forms of a variety; for a region of the dialetti mediani (w), those of its place only, as the map paints them
  function here(fs, w) { return (fs || []).filter(function (f) { return !w || f[2] === w; }); }
  function mark(v, kb, w) {
    out.querySelectorAll('.sel').forEach(function (e) { e.classList.remove('sel'); });
    out.querySelectorAll('.map [data-v="' + v + '"], .forms tr[data-v="' + v + '"]').forEach(function (e) { e.classList.add('sel'); });
    out.querySelectorAll('.map .lab.on').forEach(function (e) { e.classList.remove('on'); });
    out.querySelectorAll('.map .lab[data-v="' + v + '"]').forEach(function (e) { e.classList.add('on'); });
    var fig = out.querySelector('.wmap'), tip = fig && fig.querySelector('.tip'), reg = fig && fig.querySelector('.map [data-v="' + v + '"]');
    if (w && fig) [].some.call(fig.querySelectorAll('.map [data-v="cit"]'), function (e) { var t = e.querySelector('title'); if (t && t.textContent === w) { reg = e; return true; } });
    if (!fig || !reg) return;
    if (window.liftRegion) window.liftRegion(reg);
    if (!tip) { tip = document.createElement('div'); tip.className = 'tip'; tip.setAttribute('role', 'group'); tip.setAttribute('tabindex', '-1'); fig.appendChild(tip); }
    tip.dataset.v = v; tip._reg = reg;
    var f = here(FORMS[v], w), name = (VAR[v] ? bi(esc(VAR[v][0]), esc(VAR[v][1])) : v) + (w ? ' (' + esc(place(w)) + ')' : '');
    tip.innerHTML = '<b>' + name + '</b> ' + (f.length ? f.map(function (x) { var p = play(v, x[0]); return p ? '<span class="nw"><i>' + esc(x[0]) + '</i>' + p + '</span>' : '<i>' + esc(x[0]) + '</i>'; }).join(' · ')
      : '<span class="no">' + bi('nessuna forma nelle fonti', 'no form in the sources') + '</span>');
    var a = fig.getBoundingClientRect(), r = reg.getBoundingClientRect();
    tip.style.left = '0px'; tip.style.top = '0px'; tip.hidden = false;
    var w = tip.offsetWidth, h = tip.offsetHeight, cx = r.left - a.left + r.width / 2, cy = r.top - a.top + r.height / 2;
    // above, below, right or left of the region, inside the figure, where it covers the fewest labels of
    // the map; the labels it still covers are hidden while it is open
    var labs = [].slice.call(fig.querySelectorAll('.map .lab, .map .plab')).filter(function (g) { return getComputedStyle(g).display !== 'none'; })
      .map(function (g) { var b = (g.querySelector('text') || g).getBoundingClientRect(); return [g, b.left - a.left, b.top - a.top, b.width, b.height]; });
    var H = fig.querySelector('svg').getBoundingClientRect().height;
    var clamp = function (x, y) { return [Math.max(0, Math.min(a.width - w, x)), Math.max(0, Math.min(H - h, y))]; };
    var under = function (p) { return labs.filter(function (l) { return l[1] < p[0] + w && p[0] < l[1] + l[3] && l[2] < p[1] + h && p[1] < l[2] + l[4]; }); };
    var cands = [clamp(cx - w / 2, r.top - a.top - h - 6), clamp(cx - w / 2, r.bottom - a.top + 6),
                 clamp(r.right - a.left + 6, cy - h / 2), clamp(r.left - a.left - w - 6, cy - h / 2)];
    var best = cands.map(function (p, i) { return [under(p).length + i * .01, p]; }).sort(function (m, n) { return m[0] - n[0]; })[0][1];
    tip.style.left = best[0] + 'px'; tip.style.top = best[1] + 'px';
    unhide(fig); under(best).forEach(function (l) { l[0].classList.add('under'); });
    // opened from the keyboard, the focus goes into it, on its first recording when it has one
    tip.setAttribute('aria-label', VAR[v] ? VAR[v][en() ? 1 : 0] : v);
    if (kb) (tip.querySelector('.play') || tip).focus({ preventScroll: true });
  }
  function unhide(fig) { fig.querySelectorAll('.under').forEach(function (g) { g.classList.remove('under'); }); }

  function show(slug) {
    slug = String(slug || '').toLowerCase().trim();
    var me = ++asked;
    return Promise.all([META, shard(slug)]).then(function (r) {
      if (me !== asked) return;
      var m = r[0], d = r[1];
      VAR = m.var; CIT = m.cit; SRC = m.src; MAIL = m.mail; WHERE = m.where || {}; SPK = m.spk || [];
      shown = slug;
      last = d[slug] ? [slug, d[slug]] : null;
      if (d[slug]) draw(slug, d[slug]);
      else {
        drawn = null;
        out.innerHTML = '<h3 class="wt">' + biT('Parola non trovata', 'Word not found') + '</h3><p>' +
          biT('Non è fra le parole della sezione: cercala qui sopra o sceglila dall’elenco qui sotto.', 'It is not among the words of the section: search it above or pick it from the list below.') +
          ' <a href="mailto:' + MAIL + '?subject=' + encodeURIComponent('Come si dice ' + slug) + '">' + biT('Conosci la parola? Scrivici.', 'Do you know the word? Write to us.') + '</a></p>';
      }
      return d[slug] ? d[slug][0] || slug : false;   // the Italian word, for the search bar
    }, function () {
      if (me !== asked) return;
      shown = null; last = null; drawn = null;
      out.innerHTML = '<h3 class="wt">' + biT('Sei offline', 'You are offline') + '</h3><p>' +
        biT('Questa parola non è ancora salvata sul dispositivo: si salva quando la si apre in linea.', 'This word is not saved on this device yet: it is saved when it is opened online.') + '</p>';
      return null;
    });
  }

  // all the words, letter by letter, and the dictionaries they come from
  var abc = document.getElementById('wabc'), list = document.getElementById('wlist'), srcs = document.getElementById('wsrcs');
  META.then(function (m) {
    var n = m.count, f = function (x) { return window.num(x); }, k = m.hand.length;
    document.getElementById('wcount').innerHTML = bi('Oltre alle ' + k + ' parole scelte, scritte a mano con l’etimologia di ogni famiglia, ci sono ' + f(n[2]) +
      ' parole italiane con forme in almeno 2 varietà, ' + f(n[5]) + ' in almeno 5 e ' + f(n[10]) + ' in almeno 10 (in grassetto nelle liste); per queste le forme sono raggruppate per somiglianza della grafia, senza etimologia, e le parole che compaiono in una sola varietà si trovano solo con la ricerca.',
      'Besides the ' + k + ' featured words, written by hand with the etymology of each family, there are ' + f(n[2]) + ' Italian words with forms in at least 2 varieties, ' +
      f(n[5]) + ' in at least 5 and ' + f(n[10]) + ' in at least 10 (in bold in the lists); for these the forms are grouped by likeness of spelling, with no etymology, and the words found in a single variety are reached only through the search.');
    VAR_ = m.var;
    // the page of a variety shows the words of its variety first
    var c = window.PRESET && window.PRESET.split('_')[0];
    if (c && m.var[c]) VF = c;
    chip(); letters();
  });
  // a letter shows its words of at least 5 varieties, or all of them; when they are many, they are split by
  // their first two letters (ca, ce, ci, ...), one group at a time
  var filt = document.getElementById('wfilt'), abc2 = document.getElementById('wabc2'), back = document.getElementById('wback');
  var MIN = 5, MANY = 150, words = null, pre = null, LIST = {};
  // the lists may show the words of one variety only (VF): v/<code>.json gives their places in the lists by initial
  var wonly = document.getElementById('wonly'), VF = null, VIDX = {};
  // a list that is not there is none; one that cannot be fetched (offline) is null, and asked again next time
  function json(u, none) { return fetch(B + u).then(function (r) { return r.ok ? r.json() : none; }).catch(function () { return null; }); }
  function vidx(c) { return VIDX[c] || (VIDX[c] = json('v/' + c + '.json', {}).then(function (x) { if (!x) delete VIDX[c]; return x || {}; })); }
  // the words of letter l; null offline when the list is not saved on the device
  function wordsOf(l) {
    var c = VF;
    return Promise.all([LIST[l] = LIST[l] || json('abc/' + l + '.json', []), c ? vidx(c) : null]).then(function (r) {
      if (!r[0]) { delete LIST[l]; return null; }
      return c ? (r[1][l] || []).map(function (i) { return r[0][i]; }).filter(Boolean) : r[0];
    });
  }
  // the initials of the lists, only those of the variety chosen
  function initials() {
    var c = VF;
    return META.then(function (m) { return c ? vidx(c).then(function (ix) { return m.letters.filter(function (l) { return ix[l]; }); }) : m.letters; });
  }
  // the letters, only those of the variety chosen; the one pressed stays pressed when it is still there
  function letters() {
    var on = abc.querySelector('[aria-pressed="true"]'), l0 = on && on.textContent;
    return initials().then(function (ls) {
      abc.innerHTML = ls.map(function (l) { return '<button type="button" aria-pressed="' + (l === l0) + '">' + l + '</button>'; }).join('');
      return ls;
    });
  }
  function pick(l) {
    var b = [].filter.call(abc.querySelectorAll('button'), function (x) { return x.textContent === l; })[0], c = VF;
    press(abc, b || null); pre = null;
    if (!b) { words = null; words2(); return Promise.resolve(); }
    return wordsOf(l).then(function (ws) {
      if (!b.isConnected || b.getAttribute('aria-pressed') !== 'true' || c !== VF) return;
      words = ws; words2();
      if (!ws) list.innerHTML = '<span class="off">' + biT('Sei offline: le parole di questa lettera non sono ancora salvate sul dispositivo.', 'You are offline: the words of this letter are not saved on this device yet.') + '</span>';
    });
  }
  function chip() {
    if (!wonly) return;
    wonly.hidden = !VF;
    if (!VF) { wonly.innerHTML = ''; return; }
    var n = VAR_ && VAR_[VF] ? VAR_[VF][en() ? 1 : 0] : VF, t = en() ? 'only ' + n : 'solo ' + n;
    wonly.innerHTML = '<button type="button" aria-label="' + esc(t + (en() ? ': show every variety' : ': mostra tutte le varietà')) + '">' + esc(t) + ' <span aria-hidden="true">✕</span></button>';
  }
  // the words of variety c (null: of all), at the first letter when open
  function only(c, open) {
    return META.then(function (m) {
      VAR_ = m.var; VF = c && m.var[c] ? c : null;
      chip();
      return letters();
    }).then(function (ls) {
      var on = abc.querySelector('[aria-pressed="true"]');
      return pick(on ? on.textContent : open ? ls[0] : null);
    }).then(function () { return SVG; });
  }
  var VAR_ = null;
  if (wonly) wonly.addEventListener('click', function (e) {
    if (!e.target.closest('button')) return;
    if (/^#wv=/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);
    only(null).then(function () { var b = abc.querySelector('button'); if (b) b.focus({ preventScroll: true }); });
  });
  function bare(t) { return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, ''); }
  function press(box, b) { box.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); }
  function words2() {
    if (!words) { abc2.innerHTML = ''; list.innerHTML = ''; back.hidden = true; return; }
    var ws = words.filter(function (w) { return w[2] >= MIN; }), groups = {}, keys = [];
    if (ws.length > MANY) ws.forEach(function (w) { var k = bare(w[0]).slice(0, 2) || w[0].charAt(0); if (!groups[k]) { groups[k] = []; keys.push(k); } groups[k].push(w); });
    if (keys.length > 1) {
      if (keys.indexOf(pre) < 0) pre = keys[0];
      abc2.innerHTML = keys.map(function (k) { return '<button type="button" aria-pressed="' + (k === pre) + '">' + esc(k) + '</button>'; }).join('');
      ws = groups[pre];
    } else { abc2.innerHTML = ''; pre = null; }
    list.innerHTML = ws.map(function (w) { return '<a href="#w=' + w[1] + '"' + (w[2] >= 10 ? ' class="many"' : '') + '>' + esc(w[0]) + '</a>'; }).join(' ');
    back.hidden = ws.length < 40;
  }
  if (abc) abc.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    pick(b.getAttribute('aria-pressed') === 'true' ? null : b.textContent);
  });
  if (filt) filt.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    press(filt, b); MIN = +b.dataset.min; words2();
  });
  if (abc2) abc2.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    pre = b.textContent; words2();
  });
  if (back) back.addEventListener('click', function () {
    var b = abc.querySelector('[aria-pressed="true"]') || abc.querySelector('button');
    if (b) b.focus({ preventScroll: true });   // first, so that the letters of the search, hidden with the focus, do not move the target
    (filt || abc).scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  });
  if (srcs) srcs.addEventListener('toggle', function () {
    if (!srcs.open || srcs.dataset.done) return;
    srcs.dataset.done = 1;
    META.then(function (m) {
      srcs.querySelector('ol').innerHTML = m.src.map(function (s) {
        var t = bi(esc(s[1]), esc(s[2])), l = s[4] ? ' (' + bi(esc(s[4]), esc(s[5])) + ')' : '';
        return '<li>' + (s[3] ? '<a href="' + esc(s[3]) + '">' + t + '</a>' : t) + l + '</li>';
      }).join('');
    });
  });
  // the titles of the sources and the label of the map are written in the language of the page: drawn again when it changes
  new MutationObserver(function () { if (last && shown === last[0]) draw(last[0], last[1]); chip(); }).observe(root, { attributes: true, attributeFilter: ['data-base'] });
  // the word on screen as plain text: the Italian word, then the forms of each variety that has them
  function text(en) {
    if (!now) return '';
    var t = now[0] + (now[4] && now[4].en ? ' (' + now[4].en + ')' : '') + '\n';
    Object.keys(VAR).forEach(function (c) {
      var f = now[3][c]; if (!f || !f.length) return;
      t += VAR[c][en ? 1 : 0] + ': ' + f.map(function (x) { return x[0] + (x[2] ? ' (' + x[2] + ')' : ''); }).join(', ') + '\n';
    });
    return t + location.origin + location.pathname + '#w=' + encodeURIComponent(shown) + '\n';
  }
  function fix(en) {
    if (!now) return '';
    return 'mailto:' + MAIL + '?subject=' + encodeURIComponent((en ? 'How to say it: ' : 'Come si dice: ') + now[0]) + '&body=' +
      encodeURIComponent(en ? 'Variety:\nWrong form:\nRight form:\nSource, if there is one:\n' : 'Varietà:\nForma sbagliata:\nForma giusta:\nFonte, se c’è:\n');
  }
  // the lists, for the word before and after: the initials and the words of each, of the variety chosen when there is one
  window.CSD = { lazy: true, show: show, text: text, fix: fix, only: only, n: function () { return now ? now[1] : 0; }, letters: initials, words: wordsOf };
})();

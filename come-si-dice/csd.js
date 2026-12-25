/* How to say it: draws a word of come-si-dice/d/ in the section #words of the home page, which loads
   this file only when the section is near (or a link asks for a word). The data are written by
   scripts/words.py; the language and the theme are those of the home page. */
(function () {
  var B = 'come-si-dice/', root = document.documentElement, out = document.getElementById('wout');
  var META = fetch(B + 'meta.json').then(function (r) { return r.json(); });
  var SVG = fetch(B + 'map.svg').then(function (r) { return r.text(); });
  var cache = {}, VAR, CIT, SRC, MAIL, WHERE = {}, shown = null, last = null, asked = 0;
  var NS = 'http://www.w3.org/2000/svg', COLOURS = 7;

  function esc(x) { return String(x == null ? '' : x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function bi(it, en) { return '<span data-l="en">' + en + '</span><span data-l="it" lang="it">' + it + '</span>'; }
  function en() { return root.getAttribute('data-base') === 'en'; }
  // the place of a form, in English when the data give it (Tuscany for Toscana)
  function place(p) { return en() && WHERE[p] || p; }
  function fc(i) { return i >= 0 && i < COLOURS ? String(i + 1) : 'q'; }
  function src(r, x) { return typeof r === 'number' ? SRC[r] : x.src[r]; }
  function star(refs, x) { return refs.every(function (r) { var s = src(r, x); return s && s[6]; }); }
  function shard(slug) {
    var p = slug.slice(0, 2);
    if (!cache[p]) cache[p] = fetch(B + 'd/' + p + '.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; });
    return cache[p];
  }
  function vlink(c) { return '<a href="' + VAR[c][3] + '">' + bi(esc(VAR[c][0]), esc(VAR[c][1])) + '</a>'; }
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

  var now = null;   // the word on screen, for the buttons copy and correct of the section
  function draw(slug, w) {
    now = w;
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
        rows += '<tr class="gap" data-v="' + c + '"><td class="v">' + vlink(c) + '</td><td>— <span class="src">' + (g ? bi(g.it, g.en) + ' ' : '') + mail(it, c) + '</span></td></tr>';
        return;
      }
      rows += '<tr data-v="' + c + '"><td class="v">' + vlink(c) + '</td><td>' + fs.map(function (f) {
        var k = fc(f[3]), s = star(f[1], x), note = f[5];
        return '<div><i class="sw f' + k + '"></i><i class="f">' + esc(f[0]) + (s ? '*' : '') + '</i>' +
          (f[2] ? ' <span class="small">(' + esc(place(f[2])) + ')</span>' : '') + ' <span class="src">' + srcLinks(f[1], x, f[4]) + '</span>' +
          (note ? ' <span class="small">' + bi(note.it, note.en) + '</span>' : '') + '</div>';
      }).join('') + '</td></tr>';
    });
    h += '<h4>' + bi('Forme', 'Forms') + '</h4><table class="forms"><tr><th>' + bi('varietà', 'variety') + '</th><th>' + bi('forme e fonti', 'forms and sources') + '</th></tr>' + rows + '</table>';
    if (gaps.length) h += '<p class="gaps">' + bi('Nessuna forma nei dizionari che abbiamo per', 'No form in the dictionaries we have for') + ' ' +
      gaps.map(function (c) {
        return '<a class="pr" href="mailto:' + MAIL + '?subject=' + encodeURIComponent('Come si dice ' + it + ' in ' + VAR[c][0]) + '">' + bi(esc(VAR[c][0]), esc(VAR[c][1])) + '</a>';
      }).join(', ') + ' ' + bi('(conosci la forma? scrivici)', '(do you know the form? write to us)') + '.</p>';
    h += '<p class="small">' + bi('Le forme vengono dai dizionari del sito e dai vocabolari citati accanto, nella grafia della loro fonte; un asterisco segna le fonti che possiamo citare solo per la ricerca, e ogni forma va ancora controllata da chi parla la varietà.',
      'The forms come from the dictionaries of the site and from the vocabularies cited next to them, in the spelling of their source; an asterisk marks the sources we may cite for research only, and every form is still to be checked by a speaker of the variety.') + '</p>';
    out.innerHTML = h;
    SVG.then(function (svg) { if (shown === slug) paint(out.querySelector('.wmap'), svg, forms, x, it); });
  }

  // the map: every shape takes the colour of the family of its first form, striped when it has two
  var FORMS = {};
  function paint(fig, svg, forms, x, it) {
    FORMS = forms;
    fig.innerHTML = svg + '<p class="hint">' + bi('tocca una regione per vederne le forme', 'tap a region to see its forms') + '</p>';
    var s = fig.querySelector('svg'), defs = s.querySelector('defs'), places = {};
    s.setAttribute('aria-label', (en() ? 'Map: ' : 'Carta: ') + it);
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
      g.setAttribute('class', 'lab'); g.dataset.v = v;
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
    s.querySelectorAll('[data-v]').forEach(function (e) { e.addEventListener('click', function () { mark(e.dataset.v); }); });
    // on a phone the labels are hidden and the map is cut to Italy, so that it is not drawn small: a tap on a region
    // shows its forms above it
    var narrow = matchMedia('(max-width: 40rem)');
    var fit = function () { s.setAttribute('viewBox', narrow.matches ? '-3 -3 306 360' : s.dataset.view); };
    s.dataset.view = s.getAttribute('viewBox'); fit();
    if (narrow.addEventListener) narrow.addEventListener('change', fit);
  }
  // a click on a variety of the map marks its row in the forms
  function mark(v) {
    out.querySelectorAll('.sel').forEach(function (e) { e.classList.remove('sel'); });
    out.querySelectorAll('.map [data-v="' + v + '"], .forms tr[data-v="' + v + '"]').forEach(function (e) { e.classList.add('sel'); });
    if (window.liftRegion) window.liftRegion(out.querySelector('.map path[data-v="' + v + '"]'));
    out.querySelectorAll('.map .lab.on').forEach(function (e) { e.classList.remove('on'); });
    out.querySelectorAll('.map .lab[data-v="' + v + '"]').forEach(function (e) { e.classList.add('on'); });
    var fig = out.querySelector('.wmap'), tip = fig && fig.querySelector('.tip'), reg = fig && fig.querySelector('.map [data-v="' + v + '"]');
    if (!fig || !reg || !matchMedia('(max-width: 40rem)').matches) return;
    if (!tip) { tip = document.createElement('div'); tip.className = 'tip'; fig.appendChild(tip); }
    var f = FORMS[v] || [], name = VAR[v] ? bi(esc(VAR[v][0]), esc(VAR[v][1])) : v;
    tip.innerHTML = '<b>' + name + '</b> ' + (f.length ? f.map(function (x) { return '<i>' + esc(x[0]) + '</i>'; }).join(' · ')
      : '<span class="no">' + bi('nessuna forma nelle fonti', 'no form in the sources') + '</span>');
    var a = fig.getBoundingClientRect(), r = reg.getBoundingClientRect();
    tip.style.left = '0px'; tip.style.top = '0px'; tip.hidden = false;
    var w = tip.offsetWidth, h = tip.offsetHeight, cx = r.left - a.left + r.width / 2;
    tip.style.left = Math.max(0, Math.min(a.width - w, cx - w / 2)) + 'px';
    tip.style.top = Math.max(0, r.top - a.top - h - 6) + 'px';
  }

  function show(slug) {
    slug = String(slug || '').toLowerCase().trim();
    var me = ++asked;
    return Promise.all([META, shard(slug)]).then(function (r) {
      if (me !== asked) return;
      var m = r[0], d = r[1];
      VAR = m.var; CIT = m.cit; SRC = m.src; MAIL = m.mail; WHERE = m.where || {};
      shown = slug;
      last = d[slug] ? [slug, d[slug]] : null;
      if (d[slug]) draw(slug, d[slug]);
      else out.innerHTML = '<h3 class="wt">' + bi('Parola non trovata', 'Word not found') + '</h3><p>' +
        bi('Non è fra le parole della sezione: cercala qui sopra o sceglila dall’elenco qui sotto.', 'It is not among the words of the section: search it above or pick it from the list below.') + '</p>';
      return d[slug] ? d[slug][0] || slug : false;   // the Italian word, for the search bar
    });
  }

  // all the words, letter by letter, and the dictionaries they come from
  var abc = document.getElementById('wabc'), list = document.getElementById('wlist'), srcs = document.getElementById('wsrcs');
  META.then(function (m) {
    var n = m.count, f = function (x, l) { return x.toLocaleString(l).replace(/[.,]/g, '\u202f'); }, k = m.hand.length;
    document.getElementById('wcount').innerHTML = bi('Oltre alle ' + k + ' parole scelte, scritte a mano con l’etimologia di ogni famiglia, ci sono ' + f(n[2], 'it') +
      ' parole italiane con forme in almeno 2 varietà, ' + f(n[5], 'it') + ' in almeno 5 e ' + f(n[10], 'it') + ' in almeno 10 (in grassetto nelle liste); per queste le forme sono raggruppate per somiglianza della grafia, senza etimologia, e le parole che compaiono in una sola varietà si trovano solo con la ricerca.',
      'Besides the ' + k + ' featured words, written by hand with the etymology of each family, there are ' + f(n[2], 'en') + ' Italian words with forms in at least 2 varieties, ' +
      f(n[5], 'en') + ' in at least 5 and ' + f(n[10], 'en') + ' in at least 10 (in bold in the lists); for these the forms are grouped by likeness of spelling, with no etymology, and the words found in a single variety are reached only through the search.');
    abc.innerHTML = m.letters.map(function (l) { return '<button type="button" aria-pressed="false">' + l + '</button>'; }).join('');
  });
  if (abc) abc.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var on = b.getAttribute('aria-pressed') === 'true';
    abc.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
    if (on) { list.innerHTML = ''; return; }
    b.setAttribute('aria-pressed', 'true');
    fetch(B + 'abc/' + b.textContent + '.json').then(function (r) { return r.ok ? r.json() : []; }).then(function (ws) {
      list.innerHTML = ws.map(function (w) { return '<a href="#w=' + w[1] + '"' + (w[2] >= 10 ? ' class="many"' : '') + '>' + esc(w[0]) + '</a>'; }).join(' ');
    });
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
  new MutationObserver(function () { if (last && shown === last[0]) draw(last[0], last[1]); }).observe(root, { attributes: true, attributeFilter: ['data-base'] });
  // the word on screen as plain text: the Italian word, then the forms of each variety that has them
  function text(en) {
    if (!now) return '';
    var t = now[0] + (now[4] && now[4].en ? ' (' + now[4].en + ')' : '') + '\n';
    Object.keys(VAR).forEach(function (c) {
      var f = now[3][c]; if (!f || !f.length) return;
      t += VAR[c][en ? 1 : 0] + ': ' + f.map(function (x) { return x[0] + (x[2] ? ' (' + x[2] + ')' : ''); }).join(', ') + '\n';
    });
    return t;
  }
  function fix(en) {
    if (!now) return '';
    return 'mailto:' + MAIL + '?subject=' + encodeURIComponent((en ? 'How to say it: ' : 'Come si dice: ') + now[0]) + '&body=' +
      encodeURIComponent(en ? 'Variety:\nWrong form:\nRight form:\nSource, if there is one:\n' : 'Varietà:\nForma sbagliata:\nForma giusta:\nFonte, se c’è:\n');
  }
  window.CSD = { show: show, text: text, fix: fix };
})();

// Fills in the parts of the site that depend on today's date or on the course
// data in course.js: This week, the tutorial and reading sidebars, and quizzes.
(function () {
  var C = window.COURSE;
  if (!C) return;

  function el(tag, attrs, html) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (html != null) e.innerHTML = html;
    return e;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function iso(d) {
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function parse(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function addDays(d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function label(d) { return DAY[d.getDay()] + ' ' + MON[d.getMonth()] + ' ' + d.getDate(); }

  // Today in Chapel Hill, so the week flips at the same moment for everyone.
  var today = (function () {
    var q = new URLSearchParams(location.search).get('today');
    if (q) return parse(q);
    try {
      return parse(new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()));
    } catch (e) { var n = new Date(); return new Date(n.getFullYear(), n.getMonth(), n.getDate()); }
  })();
  var todayIso = iso(today);

  var rows = C.rows;
  function rowFor(dIso) {
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      if (r.date === dIso) return r;
      if (r.end && r.date <= dIso && dIso <= r.end) return r;
    }
    return null;
  }
  var caseNo = {};
  C.cases.forEach(function (c) { caseNo[c.date] = c.n; });

  // Slides are linked once their class day has arrived.
  document.querySelectorAll('a.slides-link[data-date]').forEach(function (a) {
    if (a.getAttribute('data-date') > todayIso) {
      var box = a.parentNode;
      a.remove();
      if (box && box.classList.contains('row-links') && !box.children.length) box.remove();
    }
  });
  document.querySelectorAll('table.schedule tr[data-date="' + todayIso + '"]').forEach(function (tr) { tr.classList.add('today'); });


  // Everything a student needs for the week, grouped: readings and quizzes,
  // tutorials, homework, tests and slides. Links only.
  function hwLink(h) {
    var t = 'Homework ' + h.n + ': ' + esc(h.title);
    return '<a href="' + esc(h.href || 'homework.html') + '">' + t + '</a>';
  }
  function weekList(wrows, monIso, friIso) {
    var groups = [];
    function item(when, body) { return '<li><span class="wl-when">' + esc(when) + '</span><span class="wl-what">' + body + '</span></li>'; }

    // Readings box is always shown. With no reading this week, it names the next one.
    var read = [];
    function readingItems(r, when) {
      (r.readings || []).forEach(function (it) {
        var t = esc(it.title) + (it.section ? ', ' + esc(it.section) : '');
        var body = it.href ? '<a href="' + esc(it.href) + '">' + t + '</a>'
          : !it.slug ? t : '<a href="readings.html">' + t + '</a>' + (it.soon ? ' <span class="muted">(coming soon)</span>' : '');
        read.push(item(when, body));
      });
    }
    wrows.forEach(function (r) { readingItems(r, 'Before ' + r.label); });
    if (!read.length) {
      read.push('<li><span class="wl-when"></span><span class="wl-what">No reading this week.</span></li>');
      var nextRead = rows.filter(function (r) { return r.date > friIso && (r.readings || []).length; })[0];
      if (nextRead) readingItems(nextRead, 'Before ' + nextRead.label);
    }
    groups.push(['Readings', read]);

    var tut = [];
    wrows.forEach(function (r) {
      if (r.tutorial) tut.push(item(r.label, r.tutorial.href ? '<a href="' + r.tutorial.href + '">' + esc(r.tutorial.title) + '</a>'
        : '<a href="tutorials.html">' + esc(r.tutorial.title) + '</a> <span class="muted">(coming soon)</span>'));
    });
    if (tut.length) groups.push(['Tutorials', tut]);

    var act = [];
    wrows.forEach(function (r) {
      if (r.activity) act.push(item(r.label, '<a href="' + r.activity.href + '">' + esc(r.activity.title) + '</a>'));
    });
    if (act.length) groups.push(['In-Class Activities', act]);

    var hw = [], seen = {};
    rows.forEach(function (r) {
      var m = /^HW (\d+)/.exec(r.due || '');
      if (!m || !r.date || r.date < monIso || r.date > friIso) return;
      var h = (C.homeworks || []).filter(function (x) { return x.n === m[1]; })[0];
      if (h && !seen[h.n]) { seen[h.n] = 1; hw.push(item('Due ' + r.label, hwLink(h))); }
    });
    if (!hw.length) {
      var nxt = rows.filter(function (r) { return /^HW \d+/.test(r.due || '') && r.date > friIso; })[0];
      if (nxt) {
        var h2 = (C.homeworks || []).filter(function (x) { return x.n === /^HW (\d+)/.exec(nxt.due)[1]; })[0];
        if (h2) hw.push(item('Due ' + nxt.label, hwLink(h2)));
      }
    }
    if (hw.length) groups.push(['Homework', hw]);

    var cs = [];
    wrows.forEach(function (r) {
      if (r.kind === 'prep' || r.kind === 'case') {
        var n = r.kind === 'case' ? caseNo[r.date] : (C.cases.filter(function (c) { return c.date > r.date; })[0] || {}).n;
        if (n) cs.push(item(r.label, '<a href="tests.html#test-' + n + '">Test ' + n + (r.kind === 'prep' ? ' prep' : '') + ', study guide</a>'));
      }
    });
    if (cs.length) groups.push(['Tests', cs]);

    var sl = [];
    wrows.forEach(function (r) { if (r.slides && r.date <= todayIso) sl.push(item(r.label, '<a href="' + esc(r.slides) + '">' + esc(r.topic) + '</a>')); });
    if (sl.length) groups.push(['Slides', sl]);

    var box = el('div', { 'class': 'week-list' });
    groups.forEach(function (g) {
      box.appendChild(el('section', { 'class': 'wl-group' }, '<h2>' + g[0] + '</h2><ul>' + g[1].join('') + '</ul>'));
    });
    return box;
  }

  // ---- This week ---------------------------------------------------------
  var wk = document.getElementById('this-week');
  if (wk) {
    var dated = rows.filter(function (r) { return r.date; });
    var first = parse(dated[0].date), last = parse(dated[dated.length - 1].date);
    var d = today;
    if (d.getDay() === 6) d = addDays(d, 2);
    if (d.getDay() === 0) d = addDays(d, 1);
    if (d < first) d = first;
    var monday = addDays(d, 1 - d.getDay());
    var days = wk.querySelector('.week-days');
    var head = wk.querySelector('.week-label');
    if (d > last) {
      var fin = rows.filter(function (r) { return r.kind === 'final'; })[0];
      head.textContent = 'After the last class';
      days.style.gridTemplateColumns = '1fr';
      days.appendChild(el('div', { 'class': 'day' },
        '<span class="day-date">Exam period</span><span class="day-topic">' + esc(fin ? fin.topic : 'Final project') + '</span>' +
        (fin && fin.in_class ? '<span class="day-sub">' + esc(fin.in_class) + '</span>' : '')));
    } else {
      var fri = addDays(monday, 4);
      var anyRow = null, weekRows = [];
      [0, 2, 4].forEach(function (off) {
        var day = addDays(monday, off);
        var r = rowFor(iso(day));
        if (r && r.kind !== 'off') anyRow = anyRow || r;
        var cls = 'day', html = '';
        var dateTxt = label(day);
        if (!r) {
          cls += ' off';
          html = '<span class="day-date">' + dateTxt + '</span><span class="day-topic">No class</span>';
        } else if (r.kind === 'off') {
          cls += ' off';
          var why = r.topic.replace(/^No class:?\s*/, '');
          html = '<span class="day-date">' + dateTxt + '</span><span class="day-topic">No class</span>' +
            (why ? '<span class="day-sub">' + esc(why) + '</span>' : '');
        } else {
          if (r.kind === 'case') { cls += ' case';  }
          if (r.unit) cls += ' u' + r.unit;
          html = '<span class="day-date">' + dateTxt + '</span><span class="day-topic">' + esc(r.topic) + '</span>';
          if (r.in_class) html += '<span class="day-sub">' + esc(r.in_class) + '</span>';
          weekRows.push(r);
        }
        if (r && r.due) {
          var m = /^HW (\d+)/.exec(r.due), hw = m && (C.homeworks || []).filter(function (h) { return h.n === m[1]; })[0];
          html += '<span class="day-due">Due: ' + (hw && hw.href ? '<a href="' + hw.href + '">' + esc(r.due) + '</a>' : esc(r.due)) + '</span>';
        }
        var stop = cls.indexOf('case') >= 0 ? '' : DAY[day.getDay()].charAt(0);
        days.appendChild(el('div', { 'class': cls }, '<span class="stop" aria-hidden="true">' + stop + '</span>' + html));
      });
      var wkNo = anyRow ? anyRow.week : (rowFor(iso(monday)) || {}).week;
      var range = MON[monday.getMonth()] + ' ' + monday.getDate() + '–' +
        (fri.getMonth() !== monday.getMonth() ? MON[fri.getMonth()] + ' ' : '') + fri.getDate();
      head.textContent = range;
      if (anyRow && anyRow.unit) days.classList.add('u' + anyRow.unit);
      wk.appendChild(weekList(weekRows, iso(monday), iso(fri)));
    }
  }

  var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- Semester trail on the Schedule page ---------------------------------
  // The semester as a winding trail: one colored stretch per unit, a summit for
  // each test and the final, and a marker that walks from the trailhead to today.
  var trailBox = document.getElementById('semester-trail');
  if (trailBox) {
    var tdated = rows.filter(function (r) { return r.date && r.kind !== 'off'; });
    var tStart = parse(tdated[0].date), tEnd = parse(tdated[tdated.length - 1].date);
    var tOf = function (dIso) { return Math.min(1, Math.max(0, (parse(dIso) - tStart) / (tEnd - tStart))); };
    var nextRow = tdated.filter(function (r) { return r.date >= todayIso; })[0];
    var hereT = tOf(todayIso);
    var hereText = todayIso < tdated[0].date ? 'You are here: class starts ' + tdated[0].label
      : nextRow ? 'You are here: week ' + nextRow.week : 'You are here: the end of the trail';
    var drawTrail = function () {
      var W = trailBox.clientWidth || 900, H = 150, N = 240, pts = [], narrow = W < 640;
      for (var i = 0; i <= N; i++) {
        var t = i / N;
        pts.push([24 + t * (W - 60), 84 + 34 * Math.sin(t * Math.PI * (narrow ? 2.2 : 4.6) + 0.6) + (narrow ? 4 : 9) * Math.sin(t * Math.PI * (narrow ? 7 : 15))]);
      }
      var at = function (t) {
        var f = t * N, k = Math.min(N - 1, Math.floor(f)), u = f - k;
        return [pts[k][0] + (pts[k + 1][0] - pts[k][0]) * u, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * u];
      };
      var path = function (a, b) {
        var d = '', p = at(a);
        d = 'M' + p[0].toFixed(1) + ' ' + p[1].toFixed(1);
        for (var j = Math.ceil(a * N); j <= Math.floor(b * N); j++) d += ' L' + pts[j][0].toFixed(1) + ' ' + pts[j][1].toFixed(1);
        p = at(b);
        return d + ' L' + p[0].toFixed(1) + ' ' + p[1].toFixed(1);
      };
      var firstOf = {}, us = [];
      tdated.forEach(function (r) { if (r.unit && r.kind !== 'final' && !firstOf[r.unit]) { firstOf[r.unit] = r.date; us.push(r.unit); } });
      var svg = '';
      us.forEach(function (u, i) {
        var a = i ? tOf(firstOf[u]) : 0, b = i + 1 < us.length ? tOf(firstOf[us[i + 1]]) : 1;
        svg += '<path class="seg u' + esc(u) + '" d="' + path(a, b) + '"/>';
        var lp = at((a + b) / 2);
        if (!narrow) svg += '<text class="ulabel u' + esc(u) + '" text-anchor="middle" x="' + lp[0] + '" y="' + (lp[1] + 30) + '">Unit ' + esc(u) + '</text>';
      });
      var summits = C.cases.map(function (c) { return [c.date, 'Test ' + c.n]; });
      rows.forEach(function (r) { if (r.kind === 'final') summits.push([r.date, 'Final']); });
      summits.forEach(function (sm) {
        var p = at(tOf(sm[0]));
        svg += '<path d="M' + p[0] + ' ' + (p[1] - 11) + ' l9 16 h-18 z" fill="#1A1A1A" stroke="#FFFFFF" stroke-width="2"/>' +
          '<text class="lbl" text-anchor="middle" x="' + p[0] + '" y="' + (p[1] - 16) + '">' + esc(narrow ? sm[1].replace('Test ', 'T') : sm[1]) + '</text>';
      });
      var brk = rows.filter(function (r) { return r.kind === 'off' && r.end; })[0];
      if (brk && !narrow) {
        var bp = at(tOf(brk.date));
        svg += '<text class="small" text-anchor="middle" x="' + bp[0] + '" y="' + (bp[1] + 26) + '">' + esc(brk.topic) + '</text>';
      }
      var p0 = at(0), p1 = at(1);
      if (!narrow) svg += '<text class="small" x="' + p0[0] + '" y="' + (p0[1] + 26) + '">' + esc(tdated[0].label) + '</text>';
      if (!narrow) svg += '<text class="small" text-anchor="end" x="' + p1[0] + '" y="' + (p1[1] + 30) + '">' + esc(tdated[tdated.length - 1].label) + '</text>';
      svg += '<g class="walker"><circle r="11" fill="#C8352B" stroke="#FFFFFF" stroke-width="3"/>' +
        '<circle r="12.5" fill="none" stroke="#1A1A1A" stroke-width="1"/><text class="here-label" y="-20"></text></g>';
      trailBox.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Semester trail from ' + esc(tdated[0].label) +
        ' to ' + esc(tdated[tdated.length - 1].label) + ', one stretch per unit, with a summit for each test and the final. ' + esc(hereText) + '.">' + svg + '</svg>';
      var g = trailBox.querySelector('.walker'), lab = g.querySelector('text');
      lab.textContent = narrow ? 'You are here' : hereText;
      var place = function (t) {
        var p = at(t);
        g.setAttribute('transform', 'translate(' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ')');
        var right = p[0] > W * (narrow ? 0.5 : 0.75);
        lab.setAttribute('text-anchor', right ? 'end' : 'start');
        lab.setAttribute('x', right ? 14 : -14);
      };
      return place;
    };
    var place = drawTrail(), walked = false;
    if (still || hereT === 0) { place(hereT); walked = true; }
    else {
      var t0 = null;
      var step = function (ts) {
        if (t0 === null) t0 = ts;
        var k = Math.min(1, (ts - t0) / 2200), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        place(hereT * e);
        if (k < 1) requestAnimationFrame(step); else walked = true;
      };
      requestAnimationFrame(step);
    }
    var rt;
    window.addEventListener('resize', function () {
      clearTimeout(rt);
      rt = setTimeout(function () { if (walked) drawTrail()(hereT); }, 150);
    });
  }

  // ---- Trail down the Full Schedule ----------------------------------------
  var sched = document.querySelector('table.schedule');
  if (sched) {
    var fsHead = document.querySelector('#full-schedule > h2');
    if (fsHead) fsHead.insertAdjacentElement('afterend', el('div', { 'class': 'trail-key' },
      '<span><i></i>Class day</span><span><i class="test"></i>Test</span><span><i class="off"></i>No class</span>'));
    var hereRow = null;
    sched.querySelectorAll('tbody tr[data-date]').forEach(function (tr) {
      if (!hereRow && tr.getAttribute('data-date') >= todayIso && !tr.classList.contains('k-off')) hereRow = tr;
    });
    if (hereRow) {
      hereRow.classList.add('next');
      hereRow.cells[0].insertAdjacentHTML('beforeend', '<span class="here">You are here</span>');
      var schedBox = sched.closest('.schedule-scroll');
      if (schedBox) {
        var pin = el('span', { 'class': 'trail-pin', 'aria-hidden': 'true' });
        schedBox.appendChild(pin);
        var pinTo = function () {
          var hb = schedBox.getBoundingClientRect(), rb = hereRow.getBoundingClientRect();
          return (rb.top - hb.top + 8) + 'px';
        };
        var firstRow = sched.querySelector('tbody tr');
        pin.style.top = (firstRow.getBoundingClientRect().top - schedBox.getBoundingClientRect().top + 8) + 'px';
        var walkPin = function () { pin.style.top = pinTo(); };
        // Start walking once the schedule scrolls into view.
        if (still || !('IntersectionObserver' in window)) walkPin();
        else {
          var pinIO = new IntersectionObserver(function (ents) {
            if (ents[0].isIntersecting) { pinIO.disconnect(); setTimeout(walkPin, 200); }
          }, { threshold: 0.05 });
          pinIO.observe(sched);
        }
        window.addEventListener('resize', function () { pin.style.transition = 'none'; walkPin(); });
      }
    }
  }

  // ---- Trail cards: no dashed link off the end of a row ---------------------
  var markRowEnds = function () {
    document.querySelectorAll('.sheet-index').forEach(function (ix) {
      var cards = ix.querySelectorAll('.sheet');
      cards.forEach(function (c, i) {
        var nx = cards[i + 1];
        c.classList.toggle('row-end', !nx || nx.offsetTop !== c.offsetTop);
      });
    });
  };
  markRowEnds();
  window.addEventListener('resize', markRowEnds);

  // ---- Table of contents: drop a lone top entry (the page's own title) ----
  var tocList = document.querySelector('#TOC > ul');
  if (tocList && tocList.children.length === 1) {
    var sub = tocList.children[0].querySelector('ul');
    if (sub) { sub.classList.remove('collapse'); tocList.replaceWith(sub); }
  }

  // ---- Contour band behind every page title, in a palette color ----------
  var tb = document.querySelector('#title-block-header');
  if (tb && tb.querySelector('h1') && C.contours) {
    var name = (location.pathname.split('/').pop() || 'index.html');
    var col = getComputedStyle(document.body).getPropertyValue('--t-plan-edge').trim();
    if (!col && C.contourColors && C.contourColors.length) {
      var hsh = 0;
      for (var ci = 0; ci < name.length; ci++) hsh = (hsh * 31 + name.charCodeAt(ci)) >>> 0;
      col = C.contourColors[hsh % C.contourColors.length];
    }
    var holder = document.createElement('div');
    holder.innerHTML = C.contours;
    var svgEl = holder.firstElementChild;
    if (svgEl) {
      if (col) svgEl.style.stroke = col;
      tb.classList.add('has-contours');
      tb.insertBefore(svgEl, tb.firstChild);
      // A stretch of dashed trail across the band, with a stop on it.
      var bw = tb.clientWidth || 1000, bh = tb.clientHeight || 120, ns = 'http://www.w3.org/2000/svg';
      var tr = document.createElementNS(ns, 'svg');
      tr.setAttribute('class', 'trail'); tr.setAttribute('aria-hidden', 'true');
      tr.setAttribute('viewBox', '0 0 ' + bw + ' ' + bh); tr.setAttribute('preserveAspectRatio', 'none');
      tr.innerHTML = '<path d="M0 ' + bh * 0.85 + ' C ' + bw * 0.25 + ' ' + bh * 0.35 + ', ' + bw * 0.45 + ' ' + bh + ', ' + bw * 0.7 + ' ' + bh * 0.45 +
        ' S ' + bw * 0.92 + ' ' + bh * 0.25 + ', ' + bw + ' ' + bh * 0.4 + '" fill="none" stroke="#C8352B" stroke-width="3" stroke-dasharray="9 6"/>' +
        '<circle cx="' + bw * 0.7 + '" cy="' + bh * 0.45 + '" r="9" fill="#C8352B" stroke="#FFFFFF" stroke-width="3"/>';
      tb.insertBefore(tr, svgEl.nextSibling);
    }
  }

  // ---- Which page is this? -----------------------------------------------
  var page = (location.pathname.split('/').pop() || 'index.html').replace(/\.html$/, '');
  var tutorials = C.tutorials.filter(function (t) { return t.ready; });
  var tIdx = -1;
  tutorials.forEach(function (t, i) { if (t.file === page) tIdx = i; });
  var sidebar = document.getElementById('quarto-sidebar-toc-left') || document.querySelector('nav#TOC') && document.querySelector('nav#TOC').parentNode;

  function sideBlock(title, inner) {
    return el('div', { 'class': 'side-block' }, '<span class="side-title">' + title + '</span>' + inner);
  }
  function classDays(test) {
    return rows.filter(test).map(function (r) {
      return '<a href="index.html#full-schedule">' + esc(r.label) + ', ' + esc(r.topic) + '</a>';
    }).join('');
  }

  // ---- Tutorial pages ------------------------------------------------------
  if (tIdx >= 0) {
    var t = tutorials[tIdx];
    if (sidebar) {
      var used = classDays(function (r) { return r.tutorial && r.tutorial.file === t.file; });
      if (used) sidebar.appendChild(sideBlock('Used in Class', used));
    }
    var main = document.querySelector('main');
    if (main) {
      var prev = tutorials[tIdx - 1], next = tutorials[tIdx + 1];
      var pager = el('div', { 'class': 'sheet-pager' });
      pager.innerHTML = (prev ? '<a href="' + prev.file + '.html"><small>← Previous</small><b>' + esc(prev.title) + '</b></a>' : '<span></span>') +
        (next ? '<a href="' + next.file + '.html"><small>Next →</small><b>' + esc(next.title) + '</b></a>' : '');
      main.appendChild(pager);
    }
  }

  // ---- In-class activity pages -------------------------------------------
  var activities = (C.activities || []).filter(function (a) { return a.ready; });
  if (page === 'activities' && location.hash) {
    var old = activities.filter(function (a) { return '#' + a.anchor === location.hash; })[0];
    if (old) location.replace(old.file + '.html');
  }
  var aIdx = -1;
  activities.forEach(function (a, i) { if (a.file === page) aIdx = i; });
  if (aIdx >= 0) {
    var act = activities[aIdx];
    if (sidebar) {
      var day = classDays(function (r) { return r.date === act.date; });
      if (day) sidebar.appendChild(sideBlock('In Class', day));
    }
    var amain = document.querySelector('main');
    if (amain) {
      var aprev = activities[aIdx - 1], anext = activities[aIdx + 1];
      var apager = el('div', { 'class': 'sheet-pager' });
      apager.innerHTML = (aprev ? '<a href="' + aprev.file + '.html"><small>← Previous</small><b>' + esc(aprev.title) + '</b></a>' : '<span></span>') +
        (anext ? '<a href="' + anext.file + '.html"><small>Next →</small><b>' + esc(anext.title) + '</b></a>' : '');
      amain.appendChild(apager);
    }
  }

  // ---- Reading pages -------------------------------------------------------
  var rm = page.match(/^reading-(.+)$/);
  if (rm && sidebar) {
    var slug = rm[1];
    var hasIt = function (r) { return (r.readings || []).some(function (it) { return it.slug === slug; }); };
    var before = classDays(hasIt);
    if (before) sidebar.insertBefore(sideBlock('Read Before', before), sidebar.firstChild);
    var seen = {}, goes = '';
    rows.filter(hasIt).forEach(function (r) {
      if (r.tutorial && r.tutorial.href && !seen[r.tutorial.file]) {
        seen[r.tutorial.file] = 1;
        goes += '<a href="' + r.tutorial.href + '">' + esc(r.tutorial.title) + '</a>';
      }
    });
    if (goes) sidebar.appendChild(sideBlock('Tutorials', goes));
  }

  // ---- Reading quizzes -----------------------------------------------------
  document.querySelectorAll('.reading-quiz[data-quiz]').forEach(function (box) {
    var quiz = C.quizzes[box.getAttribute('data-quiz')];
    if (!quiz) { box.remove(); return; }
    box.innerHTML = '';
    quiz.questions.forEach(function (q, qi) {
      var wrap = el('fieldset', { 'class': 'quiz-q' });
      wrap.appendChild(el('legend', {}, (qi + 1) + '. ' + esc(q.q)));
      var why = el('p', { 'class': 'quiz-why', 'aria-live': 'polite' });
      q.options.forEach(function (opt, oi) {
        var lab = el('label', { 'class': 'quiz-opt' });
        var input = el('input', { type: 'radio', name: 'q' + qi + '-' + box.getAttribute('data-quiz') });
        input.addEventListener('change', function () {
          wrap.querySelectorAll('.quiz-opt').forEach(function (o) { o.classList.remove('right', 'wrong'); });
          var right = oi === q.answer;
          lab.classList.add(right ? 'right' : 'wrong');
          why.className = 'quiz-why ' + (right ? 'right' : 'wrong');
          why.textContent = (right ? 'Right. ' : 'Not quite. ') + q.why;
        });
        lab.appendChild(input);
        lab.appendChild(el('span', {}, esc(opt)));
        wrap.appendChild(lab);
      });
      wrap.appendChild(why);
      box.appendChild(wrap);
    });
  });
})();

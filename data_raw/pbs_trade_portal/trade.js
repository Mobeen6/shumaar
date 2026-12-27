/* =============================================================================
   Pakistan Trade Dashboard - core library (TD)
   Pakistan Bureau of Statistics | Developer: Arsalan Bashir
   State + URL sync, formatting, API, chart theme, Panel (download/share), DataTable, map.
   ============================================================================= */
(function () {
    'use strict';

    var TD = window.TD = {};
    var META = window.TRADE_META;
    var BASE = window.TRADE_BASE || '/';
    TD.meta = META;
    TD.base = BASE;

    // ---------------------------------------------------------------- lookups
    TD.countries = {}; TD.byIso3 = {}; TD.chapters = {}; TD.sections = {}; TD.continents = {}; TD.routes = {}; TD.blocs = {};
    TD.gateways = {}; TD.transports = {};   // customs route reference (database, Admin / Route codes)
    if (META) {
        META.countries.forEach(function (c) { TD.countries[c.id] = c; if (c.i3) TD.byIso3[c.i3] = c; });
        META.chapters.forEach(function (c) { TD.chapters[c.code] = c; });
        META.sections.forEach(function (s) { TD.sections[s.code] = s.n; });
        META.continents.forEach(function (c) { TD.continents[c.code] = c.n; });
        META.routes.forEach(function (r) { TD.routes[r.id] = r; });
        META.blocs.forEach(function (b) { TD.blocs[b.id] = b.n; });
        (META.gateways || []).forEach(function (g) { TD.gateways[g.k] = g; });
        (META.transportModes || []).forEach(function (t) { TD.transports[t.k] = t.n; });
    }
    /** Gateways on a land border with a country (ISO3), busiest first in the reference order. */
    TD.borderGateways = function (iso3) { return (META && META.gateways || []).filter(function (g) { return g.border === iso3; }); };

    // ---------------------------------------------------------------- utils
    TD.$ = function (sel, root) { return (root || document).querySelector(sel); };
    TD.$$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
    TD.esc = function (s) {
        return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
    };
    TD.el = function (html) { var t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; };
    function csrfToken() {
        var input = document.querySelector('input[name="__RequestVerificationToken"]');
        return input ? input.value : '';
    }
    TD.toast = function (msg) {
        var t = TD.$('#toast'); if (!t) return;
        t.textContent = msg; t.classList.add('show');
        clearTimeout(t._h); t._h = setTimeout(function () { t.classList.remove('show'); }, 2200);
    };
    TD.accessDialog = function (message, title) {
        var old = TD.$('#accessNoticeDialog'); if (old) old.remove();
        var signedIn = window.TRADE_AUTHENTICATED === true;
        var box = TD.el('<div class="access-dialog-backdrop" id="accessNoticeDialog" role="presentation">' +
            '<section class="access-dialog" role="alertdialog" aria-modal="true" aria-labelledby="accessDialogTitle" aria-describedby="accessDialogMessage" tabindex="-1">' +
            '<button class="access-dialog-close" type="button" aria-label="Close"><i class="bi bi-x-lg"></i></button>' +
            '<div class="access-dialog-icon"><i class="bi bi-shield-lock"></i></div>' +
            '<div><h2 id="accessDialogTitle">' + TD.esc(title || 'Download unavailable') + '</h2>' +
            '<p id="accessDialogMessage">' + TD.esc(message || 'This action is not available for your current access level.') + '</p>' +
            '<div class="access-dialog-actions">' + (!signedIn ? '<a class="btn-primary" href="' + BASE + 'Account/Login?returnUrl=' + encodeURIComponent(location.pathname + location.search) + '">Sign in</a>' : '') +
            '<button class="btn-ghost access-dialog-ok" type="button">' + (signedIn ? 'Understood' : 'Continue browsing') + '</button></div></div></section></div>');
        document.body.appendChild(box);
        function close() { box.classList.remove('open'); setTimeout(function () { box.remove(); }, 180); }
        box.querySelector('.access-dialog-close').addEventListener('click', close);
        box.querySelector('.access-dialog-ok').addEventListener('click', close);
        box.addEventListener('click', function (e) { if (e.target === box) close(); });
        box.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
        requestAnimationFrame(function () { box.classList.add('open'); box.querySelector('.access-dialog').focus(); });
    };
    TD.downloadPermit = function (format, page) {
        var body = 'format=' + encodeURIComponent(format) + '&page=' + encodeURIComponent(page || document.body.getAttribute('data-page') || '');
        return fetch(BASE + 'api/downloadpermit', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest', 'X-Request-Verification-Token': csrfToken() }, body: body })
            .then(function (r) { return r.text().then(function (t) { var j = {}; try { j = JSON.parse(t); } catch (e) { } if (!r.ok) throw new Error(j.error || 'The download could not be authorized.'); return j; }); })
            .catch(function (e) { TD.accessDialog(e.message); throw e; });
    };
    TD.sum = function (arr, f) { var s = 0; for (var i = 0; i < arr.length; i++) s += f(arr[i]) || 0; return s; };
    TD.debounce = function (fn, ms) { var h; return function () { var a = arguments, me = this; clearTimeout(h); h = setTimeout(function () { fn.apply(me, a); }, ms); }; };
    function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }

    // ---------------------------------------------------------------- periods
    var MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var MONTH = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    TD.MON = MON; TD.MONTH = MONTH;
    TD.FMON = [7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6];       // fiscal month order
    var P = TD.P = {
        y: function (ym) { return Math.floor(ym / 100); },
        m: function (ym) { return ym % 100; },
        add: function (ym, n) { var i = P.y(ym) * 12 + P.m(ym) - 1 + n; return Math.floor(i / 12) * 100 + (i % 12) + 1; },
        diff: function (a, b) { return (P.y(b) * 12 + P.m(b)) - (P.y(a) * 12 + P.m(a)); },
        fy: function (ym) { return P.m(ym) >= 7 ? P.y(ym) : P.y(ym) - 1; },
        fyLabel: function (fy) { return fy + '-' + String((fy + 1) % 100).padStart(2, '0'); },
        mon: function (ym) { return MON[P.m(ym)] + ' ' + P.y(ym); },
        monShort: function (ym) { return MON[P.m(ym)] + ' ' + String(P.y(ym) % 100).padStart(2, '0'); },
        range: function (a, b) {
            if (a === b) return MONTH[P.m(a)] + ' ' + P.y(a);
            return P.y(a) === P.y(b) ? MON[P.m(a)] + '\u2013' + P.mon(b) : P.mon(a) + ' \u2013 ' + P.mon(b);
        },
        fyIndex: function (m) { return m >= 7 ? m - 7 : m + 5; }    // Jul=0 .. Jun=11
    };

    // ---------------------------------------------------------------- state & URL
    var params = new URLSearchParams(location.search);
    var latest = META ? META.latest : 0, earliest = META ? META.earliest : 0;
    TD.latest = latest; TD.earliest = earliest;
    TD.state = {
        fy: parseInt(params.get('fy'), 10) || P.fy(latest),
        p: params.get('p') || 'ytd',
        from: parseInt(params.get('from'), 10) || 0,
        to: parseInt(params.get('to'), 10) || 0,
        cur: (params.get('cur') || store('td-cur') || 'USD').toUpperCase()
    };
    if (['USD', 'PKR'].indexOf(TD.state.cur) < 0) TD.state.cur = 'USD';
    TD.param = function (k, d) { var v = params.get(k); return v == null ? d : v; };
    TD.setParam = function (k, v) {
        if (v == null || v === '') params.delete(k); else params.set(k, v);
        history.replaceState(null, '', location.pathname + (params.toString() ? '?' + params.toString() : '') + location.hash);
    };

    function resolvePeriod() {
        var s = TD.state, fy = s.fy, from, to, label;
        if (s.p === 'custom' && s.from && s.to) { from = Math.min(s.from, s.to); to = Math.max(s.from, s.to); }
        else if (/^q[1-4]$/.test(s.p)) {
            var q = +s.p[1];
            from = q <= 2 ? fy * 100 + 7 + (q - 1) * 3 : (fy + 1) * 100 + 1 + (q - 3) * 3;
            to = P.add(from, 2);
        }
        else if (/^m\d+$/.test(s.p)) { var mm = +s.p.slice(1); from = to = (mm >= 7 ? fy : fy + 1) * 100 + mm; }
        else { s.p = 'ytd'; from = fy * 100 + 7; to = (fy + 1) * 100 + 6; }
        to = Math.min(to, latest); from = Math.max(from, earliest);
        if (from > to) from = to;
        var months = P.diff(from, to) + 1;
        var isFy = P.m(from) === 7 && months === 12;
        if (s.p === 'ytd') label = (isFy ? 'FY ' : 'FY ') + P.fyLabel(fy) + (isFy ? '' : ' (' + P.range(from, to) + ')');
        else if (/^q/.test(s.p)) label = s.p.toUpperCase() + ' FY ' + P.fyLabel(fy) + ' (' + P.range(from, to) + ')';
        else label = P.range(from, to);
        TD.period = {
            from: from, to: to, pfrom: from - 100, pto: to - 100, months: months, isFullFy: isFy,
            label: label, range: P.range(from, to), prevRange: P.range(from - 100, to - 100),
            hasPrev: from - 100 >= earliest, fy: P.fy(to)
        };
        return TD.period;
    }
    TD.resolvePeriod = resolvePeriod;

    function writeState() {
        var s = TD.state;
        params.set('fy', s.fy); params.set('p', s.p);
        if (s.p === 'custom') { params.set('from', s.from); params.set('to', s.to); } else { params.delete('from'); params.delete('to'); }
        if (s.cur !== 'USD') params.set('cur', s.cur); else params.delete('cur');
        store('td-cur', s.cur);
        history.replaceState(null, '', location.pathname + '?' + params.toString() + location.hash);
    }

    var listeners = [];
    TD.onChange = function (fn) { listeners.push(fn); };
    TD.refresh = function () { resolvePeriod(); updateFilterNote(); listeners.forEach(function (fn) { try { fn(TD.period); } catch (e) { console.error(e); } }); };

    // ---------------------------------------------------------------- currency & formatting
    TD.ci = function () { return TD.state.cur === 'PKR' ? 1 : TD.state.cur === 'SDR' ? 2 : 0; };
    TD.v = function (arr) { return arr ? (arr[TD.ci()] || 0) : 0; };
    TD.q = function (arr) { return arr ? (arr[3] || 0) : 0; };
    TD.sym = function () { return TD.state.cur === 'PKR' ? 'Rs ' : TD.state.cur === 'SDR' ? 'SDR ' : '$'; };
    /** First month with values in each currency: rupees from the start, US$ from META.usdFrom (Jul 2003), SDR from META.sdrFrom (Jan 2014). */
    var usdFrom = (META && META.usdFrom) || 201401, sdrFrom = (META && META.sdrFrom) || 201401;
    TD.usdFrom = usdFrom; TD.sdrFrom = sdrFrom;
    TD.curFrom = function (cur) { cur = cur || TD.state.cur; return cur === 'PKR' ? earliest : Math.max(earliest, cur === 'SDR' ? sdrFrom : usdFrom); };
    TD.valueStart = function () { return TD.curFrom(); };
    /** First complete fiscal year (July-June, labelled by its starting year) with values in the selected currency. */
    TD.firstFy = function () {
        var f = META.fys[META.fys.length - 1].fy, s = TD.valueStart();
        return TD.state.cur === 'PKR' ? f : Math.max(f, P.m(s) <= 7 ? P.y(s) : P.y(s) + 1);
    };

    function scale(v) {
        var a = Math.abs(v);
        if (a >= 1e12 && TD.state.cur === 'PKR') return [v / 1e12, 'tn'];
        if (a >= 1e9) return [v / 1e9, 'bn'];
        if (a >= 1e6) return [v / 1e6, 'mn'];
        if (a >= 1e3) return [v / 1e3, 'K'];
        return [v, ''];
    }
    function dec(x) { var a = Math.abs(x); return a >= 100 ? 0 : a >= 10 ? 1 : 2; }
    TD.fmt = function (x, d) { return Number(x).toLocaleString('en-US', { minimumFractionDigits: d == null ? 0 : d, maximumFractionDigits: d == null ? 0 : d }); };
    TD.money = function (v, opts) {
        if (v == null || isNaN(v)) return '\u2013';
        var s = scale(v), requested = opts && typeof opts === 'object' ? Number(opts.d) : NaN;
        var d = Number.isInteger(requested) && requested >= 0 && requested <= 20 ? requested : dec(s[0]);
        var neg = v < 0 ? '\u2212' : '';
        return neg + TD.sym() + TD.fmt(Math.abs(s[0]), d) + (s[1] ? ' ' + s[1] : '');
    };
    TD.axisMoney = function (v) {
        if (v === 0) return '0';
        var s = scale(v), d = Math.abs(s[0]) >= 10 || Number.isInteger(s[0]) ? 0 : 1;
        return (v < 0 ? '\u2212' : '') + TD.sym().trim() + TD.fmt(Math.abs(s[0]), d) + s[1];
    };
    TD.num = function (v) { return v == null ? '\u2013' : TD.fmt(v, 0); };
    TD.growth = function (cur, prev) { return prev > 0 ? (cur - prev) / prev * 100 : null; };
    TD.pct = function (g, d) {
        if (g == null || !isFinite(g)) return '\u2013';
        var dd = d == null ? 1 : d, r = Math.round(Math.abs(g) * Math.pow(10, dd));
        return (r === 0 ? '' : g > 0 ? '+' : '\u2212') + TD.fmt(Math.abs(g), dd) + '%';
    };
    TD.share = function (part, whole, d) { return whole > 0 ? TD.fmt(part / whole * 100, d == null ? 1 : d) + '%' : '\u2013'; };
    /** Signed change badge. goodUp: true (up is good), false (up is bad), null (neutral). */
    TD.delta = function (g, goodUp, text) {
        if (g == null || !isFinite(g)) return '<span class="delta neutral">\u2013</span>';
        if (Math.abs(g) < 0.05 && !text) g = 0;   // rounds to 0.0%: show as unchanged
        var up = g > 0, cls = goodUp == null || g === 0 ? 'neutral' : (up === goodUp ? (up ? 'up-good' : 'down-good') : (up ? 'up-bad' : 'down-bad'));
        var icon = g > 0 ? 'bi-arrow-up-right' : g < 0 ? 'bi-arrow-down-right' : 'bi-dash';
        return '<span class="delta ' + cls + '"><i class="bi ' + icon + '" aria-hidden="true"></i>' + (text || TD.pct(g)) +
            '<span class="visually-hidden">' + (up ? ' increase' : ' decrease') + '</span></span>';
    };
    TD.flag = function (i2) { return i2 ? '<span class="fi fi-' + String(i2).toLowerCase() + '" aria-hidden="true"></span> ' : ''; };
    TD.unitName = function (u) {
        var map = { KG: 'kg', MT: 'tonne', NO: 'unit', DOZ: 'dozen', PAIR: 'pair', LTR: 'litre', SQM: 'm\u00b2', GR: 'gram', M: 'metre', CM: 'cm', CBM: 'm\u00b3', KWH: 'kWh', CT: 'carat', SET: 'set', THOU: 'thousand', GRS: 'gross', DZN: 'dozen', SQF: 'sq ft' };
        return map[(u || '').toUpperCase()] || (u || '').toLowerCase();
    };

    // ---------------------------------------------------------------- links (carry period & currency)
    function carry() {
        var q = new URLSearchParams(); var s = TD.state;
        q.set('fy', s.fy); q.set('p', s.p);
        if (s.p === 'custom') { q.set('from', s.from); q.set('to', s.to); }
        if (s.cur !== 'USD') q.set('cur', s.cur);
        return q;
    }
    TD.link = {
        country: function (id) { var q = carry(); return BASE + 'Home/Country/' + id + '?' + q; },
        product: function (hs) { var q = carry(); q.set('hs', hs); return BASE + 'Home/Product?' + q; },
        page: function (name, extra) { var q = carry(); if (extra) Object.keys(extra).forEach(function (k) { q.set(k, extra[k]); }); return BASE + 'Home/' + name + '?' + q; }
    };
    document.addEventListener('click', function (e) {
        var a = e.target.closest && e.target.closest('a[data-carry]');
        if (a) { var u = new URL(a.href, location.href); carry().forEach(function (v, k) { if (!u.searchParams.has(k)) u.searchParams.set(k, v); }); a.href = u.toString(); }
    });

    // Tariff-line permission is supplied by the server; API guards remain authoritative.
    TD.maxHsDigits = Number(window.TRADE_MAX_HS || 4);
    TD.canTariff = TD.maxHsDigits >= 8;
    TD.signInUrl = function () { return BASE + 'Account/Login?returnUrl=' + encodeURIComponent(location.pathname + location.search + location.hash); };
    TD.tariffNotice = function () { return '<div class="empty">8-digit tariff lines and their visualizations require additional access. ' + (window.TRADE_AUTHENTICATED ? 'Ask an administrator to update your role.' : '<a href="' + TD.esc(TD.signInUrl()) + '">Sign in</a>') + '</div>'; };
    TD.tariffAccess = function (title) {
        var main = TD.$('#main'), box = TD.$('#tariffAccess');
        if (!box) {
            box = document.createElement('section');
            box.id = 'tariffAccess';
            box.className = 'tariff-access';
            box.innerHTML = '<div class="tariff-access-icon"><i class="bi bi-lock" aria-hidden="true"></i></div>' +
                '<div><h2>Detailed tariff-line analysis</h2><p>8-digit Pakistan Customs Tariff lines and their visualizations require an authorised role.</p>' +
                '<div class="tariff-features" aria-label="Restricted analysis"></div></div>' +
                (window.TRADE_AUTHENTICATED ? '' : '<a class="btn-primary tariff-access-action" href="' + TD.esc(TD.signInUrl()) + '"><i class="bi bi-box-arrow-in-right" aria-hidden="true"></i> Sign in to view</a>');
            main.appendChild(box);
        }
        var features = TD.$('.tariff-features', box);
        title = title || 'Tariff-line detail';
        var exists = [].some.call(features.children, function (item) { return item.getAttribute('data-feature') === title; });
        if (!exists) {
            var tag = document.createElement('span'); tag.setAttribute('data-feature', title); tag.textContent = title; features.appendChild(tag);
        }
        return box;
    };
    // Keep restricted detail out of the middle of otherwise public analysis. Locked panels are
    // represented once, in a compact access block at the bottom of the page before the footer.
    TD.lockTariff = function (panel) {
        panel.setData([], []); panel.controls(''); panel.loading(false);
        panel.host.classList.add('tariff-locked');
        panel.host.style.display = 'none';
        TD.tariffAccess(panel.titleText);
        window.requestAnimationFrame(function () {
            TD.$$('.section-title.tariff-only').forEach(function (heading) { heading.style.display = 'none'; });
        });
        return panel;
    };
    window.addEventListener('pageshow', function (e) { if (e.persisted) location.reload(); });

    // Preserve public chapter/heading trade on pages whose detailed charts use tariff lines.
    TD.publicProductOverview = function (hs) {
        var grid = TD.$('.grid');
        grid.innerHTML = '<div class="c6" id="publicTradeFy"></div><div class="c6" id="publicTradeMonth"></div><div class="c6" id="publicTradeX"></div><div class="c6" id="publicTradeM"></div>';
        TD.tariffAccess('8-digit product and unit-value detail');
        var panels = {
            fy: TD.panel('#publicTradeFy', { title: 'Trade by fiscal year', height: 340 }),
            month: TD.panel('#publicTradeMonth', { title: 'Monthly trade', height: 340 }),
            x: TD.panel('#publicTradeX', { title: 'Top export markets', height: 420 }),
            m: TD.panel('#publicTradeM', { title: 'Top import sources', height: 420 })
        };
        var request = 0;
        function render() {
            var current = ++request, p = TD.period;
            TD.valueNotice(TD.$('#valueNotice'), p.from);
            Object.keys(panels).forEach(function (k) { panels[k].loading(true); });
            Promise.all([
                TD.agg({ flow: 'B', from: TD.firstFy() * 100 + 7, to: TD.latest, by: 'fy', hs: hs }),
                TD.agg({ flow: 'B', from: Math.max(TD.valueStart(), P.add(p.to, -35)), to: p.to, by: 'month', hs: hs }),
                TD.agg({ flow: 'B', from: p.from, to: p.to, by: 'country', hs: hs })
            ]).then(function (r) {
                if (current !== request) return;
                TD.c.fyBars(panels.fy, r[0].rows, ['x', 'm']);
                panels.month.title('Monthly trade', 'HS ' + hs + ' ? values only');
                if (r[1].rows.length) TD.c.trend(panels.month, r[1].rows, { highlight: [p.from, p.to], line: true }); else panels.month.empty();
                ['x', 'm'].forEach(function (f) {
                    var rows = r[2].rows.filter(function (row) { return TD.v(row[f]) > 0; }).sort(function (a, b) { return TD.v(b[f]) - TD.v(a[f]); });
                    panels[f].title(f === 'x' ? 'Top export markets' : 'Top import sources', p.range);
                    TD.c.topBars(panels[f], { items: rows, n: 12, value: function (row) { return TD.v(row[f]); }, label: function (row) { return row.n; }, flag: function (row) { return row.i2; }, code: function (row) { return row.i3 || row.k; }, color: TD.colors()[f], total: TD.v(r[2].total[f]), codeLabel: 'ISO', nameLabel: 'Country', onClick: function (row) { location.href = TD.link.country(row.k); } });
                });
            }).catch(function (e) { if (current === request) Object.keys(panels).forEach(function (k) { panels[k].error(e); }); });
        }
        TD.onChange(render);
        render();
    };

    // ---------------------------------------------------------------- API
    var cache = new Map();
    TD.agg = function (o) {
        var pageLimit = Number(window.TRADE_PAGE_MAX_HS || TD.maxHsDigits || 4);
        var level = function (dim) { var match = /^hs([2468])$/.exec(dim || ''); return match ? Number(match[1]) : 0; };
        var hsCodes = String(o.hs || '').split(/[ ,;]+/).filter(Boolean);
        if (level(o.by) > pageLimit || level(o.by2) > pageLimit || hsCodes.some(function (code) { return code.replace(/\D/g, '').length > pageLimit; }))
            return Promise.reject(new Error('This page is limited to HS ' + pageLimit + '-digit detail.'));
        var q = new URLSearchParams();
        Object.keys(o).forEach(function (k) { if (o[k] != null && o[k] !== '') q.set(k, Array.isArray(o[k]) ? o[k].join(',') : o[k]); });
        return TD.get('api/agg?' + q.toString());
    };
    TD.get = function (path) {
        if (cache.has(path)) return cache.get(path);
        var pr = fetch(BASE + path, { headers: { 'Accept': 'application/json' } }).then(function (r) {
            return r.json().then(function (j) { if (!r.ok) throw new Error(j && j.error || ('HTTP ' + r.status)); return j; });
        });
        pr.catch(function () { cache.delete(path); });
        cache.set(path, pr);
        return pr;
    };
    /** Index rows by key. */
    TD.index = function (rows, key) { var m = {}; (rows || []).forEach(function (r) { m[key ? r[key] : r.k] = r; }); return m; };

    // ---------------------------------------------------------------- colors & chart theme
    TD.css = function (name) { return getComputedStyle(document.documentElement).getPropertyValue('--' + name).trim(); };
    TD.palette = function () { return ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'].map(TD.css); };
    TD.colors = function () {
        var ramp = function (pfx) { return ['100', '200', '300', '400', '500', '600', '700'].map(function (n) { return TD.css(pfx + n); }); };
        return {
            x: TD.css('exports'), m: TD.css('imports'), xh: TD.css('exports-hi'), mh: TD.css('imports-hi'), b: TD.css('balance'),
            ink: TD.css('ink'), ink2: TD.css('ink-2'), muted: TD.css('muted'),
            grid: TD.css('grid'), axis: TD.css('axis'), surface: TD.css('surface'), surface2: TD.css('surface-2'), border: TD.css('border'),
            seq: ramp('q'), gseq: ramp('g'), rseq: ramp('r'),
            div: ['div-neg-3', 'div-neg-2', 'div-neg-1', 'div-mid', 'div-pos-1', 'div-pos-2', 'div-pos-3'].map(TD.css),
            good: TD.css('good'), critical: TD.css('critical'), brand: TD.css('brand')
        };
    };
    /** Magnitude ramp for a flow: green for exports, red for imports, blue otherwise. */
    TD.ramp = function (flow) { var c = TD.colors(); return flow === 'x' ? c.gseq : flow === 'm' ? c.rseq : c.seq; };
    /** Four steps, low -> high, where higher is always darker (light theme: 100..700; dark theme: 700..400, since 100 vanishes on the dark page). */
    TD.rampDark = function (flow) { var r = TD.ramp(flow); return TD.isDark() ? [r[6], r[5], r[4], r[3]] : [r[0], r[2], r[4], r[6]]; };

    // ---- colour helpers for gradients
    function hexRgb(h) { h = String(h).trim().replace('#', ''); if (h.length === 3) h = h.replace(/./g, '$&$&'); var n = parseInt(h, 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
    function isHex(c) { return typeof c === 'string' && /^#([0-9a-f]{3}){1,2}$/i.test(c.trim()); }
    TD.mix = function (a, b, t) { var x = hexRgb(a), y = hexRgb(b); return 'rgb(' + x.map(function (v, i) { return Math.round(v + (y[i] - v) * t); }).join(',') + ')'; };
    TD.rgba = function (h, a) { var x = hexRgb(h); return 'rgba(' + x.join(',') + ',' + a + ')'; };
    /** A solid colour from either a hex string or an ECharts gradient (for swatches). */
    TD.solid = function (c) { return c && c.colorStops ? c.colorStops[0].color : c; };
    /** Bar gradient: series colour at the baseline, lighter tint at the data end. */
    TD.barGrad = function (c, horizontal) {
        if (!isHex(c)) return c;
        var light = TD.mix(c, '#ffffff', TD.isDark() ? .22 : .32);
        return horizontal
            ? new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: c }, { offset: 1, color: light }])
            : new echarts.graphic.LinearGradient(0, 1, 0, 0, [{ offset: 0, color: c }, { offset: 1, color: light }]);
    };
    TD.areaGrad = function (c, a) {
        if (!isHex(c)) return c;
        return new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: TD.rgba(c, a) }, { offset: 1, color: TD.rgba(c, 0) }]);
    };
    TD.isDark = function () { return getComputedStyle(document.documentElement).colorScheme === 'dark' || document.documentElement.getAttribute('data-theme') === 'dark'; };

    TD.themeBase = function () {
        var c = TD.colors(), font = getComputedStyle(document.body).fontFamily;
        var axis = {
            axisLine: { lineStyle: { color: c.axis } }, axisTick: { show: false },
            axisLabel: { color: c.muted, fontSize: 12, fontFamily: font },
            splitLine: { lineStyle: { color: c.grid, type: 'solid', width: 1 } },
            nameTextStyle: { color: c.muted, fontSize: 12 }
        };
        return {
            color: TD.palette(),
            backgroundColor: 'transparent',
            textStyle: { fontFamily: font, color: c.ink2 },
            animationDuration: 500,
            grid: { left: 8, right: 16, top: 36, bottom: 8, containLabel: true },
            legend: { top: 0, left: 0, icon: 'roundRect', itemWidth: 12, itemHeight: 12, itemGap: 16, textStyle: { color: c.ink2, fontSize: 13 } },
            tooltip: {
                backgroundColor: TD.isDark() ? 'rgba(22,30,27,.86)' : 'rgba(255,255,255,.86)', borderColor: TD.isDark() ? 'rgba(255,255,255,.12)' : 'rgba(255,255,255,.9)', borderWidth: 1, padding: [10, 14],
                textStyle: { color: c.ink, fontSize: 13, fontFamily: font },
                extraCssText: 'box-shadow:0 14px 40px rgba(0,0,0,.18);border-radius:14px;backdrop-filter:blur(14px) saturate(170%);-webkit-backdrop-filter:blur(14px) saturate(170%);',
                confine: true
            },
            xAxis: axis, yAxis: axis, _axis: axis
        };
    };
    function isObj(o) { return o && typeof o === 'object' && !Array.isArray(o); }
    function deepMerge(a, b) {
        var out = Array.isArray(a) ? a.slice() : Object.assign({}, a);
        Object.keys(b || {}).forEach(function (k) { out[k] = isObj(a && a[k]) && isObj(b[k]) ? deepMerge(a[k], b[k]) : b[k]; });
        return out;
    }
    /** Merge a chart option with the theme; axes get the axis styling; bars and areas get gradients. */
    TD.opt = function (o) {
        var b = TD.themeBase(), ax = b._axis; delete b._axis;
        ['xAxis', 'yAxis'].forEach(function (k) {
            if (Array.isArray(o[k])) o[k] = o[k].map(function (a) { return deepMerge(ax, a); });
            else if (o[k]) o[k] = deepMerge(ax, o[k]);
            delete b[k];
        });
        var out = deepMerge(b, o);
        var y = Array.isArray(out.yAxis) ? out.yAxis[0] : out.yAxis, horizontal = !!(y && y.type === 'category');
        (Array.isArray(out.series) ? out.series : out.series ? [out.series] : []).forEach(function (s) {
            if (s.type === 'bar') {
                if (s.color) s.color = TD.barGrad(s.color, horizontal);
                if (s.itemStyle && s.itemStyle.color) s.itemStyle = Object.assign({}, s.itemStyle, { color: TD.barGrad(s.itemStyle.color, horizontal) });
                if (Array.isArray(s.data)) s.data = s.data.map(function (d) {
                    return d && d.itemStyle && d.itemStyle.color ? Object.assign({}, d, { itemStyle: Object.assign({}, d.itemStyle, { color: TD.barGrad(d.itemStyle.color, horizontal) }) }) : d;
                });
            }
            if (s.areaStyle && isHex(s.areaStyle.color)) {
                var a = s.areaStyle.opacity != null ? Math.min(.45, s.areaStyle.opacity * 3) : .3;
                s.areaStyle = Object.assign({}, s.areaStyle, { color: TD.areaGrad(s.areaStyle.color, a), opacity: 1 });
            }
        });
        return TD.applyWorldView(out);
    };
    /** Bar data item with 4px rounded data-end, square at the baseline. */
    TD.bar = function (v, horizontal, extra) {
        var r = horizontal ? (v >= 0 ? [0, 4, 4, 0] : [4, 0, 0, 4]) : (v >= 0 ? [4, 4, 0, 0] : [0, 0, 4, 4]);
        return Object.assign({ value: v, itemStyle: { borderRadius: r } }, extra || {});
    };
    TD.tipRow = function (color, name, value) {
        return '<div style="display:flex;gap:8px;align-items:center;justify-content:space-between;min-width:180px">' +
            '<span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:' + TD.solid(color) + ';margin-right:6px"></span>' + TD.esc(name) + '</span>' +
            '<b style="font-variant-numeric:tabular-nums">' + value + '</b></div>';
    };
    TD.tipHead = function (t) { return '<div style="font-weight:650;margin-bottom:4px">' + t + '</div>'; };

    // ---------------------------------------------------------------- Panel
    var panels = [];
    TD.panels = panels;
    var panelSeq = 0;

    function Panel(target, o) {
        o = o || {};
        var host = typeof target === 'string' ? TD.$(target) : target;
        this.o = o;
        this.id = host.id || ('panel-' + (++panelSeq));
        host.id = this.id;
        host.classList.add('panel');
        host.innerHTML =
            '<div class="panel-head"><div class="panel-titles"><h3 class="panel-title"></h3><div class="panel-sub"></div></div>' +
            '<div class="panel-tools">' +
            (o.table === false ? '' : '<button class="tbtn t-table" type="button" title="Show as table" aria-label="Show data as table"><i class="bi bi-table"></i></button>') +
            '<button class="tbtn t-dl" type="button" title="Download" aria-label="Download" aria-haspopup="true" aria-expanded="false"><i class="bi bi-download"></i></button>' +
            '<button class="tbtn t-share" type="button" title="Share" aria-label="Share" aria-haspopup="true" aria-expanded="false"><i class="bi bi-share"></i></button>' +
            '<button class="tbtn t-full" type="button" title="Full screen" aria-label="Full screen"><i class="bi bi-arrows-fullscreen"></i></button>' +
            '</div></div>' +
            '<div class="panel-controls"></div>' +
            '<div class="panel-body"><div class="panel-chart"></div><div class="panel-table"></div><div class="panel-html"></div></div>' +
            '<div class="panel-foot"></div>' +
            '<div class="menu m-dl" role="menu"></div><div class="menu m-share" role="menu"></div>';
        this.host = host;
        this.chartEl = TD.$('.panel-chart', host);
        this.tableEl = TD.$('.panel-table', host);
        this.htmlEl = TD.$('.panel-html', host);
        this.controlsEl = TD.$('.panel-controls', host);
        // fill: the chart grows to the panel's height when a neighbour in the same row is taller (height = minimum).
        if (o.fill) { host.classList.add('fill'); if (o.height) this.chartEl.style.minHeight = o.height + 'px'; }
        else if (o.height) this.chartEl.style.height = o.height + 'px';
        if (o.controls) this.controls(o.controls);
        this.title(o.title || '', o.sub || '');
        this.foot(o.foot || '');
        this.data = null;
        this.wire();
        panels.push(this);
    }
    Panel.prototype.title = function (t, sub) {
        this.titleText = t; this.subText = sub || '';
        TD.$('.panel-title', this.host).textContent = t;
        TD.$('.panel-sub', this.host).innerHTML = sub || '';
        return this;
    };
    Panel.prototype.foot = function (html) { TD.$('.panel-foot', this.host).innerHTML = (html || '') + (this.isWorldMap ? '<div class="world-view-note">' + TD.worldViewNote + '</div>' : ''); return this; };
    Panel.prototype.controls = function (html) { this.controlsEl.innerHTML = html; this.controlsEl.style.display = html ? '' : 'none'; return this; };
    Panel.prototype.loading = function (on) { this.host.classList.toggle('loading', !!on); return this; };
    Panel.prototype.error = function (err) {
        this.loading(false);
        this.disposeChart();
        this.htmlEl.innerHTML = '<div class="error-box"><i class="bi bi-exclamation-triangle"></i> Could not load this view: ' + TD.esc(err && err.message || err) + '</div>';
        console.error(err);
        return this;
    };
    Panel.prototype.empty = function (msg) {
        this.loading(false); this.disposeChart(); this.chartEl.style.display = 'none';
        this.htmlEl.innerHTML = '<div class="empty">' + TD.esc(msg || 'No data for the selected period.') + '</div>';
        return this;
    };
    Panel.prototype.disposeChart = function () { if (this.ec) { this.ec.dispose(); this.ec = null; } };
    /** Render an ECharts option (merged with the theme). */
    Panel.prototype.chart = function (option) {
        this.loading(false);
        this.htmlEl.innerHTML = '';
        this.chartEl.style.display = '';
        if (!this.chartEl.style.height) this.chartEl.style.height = (this.o.height || 320) + 'px';
        if (!this.ec) {
            this.ec = echarts.init(this.chartEl, null, { renderer: 'canvas' });
            var me = this;
            if (window.ResizeObserver) { this._ro = new ResizeObserver(function () { me.ec && me.ec.resize(); }); this._ro.observe(this.chartEl); }
        }
        this.isWorldMap = TD.isWorldMap(option);
        this.ec.setOption(TD.opt(option), true);
        this.host.classList.remove('no-chart');
        return this.ec;
    };
    /** Render arbitrary HTML as the panel's main content (no chart). */
    Panel.prototype.html = function (html) {
        this.loading(false); this.disposeChart();
        this.chartEl.style.display = 'none';
        this.htmlEl.innerHTML = html;
        this.host.classList.add('no-chart');
        return this.htmlEl;
    };
    /**
     * Attach the data behind the view (used by table view, CSV and Excel).
     * columns: [{label, num}] ; rows: arrays of raw values.
     */
    Panel.prototype.setData = function (columns, rows, opts) {
        this.data = { columns: columns, rows: rows, opts: opts || {} };
        if (this.host.classList.contains('show-table')) this.renderTable();
        return this;
    };
    Panel.prototype.renderTable = function () {
        if (!this.data) { this.tableEl.innerHTML = '<div class="empty">No data.</div>'; return; }
        var d = this.data;
        TD.dataTable(this.tableEl, {
            columns: d.columns.map(function (c, i) {
                return { key: i, label: c.label || c, num: c.num, fmt: c.fmt };
            }),
            rows: d.rows, pageSize: 200, search: d.rows.length > 15
        });
    };
    Panel.prototype.wire = function () {
        var me = this, host = this.host;
        var dl = TD.$('.m-dl', host), sh = TD.$('.m-share', host);
        function close() { [dl, sh].forEach(function (m) { m.classList.remove('open'); }); TD.$$('.tbtn[aria-expanded]', host).forEach(function (b) { b.setAttribute('aria-expanded', 'false'); }); }
        function toggle(menu, btn, build) {
            var open = !menu.classList.contains('open'); closeAllMenus(); if (!open) return;
            build(menu); menu.classList.add('open'); btn.setAttribute('aria-expanded', 'true');
        }
        var tb = TD.$('.t-table', host);
        if (tb) tb.addEventListener('click', function () {
            var on = host.classList.toggle('show-table'); tb.classList.toggle('on', on);
            tb.title = on ? 'Show as chart' : 'Show as table';
            if (on) me.renderTable(); else if (me.ec) me.ec.resize();
        });
        TD.$('.t-dl', host).addEventListener('click', function (e) { e.stopPropagation(); toggle(dl, this, function (m) { m.innerHTML = me.dlMenu(); }); });
        TD.$('.t-share', host).addEventListener('click', function (e) { e.stopPropagation(); toggle(sh, this, function (m) { m.innerHTML = me.shareMenu(); }); });
        TD.$('.t-full', host).addEventListener('click', function () {
            if (document.fullscreenElement) document.exitFullscreen(); else if (host.requestFullscreen) host.requestFullscreen();
        });
        host.addEventListener('fullscreenchange', function () { setTimeout(function () { me.ec && me.ec.resize(); }, 50); });
        [dl, sh].forEach(function (m) {
            m.addEventListener('click', function (e) {
                var b = e.target.closest('[data-act]'); if (!b) return;
                e.stopPropagation(); close(); me.act(b.getAttribute('data-act'));
            });
        });
    };
    function closeAllMenus() {
        TD.$$('.menu.open').forEach(function (m) { m.classList.remove('open'); });
        TD.$$('.tbtn[aria-expanded=true]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
    }
    document.addEventListener('click', closeAllMenus);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAllMenus(); });

    Panel.prototype.dlMenu = function () {
        var h = '<div class="mh">Image</div>';
        h += this.ec ? '<button data-act="png" role="menuitem"><i class="bi bi-file-earmark-image"></i> PNG image (high resolution)</button>'
            : '<button disabled role="menuitem" style="opacity:.5"><i class="bi bi-file-earmark-image"></i> Image not available for tables</button>';
        h += '<hr><div class="mh">Data</div>';
        h += '<button data-act="csv" role="menuitem"><i class="bi bi-filetype-csv"></i> CSV</button>';
        h += '<button data-act="xlsx" role="menuitem"><i class="bi bi-file-earmark-spreadsheet"></i> Excel (.xlsx)</button>';
        h += '<hr><button data-act="print" role="menuitem"><i class="bi bi-printer"></i> Print page</button>';
        return h;
    };
    Panel.prototype.shareMenu = function () {
        var h = '<div class="mh">Share this view</div>';
        if (navigator.share) h += '<button data-act="native" role="menuitem"><i class="bi bi-phone"></i> Share' + (this.ec ? ' image' : '') + '\u2026</button>';
        h += '<button data-act="x" role="menuitem"><i class="bi bi-twitter-x"></i> X (Twitter)</button>' +
            '<button data-act="facebook" role="menuitem"><i class="bi bi-facebook"></i> Facebook</button>' +
            '<button data-act="linkedin" role="menuitem"><i class="bi bi-linkedin"></i> LinkedIn</button>' +
            '<button data-act="whatsapp" role="menuitem"><i class="bi bi-whatsapp"></i> WhatsApp</button>' +
            '<button data-act="email" role="menuitem"><i class="bi bi-envelope"></i> Email</button>' +
            '<hr><button data-act="copy" role="menuitem"><i class="bi bi-link-45deg"></i> Copy link to this chart</button>';
        return h;
    };
    Panel.prototype.fileName = function () {
        return (this.titleText + ' ' + (TD.period ? TD.period.range : '')).replace(/[^a-z0-9]+/gi, '_').replace(/^_|_$/g, '').slice(0, 90) || 'pakistan_trade';
    };
    Panel.prototype.shareText = function () {
        return this.titleText + (TD.period ? ' \u2014 ' + TD.period.label : '') + ' | Pakistan Bureau of Statistics';
    };
    Panel.prototype.shareUrl = function () { return location.origin + location.pathname + location.search + '#' + this.id; };
    Panel.prototype.act = function (a) {
        var me = this, url = encodeURIComponent(this.shareUrl()), text = encodeURIComponent(this.shareText());
        switch (a) {
            case 'png': TD.downloadPermit('png', this.titleText).then(function () { return me.png(); }).then(function (blob) { saveBlob(blob, me.fileName() + '.png'); }).catch(function () { }); break;
            case 'csv': TD.downloadPermit('csv', this.titleText).then(function () { me.csv(); }).catch(function () { }); break;
            case 'xlsx': this.xlsx(); break;
            case 'print': window.print(); break;
            case 'x': openWin('https://twitter.com/intent/tweet?text=' + text + '&url=' + url); break;
            case 'facebook': openWin('https://www.facebook.com/sharer/sharer.php?u=' + url); break;
            case 'linkedin': openWin('https://www.linkedin.com/sharing/share-offsite/?url=' + url); break;
            case 'whatsapp': openWin('https://wa.me/?text=' + text + '%20' + url); break;
            case 'email': location.href = 'mailto:?subject=' + text + '&body=' + text + '%0A%0A' + url; break;
            case 'copy': copyText(this.shareUrl()); break;
            case 'native':
                var base = { title: this.titleText, text: this.shareText(), url: this.shareUrl() };
                if (this.ec) {
                    this.png().then(function (blob) {
                        var file = new File([blob], me.fileName() + '.png', { type: 'image/png' });
                        var d = Object.assign({}, base, { files: [file] });
                        return navigator.canShare && navigator.canShare(d) ? navigator.share(d) : navigator.share(base);
                    }).catch(function () { });
                } else navigator.share(base).catch(function () { });
                break;
        }
    };
    function openWin(u) { window.open(u, '_blank', 'noopener,width=640,height=560'); }
    function copyText(t) {
        (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { TD.toast('Link copied'); }, function () {
            var ta = document.createElement('textarea'); ta.value = t; document.body.appendChild(ta); ta.select();
            try { document.execCommand('copy'); TD.toast('Link copied'); } catch (e) { prompt('Copy this link', t); }
            ta.remove();
        });
    }
    function saveBlob(blob, name) {
        var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
        document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
    }
    TD.saveBlob = saveBlob;

    var logoImg = null;
    function loadLogo() {
        if (logoImg) return logoImg;
        logoImg = new Promise(function (res) { var i = new Image(); i.onload = function () { res(i); }; i.onerror = function () { res(null); }; i.src = BASE + 'assets/images/pts-logo.png'; });
        return logoImg;
    }
    /** Branded PNG: title, period, chart, source line and PBS logo. */
    Panel.prototype.png = function () {
        var me = this, c = TD.colors(), ratio = 2;
        var url = this.ec.getDataURL({ type: 'png', pixelRatio: ratio, backgroundColor: c.surface });
        return Promise.all([loadImg(url), loadLogo()]).then(function (imgs) {
            var chartImg = imgs[0], logo = imgs[1];
            var pad = 28 * ratio, headH = 78 * ratio, footH = 40 * ratio;
            var W = chartImg.width + pad * 2, H = chartImg.height + headH + footH;
            var cv = document.createElement('canvas'); cv.width = W; cv.height = H;
            var g = cv.getContext('2d');
            var font = getComputedStyle(document.body).fontFamily;
            g.fillStyle = c.surface; g.fillRect(0, 0, W, H);
            g.fillStyle = TD.css('brand'); g.fillRect(0, 0, W, 5 * ratio);
            g.fillStyle = c.ink; g.font = '700 ' + (20 * ratio) + 'px ' + font; g.textBaseline = 'top';
            g.fillText(me.titleText, pad, 20 * ratio, W - pad * 2 - 200 * ratio);
            g.fillStyle = c.ink2; g.font = (13 * ratio) + 'px ' + font;
            var sub = (me.subText || '').replace(/<[^>]+>/g, '');
            g.fillText(sub || (TD.period ? TD.period.label : ''), pad, 48 * ratio, W - pad * 2 - 200 * ratio);
            if (logo) { var lh = 44 * ratio, lw = logo.width * lh / logo.height; if (TD.isDark()) { g.fillStyle = '#fff'; g.fillRect(W - pad - lw - 6, 14 * ratio - 4, lw + 12, lh + 8); } g.drawImage(logo, W - pad - lw, 14 * ratio, lw, lh); }
            g.drawImage(chartImg, pad, headH);
            g.fillStyle = c.muted; g.font = (11.5 * ratio) + 'px ' + font;
            g.fillText('Source: Pakistan Bureau of Statistics (PBS), Pakistan Trade Statistics \u00b7 ' + location.host, pad, H - footH + 12 * ratio);
            return new Promise(function (res) { cv.toBlob(res, 'image/png'); });
        });
    };
    function loadImg(src) { return new Promise(function (res, rej) { var i = new Image(); i.onload = function () { res(i); }; i.onerror = rej; i.src = src; }); }

    function cellText(v) { return v == null ? '' : (typeof v === 'number' ? String(Math.round(v * 1e6) / 1e6) : String(v).replace(/<[^>]+>/g, '')); }
    function spreadsheetText(v) { var s = cellText(v); return /^[\s]*[=+\-@]/.test(s) ? "'" + s : s; }
    Panel.prototype.csv = function () {
        if (!this.data) return TD.toast('No data to download');
        var d = this.data, lines = [];
        lines.push('"' + this.titleText.replace(/"/g, '""') + ' \u2014 ' + (TD.period ? TD.period.label : '') + ' \u2014 ' + TD.state.cur + '"');
        lines.push(d.columns.map(function (c) { return '"' + String(c.label || c).replace(/"/g, '""') + '"'; }).join(','));
        d.rows.forEach(function (r) { lines.push(r.map(function (v) { var s = spreadsheetText(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }).join(',')); });
        lines.push('"Source: Pakistan Bureau of Statistics (PBS), Pakistan Trade Statistics"');
        saveBlob(new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }), this.fileName() + '.csv');
    };
    Panel.prototype.xlsx = function () {
        if (!this.data) return TD.toast('No data to download');
        var me = this, d = this.data;
        TD.toast('Preparing Excel file\u2026');
        fetch(BASE + 'api/xlsx', {
            method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-Request-Verification-Token': csrfToken() },
            body: JSON.stringify({
                title: this.titleText,
                subtitle: (TD.period ? TD.period.label + ' \u00b7 ' : '') + 'Values in ' + TD.state.cur + ' (units, not scaled)',
                columns: d.columns.map(function (c) { return String(c.label || c); }),
                rows: d.rows.map(function (r) { return r.map(function (v) { return typeof v === 'number' ? v : cellText(v); }); })
            })
        }).then(function (r) { if (r.ok) return r.blob(); return r.text().then(function (t) { var j = {}; try { j = JSON.parse(t); } catch (x) { } throw new Error(j.error || ('HTTP ' + r.status)); }); })
          .then(function (b) { saveBlob(b, me.fileName() + '.xlsx'); })
          .catch(function (e) { TD.accessDialog(e.message); });
    };
    TD.Panel = Panel;
    TD.panel = function (target, o) { return new Panel(target, o); };

    // ---------------------------------------------------------------- DataTable
    /**
     * Sortable, searchable, paginated table.
     * columns: [{key, label, num, fmt(v,row)->html, sortVal(row), cls, bar: color}]
     */
    TD.dataTable = function (host, o) {
        var cols = o.columns, all = o.rows || [], view = all, page = 0, size = o.pageSize || 25;
        var sortKey = o.sortKey != null ? o.sortKey : null, dir = o.sortDir || -1, term = '';
        host.innerHTML = (o.search ? '<div class="table-tools"><input type="search" placeholder="Search\u2026" aria-label="Search table"><span class="muted cnt"></span></div>' : '') +
            '<div style="overflow:auto"><table class="dt"><thead><tr></tr></thead><tbody></tbody></table></div><div class="pager"></div>';
        var thead = TD.$('thead tr', host), tbody = TD.$('tbody', host), pager = TD.$('.pager', host), input = TD.$('input[type=search]', host);
        function val(r, c) { return Array.isArray(r) ? r[c.key] : r[c.key]; }
        function sv(r, c) { return c.sortVal ? c.sortVal(r) : val(r, c); }
        var maxBar = {};
        cols.forEach(function (c) { if (c.bar) maxBar[c.key] = Math.max.apply(null, all.map(function (r) { return Math.abs(+sv(r, c)) || 0; }).concat([1])); });
        thead.innerHTML = cols.map(function (c, i) {
            return '<th data-i="' + i + '" class="' + (c.num ? 'num' : '') + '" scope="col" aria-sort="none">' + TD.esc(c.label) + ' <span class="arr"></span></th>';
        }).join('');
        function apply() {
            var t = term.toLowerCase();
            view = !t ? all : all.filter(function (r) { return cols.some(function (c) { var v = val(r, c); return v != null && String(v).toLowerCase().indexOf(t) >= 0; }); });
            if (sortKey != null) {
                var c = cols[sortKey];
                view = view.slice().sort(function (a, b) {
                    var x = sv(a, c), y = sv(b, c);
                    if (x == null) return 1; if (y == null) return -1;
                    return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) * dir;
                });
            }
            TD.$$('th', thead).forEach(function (th, i) {
                th.querySelector('.arr').textContent = i === sortKey ? (dir > 0 ? '\u25b2' : '\u25bc') : '';
                th.setAttribute('aria-sort', i === sortKey ? (dir > 0 ? 'ascending' : 'descending') : 'none');
            });
            render();
        }
        function render() {
            var pages = Math.max(1, Math.ceil(view.length / size)); if (page >= pages) page = pages - 1;
            var slice = view.slice(page * size, page * size + size);
            tbody.innerHTML = slice.map(function (r, ri) {
                return '<tr' + (o.onRowClick ? ' class="clickable" tabindex="0"' : '') + ' data-r="' + (page * size + ri) + '">' + cols.map(function (c) {
                    var v = val(r, c), html = c.fmt ? c.fmt(v, r) : TD.esc(v == null ? '' : v);
                    if (c.bar) {
                        var w = Math.round(Math.abs(+sv(r, c) || 0) / maxBar[c.key] * 100);
                        return '<td class="num bar-cell ' + (c.cls || '') + '"><span class="b" style="width:calc(' + w + '% - 20px);max-width:calc(100% - 20px);background:' + c.bar + ';opacity:.18"></span><span class="v">' + html + '</span></td>';
                    }
                    return '<td class="' + (c.num ? 'num ' : '') + (c.cls || '') + '">' + html + '</td>';
                }).join('') + '</tr>';
            }).join('') || '<tr><td colspan="' + cols.length + '" class="muted" style="text-align:center;padding:24px">No matching rows</td></tr>';
            var cnt = TD.$('.cnt', host); if (cnt) cnt.textContent = view.length + ' rows';
            pager.style.display = view.length > size ? '' : 'none';
            pager.innerHTML = '<button type="button" data-p="-1"' + (page === 0 ? ' disabled' : '') + '>\u2039 Prev</button><span>Page ' + (page + 1) + ' of ' + pages + '</span><button type="button" data-p="1"' + (page >= pages - 1 ? ' disabled' : '') + '>Next \u203a</button>';
        }
        thead.addEventListener('click', function (e) {
            var th = e.target.closest('th'); if (!th) return;
            var i = +th.getAttribute('data-i'); if (sortKey === i) dir = -dir; else { sortKey = i; dir = cols[i].num ? -1 : 1; }
            page = 0; apply();
        });
        pager.addEventListener('click', function (e) { var b = e.target.closest('button[data-p]'); if (!b) return; page += +b.getAttribute('data-p'); render(); });
        if (input) input.addEventListener('input', TD.debounce(function () { term = input.value.trim(); page = 0; apply(); }, 150));
        if (o.onRowClick) {
            var go = function (e) { var tr = e.target.closest('tr[data-r]'); if (tr && !e.target.closest('a')) o.onRowClick(view[+tr.getAttribute('data-r')]); };
            tbody.addEventListener('click', go);
            tbody.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(e); });
        }
        apply();
        return { rows: function () { return view; } };
    };

    // ---------------------------------------------------------------- world map
    var worldPromise = null;
    TD.worldViewNote = 'Pakistan view: Kashmir is shown within Pakistan without an internal border. Trade statistics retain their recorded country attribution. <a href="' + BASE + 'assets/data/world-kashmir.geojson" target="_blank" rel="noopener">Boundary sources</a>.';
    TD.isWorldMap = function (option) {
        var series = Array.isArray(option.series) ? option.series : option.series ? [option.series] : [];
        var geos = Array.isArray(option.geo) ? option.geo : option.geo ? [option.geo] : [];
        return series.some(function (s) { return s.type === 'map' && s.map === 'world'; }) || geos.some(function (g) { return g.map === 'world'; });
    };
    // One presentation for every world map, including geo-based neighbour maps.
    // Kashmir remains a separate data feature so India's values never appear over it, but is
    // painted over Pakistan's outline with no stroke so it reads as one continuous map area.
    TD.applyWorldView = function (option) {
        if (!TD.isWorldMap(option)) return option;
        var green = '#01411c';
        function region(name, joined) {
            var style = { areaColor: green, borderColor: joined ? green : '#fff', borderWidth: joined ? 0 : .7, borderType: 'solid' };
            return { name: name, value: null, itemStyle: style, label: { show: false }, emphasis: { label: { show: false }, itemStyle: style } };
        }
        var home = [region('586', false), region('PK-KASHMIR', true)];
        (Array.isArray(option.series) ? option.series : option.series ? [option.series] : []).forEach(function (series) {
            if (series.type === 'map' && series.map === 'world') {
                series.data = (series.data || []).filter(function (d) { return d.name !== '586' && d.name !== 'PK-KASHMIR'; }).concat(home);
            }
        });
        (Array.isArray(option.geo) ? option.geo : option.geo ? [option.geo] : []).forEach(function (geo) {
            if (geo.map === 'world') {
                geo.regions = (geo.regions || []).filter(function (r) { return r.name !== '586' && r.name !== 'PK-KASHMIR'; }).concat(home);
                geo.silent = false;
            }
        });
        option.tooltip = option.tooltip || {};
        var original = option.tooltip.formatter;
        option.tooltip.formatter = function (q) {
            if (q.name === 'PK-KASHMIR') return TD.tipHead('Pakistan') + '<div>Kashmir is displayed within Pakistan on this map. No separate trade value is assigned to the area.</div>';
            if (q.name === '586') return TD.tipHead('Pakistan') + '<div>Includes Pakistan-administered Kashmir in the base map.</div>';
            return typeof original === 'function' ? original(q) : '';
        };
        return option;
    };

    /** Registers 'world' with features named by ISO-3166 numeric code (joins to CountryMap.ISO). */
    TD.loadWorld = function () {
        if (worldPromise) return worldPromise;
        worldPromise = new Promise(function (res, rej) {
            function go() {
                Promise.all(['countries-50m.json', 'world-kashmir.geojson'].map(function (file) {
                    return fetch(BASE + 'assets/data/' + file).then(function (r) { if (!r.ok) throw new Error('Could not load map boundaries: ' + file); return r.json(); });
                })).then(function (maps) {
                    var topo = maps[0], patch = maps[1], replacements = {};
                    patch.features.forEach(function (f) { replacements[f.id] = f; });
                    var fc = topojson.feature(topo, topo.objects.countries);
                    fc.features = fc.features.filter(function (f) { return patch.metadata.removeLabels.indexOf(f.properties.name) < 0; })
                        .map(function (f) { return replacements[f.id] || f; });
                    fc.features.push(replacements['PK-KASHMIR']);
                    fc.features = fc.features.filter(function (f) { return f.id !== '010'; });
                    fc.features.forEach(function (f, i) { f.properties = { name: f.id || ('na' + i), label: f.properties.label || f.properties.name }; fixAntimeridian(f.geometry); });
                    echarts.registerMap('world', fc);
                    res(fc);
                }).catch(rej);
            }
            if (window.topojson) go();
            else { var s = document.createElement('script'); s.src = BASE + 'assets/vendor/topojson/topojson-client.min.js'; s.onload = go; s.onerror = rej; document.head.appendChild(s); }
        });
        return worldPromise;
    };
    // Rings crossing the 180th meridian (Russia, Fiji, Aleutians) would draw a stripe across a planar map:
    // shift their western-hemisphere points east by 360 degrees.
    function fixAntimeridian(g) {
        if (!g) return;
        var polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
        polys.forEach(function (poly) {
            poly.forEach(function (ring) {
                var mn = 180, mx = -180;
                ring.forEach(function (pt) { if (pt[0] < mn) mn = pt[0]; if (pt[0] > mx) mx = pt[0]; });
                if (mx - mn > 180) ring.forEach(function (pt) { if (pt[0] < 0) pt[0] += 360; });
            });
        });
    }
    /** Quantile class breaks (<= 7 classes) for a sequential choropleth. */
    TD.breaks = function (values, n) {
        var v = values.filter(function (x) { return x > 0; }).sort(function (a, b) { return a - b; });
        if (!v.length) return [];
        var out = [];
        for (var i = 1; i < n; i++) { var q = v[Math.min(v.length - 1, Math.floor(v.length * i / n))]; if (!out.length || q > out[out.length - 1]) out.push(q); }
        return out;
    };
    TD.niceRound = function (x) { if (x <= 0) return 0; var p = Math.pow(10, Math.floor(Math.log10(x))); var f = x / p; return (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * p; };

    // ---------------------------------------------------------------- filter bar
    function periodOptions(fy) {
        var o = [], isLatest = fy === P.fy(latest);
        o.push(['ytd', isLatest && P.m(latest) !== 6 ? 'Fiscal year to date (Jul\u2013' + MON[P.m(latest)] + ')' : 'Full fiscal year (Jul\u2013Jun)']);
        for (var q = 1; q <= 4; q++) {
            var start = q <= 2 ? fy * 100 + 7 + (q - 1) * 3 : (fy + 1) * 100 + 1 + (q - 3) * 3;
            if (start <= latest) o.push(['q' + q, 'Q' + q + ' (' + MON[P.m(start)] + '\u2013' + MON[P.m(P.add(start, 2))] + ')' + (P.add(start, 2) > latest ? ' \u2013 partial' : '')]);
        }
        TD.FMON.forEach(function (m) { var ym = (m >= 7 ? fy : fy + 1) * 100 + m; if (ym <= latest && ym >= earliest) o.push(['m' + m, MONTH[m] + ' ' + P.y(ym)]); });
        o.push(['custom', 'Custom range\u2026']);
        return o;
    }
    function ymInput(ym) { return P.y(ym) + '-' + String(P.m(ym)).padStart(2, '0'); }
    function fromInput(s) { var p = (s || '').split('-'); return p.length === 2 ? (+p[0]) * 100 + (+p[1]) : 0; }

    function buildFilterBar() {
        var host = TD.$('#filterbarInner'); if (!host || !META) return;
        var s = TD.state;
        host.innerHTML =
            '<div class="fgroup"><label for="fFy">Fiscal year</label><select id="fFy">' +
            META.fys.map(function (f) { return '<option value="' + f.fy + '">FY ' + f.label + '</option>'; }).join('') + '</select></div>' +
            '<div class="fgroup"><label for="fPer">Period</label><select id="fPer"></select></div>' +
            '<div class="fgroup f-custom"><label for="fFrom">From</label><input type="month" id="fFrom"></div>' +
            '<div class="fgroup f-custom"><label for="fTo">To</label><input type="month" id="fTo"></div>' +
            '<div class="fgroup"><label>Currency</label><div class="seg" id="fCur" role="group" aria-label="Currency">' +
            ['USD', 'PKR'].map(function (c) { return '<button type="button" data-c="' + c + '" title="' + { USD: 'US dollars', PKR: 'Pakistani rupees' }[c] + '">' + { USD: 'US$', PKR: 'PKR' }[c] + '</button>'; }).join('') +
            '</div></div>' +
            '<div class="period-note" id="periodNote" aria-live="polite"></div>';
        var fFy = TD.$('#fFy'), fPer = TD.$('#fPer'), fFrom = TD.$('#fFrom'), fTo = TD.$('#fTo');
        if (!META.fys.some(function (f) { return f.fy === s.fy; })) s.fy = P.fy(latest);
        fFy.value = s.fy;
        function fillPer() {
            var opts = periodOptions(+fFy.value);
            fPer.innerHTML = opts.map(function (o) { return '<option value="' + o[0] + '">' + o[1] + '</option>'; }).join('');
            if (!opts.some(function (o) { return o[0] === s.p; })) s.p = 'ytd';
            fPer.value = s.p;
        }
        function showCustom() {
            var on = s.p === 'custom';
            TD.$$('.f-custom', host).forEach(function (e) { e.style.display = on ? '' : 'none'; });
            fFrom.min = fTo.min = ymInput(earliest); fFrom.max = fTo.max = ymInput(latest);
            if (on) { if (!s.from) s.from = TD.period ? TD.period.from : s.fy * 100 + 7; if (!s.to) s.to = TD.period ? TD.period.to : latest; fFrom.value = ymInput(s.from); fTo.value = ymInput(s.to); }
        }
        function curBtns() { TD.$$('#fCur button').forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-c') === s.cur); b.setAttribute('aria-pressed', b.getAttribute('data-c') === s.cur); }); }
        fillPer(); showCustom(); curBtns();
        fFy.addEventListener('change', function () { s.fy = +fFy.value; fillPer(); showCustom(); writeState(); TD.refresh(); });
        fPer.addEventListener('change', function () { s.p = fPer.value; showCustom(); writeState(); TD.refresh(); });
        [fFrom, fTo].forEach(function (inp) {
            inp.addEventListener('change', function () { var a = fromInput(fFrom.value), b = fromInput(fTo.value); if (a && b) { s.from = a; s.to = b; writeState(); TD.refresh(); } });
        });
        TD.$('#fCur').addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; s.cur = b.getAttribute('data-c'); curBtns(); writeState(); TD.refresh(); });
    }
    function updateFilterNote() {
        var n = TD.$('#periodNote'); if (!n || !TD.period) return;
        var p = TD.period;
        n.innerHTML = '<b>' + TD.esc(p.range) + '</b> \u00b7 ' + p.months + (p.months === 1 ? ' month' : ' months');
        n.title = (p.hasPrev ? 'Compared with ' + p.prevRange + ' \u00b7 ' : '') + 'values in ' + TD.state.cur;
        var fc = TD.$('#footCoverage');
        if (fc) fc.textContent = ' Data available ' + P.mon(earliest) + ' \u2013 ' + P.mon(latest) + '.';
    }
    /** Warn when the selected currency has no values for part of the period (only PKR covers every month). */
    TD.valueNotice = function (host, from) {
        if (!host) return;
        if (TD.state.cur !== 'PKR' && from < TD.valueStart()) {
            host.innerHTML = '<div class="notice"><i class="bi bi-info-circle"></i>' + (TD.state.cur === 'SDR' ? 'SDR' : 'US dollar') +
                ' values are recorded from ' + TD.MONTH[P.m(TD.valueStart())] + ' ' + P.y(TD.valueStart()) + '. ' +
                'For earlier periods switch the currency to <a href="#" data-cur="PKR">PKR</a>.</div>';
            var a = host.querySelector('[data-cur]');
            a.addEventListener('click', function (e) { e.preventDefault(); TD.state.cur = 'PKR'; writeState(); buildFilterBar(); TD.refresh(); });
        } else host.innerHTML = '';
    };

    // ---------------------------------------------------------------- search box (countries + HS)
    TD.searchBox = function (input, onPick) {
        var box = document.createElement('div'); box.className = 'suggest'; input.parentNode.appendChild(box);
        var items = [], sel = -1;
        function draw() {
            box.innerHTML = items.map(function (it, i) {
                return '<a href="#" data-i="' + i + '" class="' + (i === sel ? 'sel' : '') + '">' +
                    (it.type === 'country' ? TD.flag(it.i2) + '<span>' + TD.esc(it.n) + '</span><span class="muted" style="margin-left:auto">Country</span>'
                        : '<span class="code">HS ' + TD.esc(it.id) + '</span><span>' + TD.esc(it.n) + '</span>') + '</a>';
            }).join('');
            box.classList.toggle('open', items.length > 0);
        }
        var run = TD.debounce(function () {
            var q = input.value.trim(); if (q.length < 2) { items = []; draw(); return; }
            TD.get('api/search?q=' + encodeURIComponent(q)).then(function (r) { items = r; sel = -1; draw(); });
        }, 180);
        input.addEventListener('input', run);
        input.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowDown') { sel = Math.min(items.length - 1, sel + 1); draw(); e.preventDefault(); }
            else if (e.key === 'ArrowUp') { sel = Math.max(0, sel - 1); draw(); e.preventDefault(); }
            else if (e.key === 'Enter' && items[sel >= 0 ? sel : 0]) { onPick(items[sel >= 0 ? sel : 0]); box.classList.remove('open'); e.preventDefault(); }
            else if (e.key === 'Escape') box.classList.remove('open');
        });
        box.addEventListener('mousedown', function (e) { var a = e.target.closest('a[data-i]'); if (a) { e.preventDefault(); onPick(items[+a.getAttribute('data-i')]); box.classList.remove('open'); } });
        input.addEventListener('blur', function () { setTimeout(function () { box.classList.remove('open'); }, 150); });
    };
    TD.goPick = function (it) { location.href = it.type === 'country' ? TD.link.country(it.id) : TD.link.product(it.id); };

    // ---------------------------------------------------------------- theme toggle
    var themeInitialized = false;
    function initTheme() {
        if (themeInitialized) return;
        var btn = TD.$('#themeBtn'); if (!btn) return;
        themeInitialized = true;
        btn.addEventListener('click', function () {
            var next = TD.isDark() ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next); store('td-theme', next);
            TD.refresh();      // charts re-read colour tokens
        });
        if (window.matchMedia) window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () { if (!document.documentElement.getAttribute('data-theme')) TD.refresh(); });
    }

    // ---------------------------------------------------------------- tile decoration
    // Each stat tile gets an icon chip and an accent wash. A tile showing a data series
    // (it has a .t-key swatch) takes that series colour; others take a colour by topic.
    var TILE_TOPICS = [            // specific topics first, generic export/import last
        [/product/i, 'bi-box-seam', '#0b7d6e'],
        [/market|source|importance/i, 'bi-globe2', '#0b6e78'],
        [/concentration/i, 'bi-pie-chart', '#a2275f'],
        [/unit value/i, 'bi-tag', '#5b2d8e'],
        [/total trade/i, 'bi-bar-chart-line', '#0b7d6e'],
        [/sea port/i, 'bi-water', '#1d6fb8'],
        [/air/i, 'bi-airplane', '#6c4fd0'],
        [/afghan/i, 'bi-truck', '#a8431b'],
        [/land border/i, 'bi-signpost-split', '#b8860b'],
        [/deficit|surplus|balance|net trade/i, 'bi-arrow-left-right', null],
        [/re-?export|export/i, 'bi-box-arrow-up-right', null],
        [/re-?import|import/i, 'bi-box-arrow-in-down-left', null]
    ];
    function decorateTile(t) {
        var label = t.querySelector('.t-label'); if (!label) return;
        var key = t.querySelector('.t-key'), text = label.textContent;
        var topic = TILE_TOPICS.filter(function (x) { return x[0].test(text); })[0] || [null, 'bi-graph-up', null];
        var color = key && key.style.background ? key.style.background : topic[2];
        if (color) t.style.setProperty('--tc', color);
        var ic = t.querySelector('.t-icon');
        if (!ic) { ic = document.createElement('div'); ic.className = 't-icon'; ic.setAttribute('aria-hidden', 'true'); t.appendChild(ic); }
        if (ic.getAttribute('data-i') !== topic[1]) { ic.innerHTML = '<i class="bi ' + topic[1] + '"></i>'; ic.setAttribute('data-i', topic[1]); }
        var wm = t.querySelector('.t-wm');
        if (!wm) { wm = document.createElement('i'); wm.setAttribute('aria-hidden', 'true'); t.insertBefore(wm, t.firstChild); }
        if (wm.className !== 'bi ' + topic[1] + ' t-wm') wm.className = 'bi ' + topic[1] + ' t-wm';
    }
    if (window.MutationObserver) {
        new MutationObserver(function (muts) {
            muts.forEach(function (m) {
                var t = m.target.closest ? m.target.closest('.tile') : null;
                if (t && !(m.addedNodes.length === 1 && /t-icon|t-wm/.test(m.addedNodes[0].className || ''))) decorateTile(t);
            });
        }).observe(document.documentElement, { childList: true, subtree: true });
    }

    // ---------------------------------------------------------------- hero art
    // Each page's hero band gets a large frosted icon (and a smaller companion) plus an icon chip in the title.
    var HERO = {
        Index: ['bi-globe-asia-australia', 'bi-graph-up-arrow'], Exports: ['bi-box-arrow-up-right', 'bi-truck'],
        Imports: ['bi-box-arrow-in-down-left', 'bi-cart3'], ReExports: ['bi-arrow-repeat', 'bi-box-arrow-up-right'], ReImports: ['bi-arrow-return-left', 'bi-box-arrow-in-down-left'], Partners: ['bi-globe2', 'bi-geo-alt'], Ranking: ['bi-trophy', 'bi-arrow-left-right'], Country: ['bi-flag', 'bi-arrow-left-right'],
        Product: ['bi-box-seam', 'bi-upc-scan'], Ports: ['bi-water', 'bi-airplane'], Insights: ['bi-lightbulb', 'bi-stars'], TradeDeficit: ['bi-graph-down-arrow', 'bi-bar-chart-steps'],
        Explorer: ['bi-table', 'bi-funnel'], About: ['bi-journal-text', 'bi-patch-check'], Login: ['bi-shield-lock', 'bi-key'],
        DataImport: ['bi-cloud-arrow-up', 'bi-file-earmark-spreadsheet'], China: ['bi-flag', 'bi-arrow-left-right'], USA: ['bi-flag', 'bi-arrow-left-right'], India: ['bi-signpost-2', 'bi-arrow-left-right'], Afghanistan: ['bi-signpost-2', 'bi-truck'], Iran: ['bi-fuel-pump', 'bi-signpost-2'], UAE: ['bi-buildings', 'bi-droplet'], SaudiArabia: ['bi-droplet', 'bi-basket'], Turkey: ['bi-flag', 'bi-scissors'], UK: ['bi-flag', 'bi-scissors'], Energy: ['bi-fuel-pump', 'bi-fire'], Continent: ['bi-globe-europe-africa', 'bi-globe-americas'], Groupings: ['bi-diagram-2', 'bi-people'], Neighbours: ['bi-signpost-split', 'bi-geo-alt'], Governments: ['bi-bank', 'bi-calendar-range'], Food: ['bi-basket', 'bi-flower1'], Pulses: ['bi-circle-fill', 'bi-basket2'], Rice: ['bi-flower1', 'bi-box-arrow-up-right'], EdibleOil: ['bi-droplet-half', 'bi-box-arrow-in-down-left'], Tea: ['bi-cup-hot', 'bi-box-arrow-in-down-left'], Textiles: ['bi-scissors', 'bi-layers'], Machinery: ['bi-gear-wide-connected', 'bi-cpu'], Transport: ['bi-truck', 'bi-airplane'], Fertilizer: ['bi-flower3', 'bi-droplet'], Pharmaceutical: ['bi-capsule', 'bi-heart-pulse'], PreciousMetals: ['bi-gem', 'bi-coin'], SportsGoods: ['bi-dribbble', 'bi-trophy'], Wheat: ['bi-bar-chart-line', 'bi-arrow-repeat'], Sugar: ['bi-bar-chart-line', 'bi-arrow-repeat'], WheatSugar: ['bi-basket', 'bi-arrow-repeat'],
        Prices: ['bi-tags', 'bi-graph-up-arrow'], EndUse: ['bi-diagram-3', 'bi-gear-wide-connected'], Bulletin: ['bi-newspaper', 'bi-calendar3'], Outlook: ['bi-bullseye', 'bi-calendar-range'], Anomalies: ['bi-exclamation-diamond', 'bi-search']
    };
    // Hero photographs (Unsplash License; credited on the image and on the About page).
    var PHOTO = {
        Index: ['exports-banner.jpg', null, null, null, 'exports-banner-sm.jpg'],
        // Own banner artwork (no credit line); a 900px version is used on small screens.
        Exports: ['exports-banner.jpg', null, null, null, 'exports-banner-sm.jpg'],
        Imports: ['imports-banner.jpg', null, null, null, 'imports-banner-sm.jpg'],
        China: ['pak-china.jpg', null, null, null, 'pak-china-sm.jpg'],
        USA: ['pak-usa.jpg', null, null, null, 'pak-usa-sm.jpg'],
        India: ['pak-india.jpg', null, null, null, 'pak-india-sm.jpg'],
        Afghanistan: ['pak-afghanistan.jpg', null, null, null, 'pak-afghanistan-sm.jpg'],
        Iran: ['pak-iran.jpg', null, null, null, 'pak-iran-sm.jpg'],
        UAE: ['pak-uae.jpg', null, null, null, 'pak-uae-sm.jpg'],
        SaudiArabia: ['pak-ksa.jpg', null, null, null, 'pak-ksa-sm.jpg'],
        Turkey: ['pak-turkey.jpg', null, null, null, 'pak-turkey-sm.jpg'],
        UK: ['pak-uk.jpg', null, null, null, 'pak-uk-sm.jpg'],
        Energy: ['energy.jpg', null, null, null, 'energy-sm.jpg'],
        Food: ['food.jpg', null, null, null, 'food-sm.jpg'],
        Textiles: ['textile.jpg', null, null, null, 'textile-sm.jpg'],
        Partners: ['flag-sea.jpg', 'Pakistan flag at sea', 'Zain Abid', 'https://unsplash.com/photos/_Ubo9AwAHjU'],
        Ports: ['ports.jpg', null, null, null, 'ports-sm.jpg']
    };
    TD.PHOTOS = PHOTO;
    (function decorateHero() {
        var head = document.querySelector('.page-head'), page = document.body.getAttribute('data-page');
        if (!head || !HERO[page]) return;
        var ph = PHOTO[page];
        if (ph) {
            head.classList.add('has-photo');
            head.style.setProperty('--hero-img', 'url("' + BASE + 'assets/images/hero/' + ph[0] + '")');
            if (ph[4]) {
                head.classList.add('has-banner');
                head.style.setProperty('--hero-img-sm', 'url("' + BASE + 'assets/images/hero/' + ph[4] + '")');
            }
            if (ph[3]) head.insertAdjacentHTML('beforeend', '<a class="hero-credit" href="' + ph[3] + '" target="_blank" rel="noopener"><i class="bi bi-camera"></i> ' +
                TD.esc(ph[1]) + ' \u00b7 ' + TD.esc(ph[2]) + ' / Unsplash</a>');
        }
        else head.insertAdjacentHTML('afterbegin', '<i class="bi ' + HERO[page][0] + ' hero-icon" aria-hidden="true"></i><i class="bi ' + HERO[page][1] + ' hero-icon alt" aria-hidden="true"></i>');
        var h1 = head.querySelector('h1');
        if (h1 && !h1.querySelector('i, .fi, img')) h1.insertAdjacentHTML('afterbegin', '<i class="bi ' + HERO[page][0] + '" aria-hidden="true"></i>');
    })();

    // ---------------------------------------------------------------- nested menus (click / keyboard; hover is CSS)
    (function navMenus() {
        var subs = [].slice.call(document.querySelectorAll('.site-nav .has-sub'));
        function close(except) { subs.forEach(function (li) { if (li !== except) { li.classList.remove('open'); li.querySelector('.nav-trigger').setAttribute('aria-expanded', 'false'); } }); }
        subs.forEach(function (li) {
            li.querySelector('.nav-trigger').addEventListener('click', function () {
                var open = !li.classList.contains('open'); close(li);
                li.classList.toggle('open', open); this.setAttribute('aria-expanded', open ? 'true' : 'false');
            });
        });
        document.addEventListener('click', function (e) { if (!e.target.closest('.has-sub')) close(); });
        document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { close(); if (document.activeElement && document.activeElement.closest('.has-sub')) document.activeElement.blur(); } });

        var nested = [].slice.call(document.querySelectorAll('.site-nav .has-nested'));
        nested.forEach(function (li) {
            var trigger = li.querySelector('.nested-trigger');
            trigger.addEventListener('click', function (e) {
                e.stopPropagation();
                var open = !li.classList.contains('open');
                nested.forEach(function (other) {
                    if (other !== li) { other.classList.remove('open'); other.querySelector('.nested-trigger').setAttribute('aria-expanded', 'false'); }
                });
                li.classList.toggle('open', open);
                trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
            });
        });
    })();

    /**
     * When a page opens with a hero, the filter bar floats over the top of it (see body.fb-over in trade.css).
     * --fb-h carries the bar's height so the hero can make room; the bar turns solid (.stuck) once the hero scrolls away.
     */
    function overlayFilterBar() {
        var fb = TD.$('#filterbar'), main = TD.$('#main'), hero = main && main.firstElementChild;
        if (!fb || !hero || !hero.classList.contains('page-head')) return;
        document.body.classList.add('fb-over');
        function size() { document.documentElement.style.setProperty('--fb-h', fb.offsetHeight + 'px'); }
        var queued = false;
        function stick() { queued = false; fb.classList.toggle('stuck', hero.getBoundingClientRect().bottom < fb.offsetHeight + 8); }
        size(); stick();
        if (window.ResizeObserver) new ResizeObserver(function () { size(); stick(); }).observe(fb); else window.addEventListener('resize', size);
        window.addEventListener('scroll', function () { if (!queued) { queued = true; requestAnimationFrame(stick); } }, { passive: true });
    }

    // Lightweight interaction audit. Search and server downloads are recorded by their endpoints;
    // this captures meaningful selector changes without logging typed text or form passwords.
    (function activityAudit() {
        function send(type, value) {
            try {
                var body = 'type=' + encodeURIComponent(type) + '&page=' + encodeURIComponent(document.body.getAttribute('data-page') || '') + '&value=' + encodeURIComponent(value || '');
                fetch(BASE + 'api/event', { method: 'POST', credentials: 'same-origin', keepalive: true, headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest', 'X-Request-Verification-Token': csrfToken() }, body: body }).catch(function () { });
            } catch (e) { }
        }
        document.addEventListener('change', function (e) {
            var el = e.target;
            if (!el || !el.matches('select, input[type="radio"], input[type="checkbox"]') || el.closest('.site-nav, .admin-tabs, form[action*="Users"], form[action*="Access"], form[action*="Traffic"]')) return;
            send('Filter', (el.id || el.name || 'control') + '=' + String(el.value || el.checked).slice(0, 180));
        });
        document.addEventListener('click', function (e) {
            var target = e.target.closest('[data-action="png"],[data-action="csv"],[data-action="xlsx"],[data-action="share"]');
            if (!target) return;
            send(target.getAttribute('data-action') === 'share' ? 'Share' : 'ClientDownload', target.getAttribute('data-action'));
        });
    })();

    // ---------------------------------------------------------------- boot
    TD.ready = function (fn) {
        if (!META) {
            var m = TD.$('#main'); if (m) m.insertAdjacentHTML('afterbegin', '<div class="notice"><i class="bi bi-exclamation-triangle"></i>The trade database is not reachable at the moment. Please try again shortly.</div>');
            return;
        }
        resolvePeriod();
        buildFilterBar();
        updateFilterNote();
        overlayFilterBar();
        initTheme();
        // Charts draw text on canvas: wait (briefly) for the web font so labels use it.
        var fontsReady = document.fonts && document.fonts.load ? document.fonts.load('600 14px Inter') : Promise.resolve();
        Promise.race([fontsReady, new Promise(function (r) { setTimeout(r, 1200); })]).then(function () { fn(TD.period); }, function () { fn(TD.period); });
        // Scroll to a shared panel anchor once content exists.
        if (location.hash.length > 1) setTimeout(function () { var t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 900);
    };
})();

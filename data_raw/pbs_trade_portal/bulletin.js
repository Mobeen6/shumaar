/* Monthly trade bulletin: an automatically written, printable summary of one month (default: the latest). */
(function () {
    'use strict';
    var TD = window.TD, P = TD.P, C = TD.c;

    TD.ready(function () {
        var sel = TD.$('#bMonth'), month = +TD.param('m', TD.latest);
        if (!(month >= TD.earliest && month <= TD.latest)) month = TD.latest;
        for (var i = 0, ym = TD.latest; i < 48 && ym >= TD.earliest; i++, ym = P.add(ym, -1))
            sel.insertAdjacentHTML('beforeend', '<option value="' + ym + '">' + P.mon(ym) + (i === 0 ? ' (latest)' : '') + '</option>');
        sel.value = month;
        sel.addEventListener('change', function () { month = +sel.value; TD.setParam('m', month === TD.latest ? null : month); render(); });
        TD.$('#bPrint').addEventListener('click', function () { window.print(); });
        TD.$('#bCopy').addEventListener('click', function () {
            var url = location.origin + location.pathname + '?m=' + month;
            (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(function () { TD.toast('Link copied'); }, function () { TD.toast(url); });
        });

        var pn = {
            trend: TD.panel('#pTrend', { title: 'Exports, imports and balance over the last two years', height: 330 }),
            topX: TD.panel('#pTopX', { title: 'Leading exports' }),
            topM: TD.panel('#pTopM', { title: 'Leading imports' }),
            mktX: TD.panel('#pMktX', { title: 'Leading export markets' }),
            mktM: TD.panel('#pMktM', { title: 'Leading import sources' }),
            rel: TD.panel('#pReleases', { title: 'Data release history', table: false })
        };

        function x(r, p) { return TD.v(r[(p ? 'p' : '') + 'x']); }
        function m(r, p) { return TD.v(r[(p ? 'p' : '') + 'm']); }
        function bn(v) { return TD.money(v); }
        function chg(cur, prev) { var g = TD.growth(cur, prev); return g == null ? '\u2013' : TD.pct(g); }
        function upDown(cur, prev, noun) {
            var g = TD.growth(cur, prev);
            if (g == null) return '';
            return (Math.abs(g) < 0.05 ? 'unchanged from ' : (g > 0 ? 'up ' : 'down ') + TD.fmt(Math.abs(g), 1) + '% from ') + noun;
        }

        function render() {
            // US$ values exist from TD.usdFrom (July 2003); earlier months are reported in rupees.
            TD.state.cur = month >= TD.usdFrom ? 'USD' : 'PKR';
            var fy = P.fy(month), fyFrom = fy * 100 + 7, prevM = P.add(month, -1), lyOk = month - 100 >= TD.earliest;
            var title = 'Pakistan\'s merchandise trade, ' + P.mon(month);
            document.title = title + ' | Pakistan Trade Statistics \u2013 PBS';
            TD.$('#bulletin').innerHTML = 'Loading\u2026';
            Object.keys(pn).forEach(function (k) { if (k !== 'rel') pn[k].loading(true); });
            Promise.all([
                TD.agg({ flow: 'B', from: month, to: month, by: 'total', cmp: 1 }),
                prevM >= TD.earliest ? TD.agg({ flow: 'B', from: prevM, to: prevM, by: 'total' }) : Promise.resolve(null),
                TD.agg({ flow: 'B', from: Math.max(fyFrom, TD.earliest), to: month, by: 'total', cmp: 1 }),
                TD.agg({ flow: 'B', from: Math.max(TD.valueStart(), P.add(month, -24)), to: month, by: 'month' }),
                TD.agg({ flow: 'X', from: month, to: month, by: 'hs2', cmp: 1 }),
                TD.agg({ flow: 'M', from: month, to: month, by: 'hs2', cmp: 1 }),
                TD.agg({ flow: 'X', from: month, to: month, by: 'country', cmp: 1 }),
                TD.agg({ flow: 'M', from: month, to: month, by: 'country', cmp: 1 }),
                TD.agg({ flow: 'M', from: Math.max(fyFrom, TD.earliest), to: month, by: 'enduse', cmp: 1 }).catch(function () { return null; })
            ]).then(function (r) {
                write(title, r, lyOk);
                drawTrend(r[3].rows);
                tops(pn.topX, r[4].rows, 'x', true); tops(pn.topM, r[5].rows, 'm', true);
                tops(pn.mktX, r[6].rows, 'x', false); tops(pn.mktM, r[7].rows, 'm', false);
                prices();
            }).catch(function (e) { TD.$('#bulletin').innerHTML = '<div class="error-box">Could not build the bulletin: ' + TD.esc(e.message || e) + '</div>'; });
        }

        function write(title, r, lyOk) {
            var t = r[0].total, mo = r[1] ? r[1].total : null, fy = r[2].total;
            var X = TD.v(t.x), M = TD.v(t.m), PX = TD.v(t.px), PM = TD.v(t.pm), B = X - M, PB = PX - PM;
            var MX = mo ? TD.v(mo.x) : null, MM = mo ? TD.v(mo.m) : null;
            var FX = TD.v(fy.x), FM = TD.v(fy.m), FPX = TD.v(fy.px), FPM = TD.v(fy.pm);
            var fyRange = P.range(Math.max(P.fy(month) * 100 + 7, TD.earliest), month), mon = P.mon(month), ly = P.mon(month - 100);
            var gap = function (a) { return a < 0 ? 'deficit of ' + bn(-a) : 'surplus of ' + bn(a); };

            var p1 = 'Exports were <b>' + bn(X) + '</b> in ' + mon + (PX ? ', ' + upDown(X, PX, ly) : '') + (MX ? ' and ' + upDown(X, MX, P.mon(P.add(month, -1))) : '') + '. ' +
                'Imports were <b>' + bn(M) + '</b>' + (PM ? ', ' + upDown(M, PM, ly) : '') + (MM ? ' and ' + upDown(M, MM, 'the previous month') : '') + '. ' +
                'The trade balance was a <b>' + gap(B) + '</b>' + (PX ? ', against a ' + gap(PB) + ' a year earlier' : '') + '.';
            var p2 = 'In the fiscal year to date (' + fyRange + '), exports totalled <b>' + bn(FX) + '</b>' + (FPX ? ' (' + chg(FX, FPX) + ')' : '') + ' and imports <b>' + bn(FM) + '</b>' + (FPM ? ' (' + chg(FM, FPM) + ')' : '') +
                ', a ' + gap(FX - FM) + (FPX ? ' compared with ' + bn(FPM - FPX) + ' in the same months last year' : '') + '. Exports paid for ' + TD.share(FX, FM) + ' of imports.';

            var points = [];
            var mov = function (rows, f, label) {
                var d = rows.map(function (q) { return { n: C.hsLabel(q, 40), k: q.k, d: TD.v(q[f]) - TD.v(q['p' + f]) }; }).filter(function (q) { return isFinite(q.d); }).sort(function (a, b) { return b.d - a.d; });
                if (!d.length || !lyOk) return;
                var up = d[0], down = d[d.length - 1];
                if (up.d > 0) points.push(label + ': the largest increase was in <b>' + TD.esc(up.n) + '</b> (+' + bn(up.d) + ')' + (down.d < 0 ? '; the largest fall in <b>' + TD.esc(down.n) + '</b> (\u2212' + bn(-down.d) + ').' : '.'));
            };
            mov(r[4].rows, 'x', 'Exports by product');
            mov(r[5].rows, 'm', 'Imports by product');
            var mk = r[6].rows.map(function (q) { return { n: q.n, d: TD.v(q.x) - TD.v(q.px), v: TD.v(q.x) }; }).sort(function (a, b) { return b.v - a.v; });
            if (mk.length) {
                var top = mk[0], moved = mk.slice().sort(function (a, b) { return Math.abs(b.d) - Math.abs(a.d); })[0];
                points.push('The largest export market was <b>' + TD.esc(top.n) + '</b> (' + bn(top.v) + ', ' + TD.share(top.v, X) + ' of exports)' +
                    (lyOk && moved ? '; exports to <b>' + TD.esc(moved.n) + '</b> changed most (' + (moved.d >= 0 ? '+' : '\u2212') + bn(Math.abs(moved.d)) + ').' : '.'));
            }
            var eu = r[8];
            if (eu && eu.rows) {
                var idx = TD.index(eu.rows), tot = TD.v(eu.total.m), ptot = TD.v(eu.total.pm), cap = idx.CAP, con = idx.CON, fuel = idx.FUEL;
                if (cap && tot) points.push('By end use, capital goods made up <b>' + TD.share(TD.v(cap.m), tot) + '</b> of fiscal-year-to-date imports' + (ptot ? ' (' + TD.share(TD.v(cap.pm), ptot) + ' a year earlier)' : '') +
                    (fuel ? ', fuels ' + TD.share(TD.v(fuel.m), tot) : '') + (con ? ' and consumer goods ' + TD.share(TD.v(con.m), tot) : '') + '.');
            }
            points.push('<span id="bPrices">Price and volume indices are being calculated\u2026</span>');

            var row = function (label, a, b, c, d, e, f, cls) {
                return '<tr' + (cls ? ' class="' + cls + '"' : '') + '><td>' + label + '</td><td>' + bn(a) + '</td><td>' + (lyOk ? bn(b) : '\u2013') + '</td><td>' + (lyOk ? chg(Math.abs(a), Math.abs(b)) : '\u2013') + '</td><td>' + (c == null ? '\u2013' : bn(c)) + '</td><td>' + bn(d) + '</td><td>' + (lyOk ? bn(e) : '\u2013') + '</td><td>' + (lyOk ? chg(Math.abs(d), Math.abs(e)) : '\u2013') + '</td></tr>';
            };
            var table = '<div style="overflow:auto"><table class="bulletin-table"><thead><tr><th></th><th>' + mon + '</th><th>' + ly + '</th><th>Change</th><th>' + (MX != null ? P.mon(P.add(month, -1)) : 'Previous month') + '</th><th>FY to date</th><th>Same months last year</th><th>Change</th></tr></thead><tbody>' +
                row('Exports', X, PX, MX, FX, FPX) + row('Imports', M, PM, MM, FM, FPM) + row('Trade balance', B, PB, MX == null ? null : MX - MM, FX - FM, FPX - FPM) + '</tbody></table></div>';

            TD.$('#bulletin').innerHTML =
                '<h2>' + TD.esc(title) + '</h2>' +
                '<div class="b-meta">Pakistan Bureau of Statistics \u00B7 compiled from customs records \u00B7 values in ' + (TD.state.cur === 'USD' ? 'US dollars' : 'Pakistani rupees') + ' \u00B7 ' +
                (month === TD.latest ? 'the latest month is provisional \u00B7 ' : '') + 'generated ' + new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }) + '</div>' +
                '<p>' + p1 + '</p><p>' + p2 + '</p>' + table +
                '<h3>Key points</h3><ul>' + points.map(function (q) { return '<li>' + q + '</li>'; }).join('') + '</ul>' +
                '<p class="muted" style="font-size:12.5px;margin-top:16px">Exports are free on board (FOB) and imports cost, insurance and freight (CIF), as recorded by Pakistan Customs. Figures may differ from the State Bank of Pakistan\'s balance-of-payments data, which follow payments rather than shipments. ' +
                'Full detail: <a href="' + TD.link.page('Index') + '">Trade Pulse</a> \u00B7 <a href="' + TD.link.page('Prices') + '">Prices &amp; terms of trade</a> \u00B7 <a href="' + TD.link.page('EndUse') + '">Imports by end use</a>.</p>';
        }

        function prices() {
            var host = function () { return TD.$('#bPrices'); };
            TD.get('api/prices').then(function (d) {
                var c = TD.ci(), mx = TD.index(d.x.monthly)[month], mm = TD.index(d.m.monthly)[month], h = host();
                if (!h) return;
                if (!mx || !mm || mx.pc[c] == null || mm.pc[c] == null) { h.parentNode.remove(); return; }
                var tot = ((1 + mx.pc[c] / 100) / (1 + mm.pc[c] / 100) - 1) * 100;
                h.innerHTML = 'On a year earlier, export prices changed by <b>' + TD.pct(mx.pc[c]) + '</b> and export volumes by <b>' + TD.pct(mx.qc[c]) + '</b>; import prices by <b>' + TD.pct(mm.pc[c]) +
                    '</b> and import volumes by <b>' + TD.pct(mm.qc[c]) + '</b>. The terms of trade ' + (tot >= 0 ? 'improved ' : 'worsened ') + TD.fmt(Math.abs(tot), 1) + '%.';
            }).catch(function () { var h = host(); if (h) h.parentNode.remove(); });
        }

        function drawTrend(rows) {
            var col = TD.colors(), cats = rows.map(function (r) { return P.monShort(+r.k); });
            pn.trend.chart({
                legend: { data: ['Exports', 'Imports', 'Balance'] }, grid: { left: 8, right: 16, top: 42, bottom: 8, containLabel: true },
                xAxis: { type: 'category', data: cats }, yAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney } }, tooltip: { trigger: 'axis', valueFormatter: TD.money },
                series: [{ name: 'Exports', type: 'bar', color: col.x, data: rows.map(function (r) { return x(r); }) },
                    { name: 'Imports', type: 'bar', color: col.m, data: rows.map(function (r) { return m(r); }) },
                    { name: 'Balance', type: 'line', color: col.b, lineStyle: { width: 3 }, symbolSize: 5, data: rows.map(function (r) { return x(r) - m(r); }) }]
            });
            pn.trend.setData([{ label: 'Month' }, { label: 'Exports', num: true, fmt: TD.money }, { label: 'Imports', num: true, fmt: TD.money }, { label: 'Balance', num: true, fmt: TD.money }], rows.map(function (r, i) { return [cats[i], x(r), m(r), x(r) - m(r)]; }));
        }

        function tops(panel, rows, f, product) {
            var col = TD.colors(), v = function (r) { return TD.v(r[f]); }, pv = function (r) { return TD.v(r['p' + f]); };
            rows = rows.slice().sort(function (a, b) { return v(b) - v(a); });
            panel.title(panel.titleText, P.mon(month) + ' \u00B7 change on ' + P.mon(month - 100));
            C.topBars(panel, {
                items: rows, value: v, prev: pv, n: 10, color: f === 'x' ? col.x : col.m, total: TD.sum(rows, v), valueName: f === 'x' ? 'Exports' : 'Imports',
                label: product ? function (r) { return C.hsLabel(r, 34); } : function (r) { return r.n; },
                full: function (r) { return r.n; }, code: product ? function (r) { return r.k; } : null,
                flag: product ? null : function (r) { return r.i2; },
                onClick: product ? null : function (r) { location.href = TD.link.country(r.k); }
            });
        }

        TD.get('api/releases').then(function (list) {
            if (!list || !list.length) { pn.rel.html('<div class="empty">No data loads are recorded on this server yet. Loads made through Data Import appear here with their date.</div>'); return; }
            var host = pn.rel.html('<div></div>').firstChild;
            TD.dataTable(host, { columns: [{ key: 'month', label: 'Data month' }, { key: 'flow', label: 'Flow' }, { key: 'at', label: 'Loaded' }, { key: 'replaced', label: 'Revision', fmt: function (v) { return v ? '<span class="badge-soft">Replaced earlier data</span>' : 'First load'; } }], rows: list, pageSize: 12 });
        }).catch(function () { pn.rel.html('<div class="empty">Release history is unavailable.</div>'); });

        render();
    });
})();

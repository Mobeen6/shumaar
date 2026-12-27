/* Exports / Imports page \u2013 Pakistan Bureau of Statistics \u00b7 Developer: Arsalan Bashir */
(function () {
    'use strict';
    var TD = window.TD, P = TD.P, C = TD.c;
    var F = window.PAGE_FLOW || 'x', IS_X = F === 'x' || F === 'rx', BASE = IS_X ? 'x' : 'm';
    var FA = { x: 'X', m: 'M', rx: 'RX', rm: 'RM' }[F] || 'X';
    var NAME = F === 'rx' ? 'Re-exports' : F === 'rm' ? 'Re-imports' : IS_X ? 'Exports' : 'Imports', name = NAME.toLowerCase();
    var PARTNER = IS_X ? 'markets' : 'sources';

    TD.ready(function () {
        var pn = {
            fy: TD.panel('#pFy', { title: 'Annual ' + name + ' by fiscal year', height: 320 }),
            season: TD.panel('#pSeason', { title: 'Monthly ' + name + ': last five fiscal years', height: 320 }),
            table: TD.panel('#pTable', { title: NAME + ' by HS 4-digit heading' }),
            tree: TD.panel('#pTree', { title: 'Structure by HS section and chapter', height: 400 }),
            markets: TD.panel('#pMarkets', { title: 'Top 15 ' + PARTNER, height: 470 }),
            cont: TD.panel('#pCont', { title: NAME + ' by continent', height: 470 }),
            map: TD.panel('#pMap', { title: NAME + ' on the world map', height: 460 }),
            paretoP: TD.panel('#pParetoP', { title: 'How concentrated are ' + name + ' by product?', height: 210 }),
            paretoC: TD.panel('#pParetoC', { title: 'How concentrated are ' + name + ' by ' + (IS_X ? 'market' : 'source') + '?', height: 210 })
        };
        var D = null;
        function render() {
            var p = TD.period, col = TD.colors();
            TD.valueNotice(TD.$('#valueNotice'), p.from);
            Object.keys(pn).forEach(function (k) { pn[k].loading(true); });
            var fy0 = TD.firstFy() * 100 + 7;
            var mon0 = Math.max((P.fy(p.to) - 9) * 100 + 7, TD.valueStart());
            Promise.all([
                TD.agg({ flow: FA, from: p.from, to: p.to, by: 'total', cmp: 1 }),
                TD.agg({ flow: FA, from: fy0, to: TD.latest, by: 'fy' }),
                TD.agg({ flow: FA, from: Math.min(mon0, p.to), to: p.to, by: 'month' }),
                TD.agg({ flow: FA, from: p.from, to: p.to, by: 'hs4', cmp: 1 }),
                TD.agg({ flow: FA, from: p.from, to: p.to, by: 'country', cmp: 1 }),
                TD.agg({ flow: FA, from: p.from, to: p.to, by: 'continent', cmp: 1 })
            ]).then(function (r) {
                D = { tot: r[0].total, fy: r[1].rows, mon: r[2].rows, hs4: r[3].rows, cty: r[4].rows, cont: r[5].rows };
                draw();
            }).catch(function (e) { Object.keys(pn).forEach(function (k) { pn[k].error(e); }); });
        }

        function val(r) { return TD.v(r[F]); }
        function pval(r) { return TD.v(r['p' + F]); }
        function hhi(rows, f) {
            var tot = TD.sum(rows, f); if (!tot) return null;
            return TD.sum(rows, function (r) { var s = f(r) / tot * 100; return s * s; });
        }
        function hhiLabel(h) { return h == null ? '\u2013' : h < 1500 ? 'diversified' : h < 2500 ? 'moderately concentrated' : 'highly concentrated'; }

        function draw() {
            var p = TD.period, col = TD.colors(), color = col[BASE];
            var V = TD.v(D.tot[F]), PV = TD.v(D.tot['p' + F]), cmp = p.hasPrev && PV > 0;

            // ---------- tiles
            var spark = D.mon.slice(-24).map(val);
            TD.$('#tVal').innerHTML = '<div class="t-label"><span class="t-key" style="background:' + color + '"></span>' + NAME + '</div>' +
                '<div class="t-value">' + TD.money(V) + '</div><div class="t-alt">' + TD.esc(p.range) + '</div>' +
                '<div class="t-delta">' + (cmp ? TD.delta(TD.growth(V, PV), IS_X ? true : null) + '<span class="delta-vs">vs ' + TD.money(PV) + ' last year</span>' : '<span class="delta-vs">No comparison available</span>') + '</div>' +
                '<div class="t-spark"></div>';
            sparkline(TD.$('#tVal .t-spark'), spark, color);

            var heads = D.hs4.filter(function (r) { return val(r) > 0; }), pheads = D.hs4.filter(function (r) { return pval(r) > 0; });
            var chs = {}; heads.forEach(function (r) { chs[r.k.slice(0, 2)] = 1; });
            countTile('#tProd', 'Products ' + (IS_X ? 'exported' : 'imported'), heads.length, cmp ? pheads.length : null, 'HS headings \u00b7 across ' + Object.keys(chs).length + ' chapters');
            var mk = D.cty.filter(function (r) { return val(r) > 0; }), pmk = D.cty.filter(function (r) { return pval(r) > 0; });
            var fresh = mk.filter(function (r) { return pval(r) <= 0; });
            countTile('#tMkt', IS_X ? 'Export markets' : 'Import sources', mk.length, cmp ? pmk.length : null,
                'countries' + (cmp && fresh.length ? ' \u00b7 ' + fresh.length + ' new vs last year' : ''));

            var hP = hhi(D.hs4, val), hC = hhi(D.cty, val);
            var top5p = TD.sum(D.hs4.slice().sort(function (a, b) { return val(b) - val(a); }).slice(0, 5), val);
            var top5c = TD.sum(D.cty.slice().sort(function (a, b) { return val(b) - val(a); }).slice(0, 5), val);
            TD.$('#tConc').innerHTML = '<div class="t-label">Concentration (HHI)</div>' +
                '<div class="t-value">' + (hP == null ? '\u2013' : TD.fmt(hP, 0)) + '</div>' +
                '<div class="t-alt">Products: ' + hhiLabel(hP) + ' \u00b7 Partners: ' + (hC == null ? '\u2013' : TD.fmt(hC, 0)) + ' (' + hhiLabel(hC) + ')</div>' +
                '<div class="t-delta"><span class="delta-vs">Top 5 headings: <b>' + TD.share(top5p, V, 0) + '</b> \u00b7 Top 5 ' + PARTNER + ': <b>' + TD.share(top5c, V, 0) + '</b></span></div>' +
                '<div class="t-alt" style="margin-top:6px">Herfindahl\u2013Hirschman index, 0\u201310,000; above 2,500 = highly concentrated.</div>';

            // ---------- long run
            pn.fy.title('Annual ' + name + ' by fiscal year', 'FY ' + P.fyLabel(TD.firstFy()) + ' onward' + (TD.firstFy() > TD.meta.fys[TD.meta.fys.length - 1].fy ? ' (' + (TD.state.cur === 'SDR' ? 'SDR' : 'US$') + ' recorded from ' + P.mon(TD.valueStart()) + '; switch to PKR for FY ' + P.fyLabel(TD.meta.fys[TD.meta.fys.length - 1].fy) + ' onward)' : ''));
            C.fyBars(pn.fy, D.fy, [F]);
            if (D.fy.length > 2) {
                var last = D.fy.filter(function (r) { return P.m(TD.latest) === 6 || +r.k < P.fy(TD.latest); });
                var a = last[last.length - 1], b0 = last.filter(function (r) { return +r.k >= TD.firstFy(); })[0];
                if (a && b0 && +a.k > +b0.k && TD.v(b0[F]) > 0) {
                    var yrs = +a.k - +b0.k, cagr = (Math.pow(TD.v(a[F]) / TD.v(b0[F]), 1 / yrs) - 1) * 100;
                    pn.fy.foot('Average annual growth FY ' + P.fyLabel(+b0.k) + ' to FY ' + P.fyLabel(+a.k) + ': <b>' + TD.pct(cagr) + '</b> a year (compound). ' + (P.m(TD.latest) !== 6 ? '* Current fiscal year to date.' : ''));
                }
            }

            drawSeason(color);
            drawTable();
            pn.tree.title('Structure by HS section and chapter', p.range + ' \u00b7 click a chapter');
            C.treemap(pn.tree, D.hs4, F, color, function (ch) { location.href = TD.link.product(ch); });

            // partners
            var cs = D.cty.slice().sort(function (a2, b2) { return val(b2) - val(a2); });
            pn.markets.title('Top 15 ' + PARTNER, 'Share of total: ' + TD.share(TD.sum(cs.slice(0, 15), val), V) + ' \u00b7 click a bar for the country profile');
            C.topBars(pn.markets, {
                items: cs, n: 15, value: val, prev: cmp ? pval : null, label: function (r) { return r.n; }, code: function (r) { return r.i3 || r.k; },
                color: color, total: V, flag: function (r) { return r.i2; }, codeLabel: 'ISO code', nameLabel: 'Country', onClick: function (r) { location.href = TD.link.country(r.k); }
            });
            var ct = D.cont.slice().sort(function (a2, b2) { return val(b2) - val(a2); });
            pn.cont.title(NAME + ' by continent', p.range);
            C.topBars(pn.cont, {
                items: ct, n: 8, value: val, prev: cmp ? pval : null, label: function (r) { return r.n; }, code: function (r) { return r.k; },
                color: color, total: V, codeLabel: 'Code', nameLabel: 'Continent'
            });

            pn.map.title(NAME + ' on the world map', NAME + ' by partner country \u00b7 ' + p.range + ' \u00b7 ' + D.cty.filter(function (r) { return val(r) > 0; }).length + ' countries \u00b7 click a country for its profile');
            C.worldMap(pn.map, D.cty, { value: val, flow: BASE, what: NAME, total: V });
            var conc = { flow: BASE, what: name, pvalue: cmp ? pval : null, value: val };
            C.concentration(pn.paretoP, D.hs4, Object.assign({ unit: 'HS headings', label: function (r) { return r.k + ' ' + C.hsLabel(r, 40); } }, conc));
            C.concentration(pn.paretoC, D.cty, Object.assign({ unit: PARTNER, label: function (r) { return r.n; } }, conc));
        }

        function sparkline(el, data, color) {
            if (el._ch) el._ch.dispose();
            if (data.length < 3) return;
            var col = TD.colors(); el._ch = echarts.init(el);
            el._ch.setOption({
                animation: false, grid: { left: 4, right: 4, top: 4, bottom: 4 }, xAxis: { type: 'category', show: false, boundaryGap: false }, yAxis: { type: 'value', show: false, scale: true },
                series: [{
                    type: 'line', data: data, showSymbol: false, smooth: true, lineStyle: { width: 2, color: color }, areaStyle: { color: TD.areaGrad(color, .28) },
                    markPoint: { symbol: 'circle', symbolSize: 8, itemStyle: { color: color, borderColor: col.surface, borderWidth: 2 }, label: { show: false }, data: [{ coord: [data.length - 1, data[data.length - 1]] }] }
                }]
            });
        }
        function countTile(sel, label, n, pn2, sub) {
            var d = pn2 != null ? TD.delta(TD.growth(n, pn2), null, (n - pn2 >= 0 ? '+' : '\u2212') + Math.abs(n - pn2)) + '<span class="delta-vs">vs ' + TD.num(pn2) + ' last year</span>' : '';
            TD.$(sel).innerHTML = '<div class="t-label">' + label + '</div><div class="t-value">' + TD.num(n) + '</div><div class="t-alt">' + sub + '</div><div class="t-delta">' + d + '</div>';
        }

        // Five fiscal years by fiscal month: current FY in the flow colour, last FY in ink, older years in muted greys.
        function drawSeason(color) {
            var col = TD.colors(), idx = TD.index(D.mon), fyNow = P.fy(TD.period.to);
            var fys = []; for (var f = fyNow - 4; f <= fyNow; f++) if (f >= TD.firstFy()) fys.push(f);
            var greys = [col.axis, col.axis, col.muted];
            var series = fys.map(function (f, i) {
                var isCur = f === fyNow, isPrev = f === fyNow - 1;
                return {
                    name: 'FY ' + P.fyLabel(f),
                    data: TD.FMON.map(function (m) { var r = idx[(m >= 7 ? f : f + 1) * 100 + m]; return r ? val(r) : null; }),
                    color: isCur ? color : isPrev ? col.ink2 : greys[Math.max(0, greys.length - (fyNow - 1 - f))] || col.axis,
                    lineStyle: { width: isCur ? 3 : 2 }, z: isCur ? 10 : 2,
                    endLabel: isCur ? { show: true, color: col.ink, fontSize: 12, formatter: function (pp) { return TD.money(pp.value); } } : undefined
                };
            });
            pn.season.title('Monthly ' + name + ': last five fiscal years', 'Same months compared across years (July \u2192 June)');
            C.lines(pn.season, TD.FMON.map(function (m) { return TD.MON[m]; }), series, { catLabel: 'Fiscal month', right: 70 });
        }

        function drawTable() {
            if (!D) return;
            var p = TD.period, color = TD.colors()[BASE];
            var rows = D.hs4.filter(function (r) { return val(r) > 0 || pval(r) > 0; });
            var V = TD.sum(rows, val), cmp = p.hasPrev && TD.v(D.tot['p' + F]) > 0;
            var cols = [
                { key: 'k', label: 'HS heading', cls: 'code' },
                { key: 'n', label: 'Description', fmt: function (v) { return '<span title="' + TD.esc(v) + '">' + TD.esc(C.trunc(v, 90)) + '</span>'; } },
                { key: 'v', label: NAME, num: true, bar: color, fmt: function (v) { return TD.money(v); }, sortVal: function (r) { return r.v; } },
                { key: 'sh', label: 'Share', num: true, fmt: function (v) { return TD.fmt(v, 2) + '%'; } }
            ];
            if (cmp) cols.push(
                { key: 'pv', label: 'Last year', num: true, fmt: function (v) { return TD.money(v); } },
                { key: 'g', label: 'Change', num: true, fmt: function (v, r) { return r.pv > 0 ? TD.delta(v, IS_X ? true : null) : (r.v > 0 ? '<span class="badge-soft">new</span>' : '\u2013'); } });
            var data = rows.map(function (r) {
                var v = val(r), pv = pval(r);
                return { k: r.k, n: r.n, v: v, sh: V ? v / V * 100 : 0, pv: pv, g: pv > 0 ? TD.growth(v, pv) : null };
            }).sort(function (a, b) { return b.v - a.v; });
            pn.table.title(NAME + ' by HS 4-digit heading', data.length + ' headings \u00b7 ' + p.range);
            var host = pn.table.html('<div></div>').firstChild;
            TD.dataTable(host, { columns: cols, rows: data, pageSize: 25, search: true, sortKey: 2, sortDir: -1, onRowClick: function (r) { location.href = TD.link.product(r.k); } });
            var dcols = [{ label: 'HS heading' }, { label: 'Description' }, { label: NAME + ' (' + TD.state.cur + ')', num: true }, { label: 'Share %', num: true }];
            if (cmp) dcols.push({ label: 'Same period last year', num: true }, { label: 'Change %', num: true });
            pn.table.setData(dcols, data.map(function (d) {
                var a = [d.k, d.n, d.v, d.sh]; if (cmp) a.push(d.pv, d.g); return a;
            }));
        }

        // Cumulative share curve, this period vs same period last year.
        TD.onChange(render);
        render();
    });
})();

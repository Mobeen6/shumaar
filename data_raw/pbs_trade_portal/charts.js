/* =============================================================================
   Pakistan Trade Dashboard – reusable chart builders (TD.c)
   Each builder renders into a TD.Panel and attaches the underlying data
   (table view, CSV, Excel) so every chart is downloadable.
   ============================================================================= */
(function () {
    'use strict';
    var TD = window.TD, P = TD.P;
    var c = TD.c = {};

    function trunc(s, n) { s = String(s || ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; }
    c.trunc = trunc;

    /**
     * Category-axis labels with a country flag beside the bars (flag-icons SVGs drawn as rich-text images).
     * Labels on a y-axis are right-aligned, so the flags line up in one column next to the axis.
     * codes: ISO-2 code per category, in axis order. Returns {rich, formatter} to merge into an axisLabel.
     */
    /** Axis text for a country row on a flagged axis: the ISO-3 code (fixed width), else the given label. */
    c.isoLabel = function (r, fallback) { return r && r.i3 ? r.i3 : fallback; };
    c.flagAxis = function (codes) {
        var rich = { nf: { width: 18, height: 13 } };
        codes.forEach(function (iso) {
            iso = String(iso || '').toLowerCase();
            if (/^[a-z]{2}$/.test(iso)) rich['f_' + iso] = { width: 18, height: 13, borderRadius: 2, backgroundColor: { image: TD.base + 'Content/flags/4x3/' + iso + '.svg' } };
        });
        return {
            rich: rich,
            formatter: function (v, i) { var iso = String(codes[i] || '').toLowerCase(); return v + '  ' + (rich['f_' + iso] ? '{f_' + iso + '|}' : '{nf|}'); }
        };
    };
    /** Short product label: chapter short name for 2-digit, first clause of the heading otherwise. */
    c.hsLabel = function (r, n) {
        var name = r.n || '';
        if (String(r.k).length === 2 && TD.chapters[r.k]) name = TD.chapters[r.k].n;
        name = name.replace(/;.*$/, '').replace(/\s*\(.*?\)\s*/g, ' ').trim();
        return trunc(name, n || 40);
    };

    /**
     * Horizontal ranked bars.
     * o: {items, value(r), prev(r), label(r), full(r), color, n, total, onClick(r), code(r), valueName}
     */
    c.topBars = function (panel, o) {
        var items = o.items.filter(function (r) { return o.value(r) > 0; }).slice(0, o.n || 10);
        if (!items.length) return panel.empty();
        var col = TD.colors();
        var ch = panel.chart({
            grid: { left: 8, right: 70, top: 6, bottom: 4, containLabel: true },
            xAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney }, splitNumber: 4 },
            yAxis: {
                type: 'category', inverse: true, data: items.map(function (r) { return o.flag ? c.isoLabel(r, o.label(r)) : o.label(r); }),
                axisLabel: Object.assign({ color: col.ink2, fontSize: 12.5, width: 260, overflow: 'truncate' }, o.flag ? c.flagAxis(items.map(o.flag)) : {}), axisLine: { show: false }
            },
            tooltip: {
                trigger: 'item',
                renderMode: 'html', confine: true, enterable: true,
                position: function (point, params, dom, rect, size) {
                    var box = dom.parentElement.getBoundingClientRect(), gap = 8;
                    var left = Math.max(gap, gap - box.left), top = Math.max(gap, gap - box.top);
                    var right = Math.min(size.viewSize[0] - gap, window.innerWidth - box.left - gap);
                    var bottom = Math.min(size.viewSize[1] - gap, window.innerHeight - box.top - gap);
                    dom.style.boxSizing = 'border-box';
                    dom.style.maxWidth = Math.max(1, Math.min(360, right - left)) + 'px';
                    dom.style.maxHeight = Math.max(1, Math.min(320, bottom - top)) + 'px';
                    dom.style.whiteSpace = 'normal';
                    dom.style.overflowWrap = 'anywhere';
                    dom.style.overflow = 'auto';
                    var width = dom.offsetWidth, height = dom.offsetHeight;
                    var x = point[0] + 12, y = point[1] + 12;
                    if (x + width > right) x = point[0] - width - 12;
                    if (y + height > bottom) y = point[1] - height - 12;
                    return [Math.max(left, Math.min(x, right - width)), Math.max(top, Math.min(y, bottom - height))];
                },
                formatter: function (p) {
                    var r = items[p.dataIndex], v = o.value(r), pv = o.prev ? o.prev(r) : null;
                    return TD.tipHead(TD.esc((o.code ? o.code(r) + ' · ' : '') + (o.full ? o.full(r) : o.label(r)))) +
                        TD.tipRow(o.color, o.valueName || 'Value', TD.money(v)) +
                        (o.total ? TD.tipRow('transparent', 'Share', TD.share(v, o.total)) : '') +
                        (pv != null ? TD.tipRow('transparent', 'Same period last year', TD.money(pv)) +
                            TD.tipRow('transparent', 'Change', TD.pct(TD.growth(v, pv))) : '');
                }
            },
            series: [{
                type: 'bar', barMaxWidth: 18, barCategoryGap: '35%',
                data: items.map(function (r) { return TD.bar(o.value(r), true, { itemStyle: { color: o.color, borderRadius: [0, 4, 4, 0] } }); }),
                label: { show: true, position: 'right', color: col.ink2, fontSize: 12, formatter: function (p) { return TD.money(p.value); } },
                cursor: o.onClick ? 'pointer' : 'default'
            }]
        });
        if (o.onClick) { ch.off('click'); ch.on('click', function (p) { o.onClick(items[p.dataIndex]); }); }
        var all = o.items.filter(function (r) { return o.value(r) > 0; });
        panel.setData(
            [{ label: o.codeLabel || 'Code' }, { label: o.nameLabel || 'Name' }, { label: 'Value (' + TD.state.cur + ')', num: true, fmt: TD.money },
            { label: 'Share %', num: true, fmt: function (v) { return v == null ? '–' : TD.fmt(v, 2) + '%'; } },
            { label: 'Same period last year', num: true, fmt: TD.money }, { label: 'Change %', num: true, fmt: function (v) { return TD.pct(v); } }],
            all.map(function (r) {
                var v = o.value(r), pv = o.prev ? o.prev(r) : null;
                return [o.code ? o.code(r) : r.k, o.full ? o.full(r) : o.label(r), v, o.total ? v / o.total * 100 : null, pv, pv ? TD.growth(v, pv) : null];
            }));
        return ch;
    };

    /**
     * Gainers & losers: diverging bars of absolute change vs same period last year.
     * o: {items, cur(r), prev(r), label(r), full(r), n, onClick}
     */
    c.movers = function (panel, o) {
        var rows = o.items.map(function (r) { var a = o.cur(r), b = o.prev(r); return { r: r, a: a, b: b, d: a - b }; })
            .filter(function (x) { return x.a > 0 || x.b > 0; });
        var n = o.n || 7, aName = o.aName || TD.period.range, bName = o.bName || TD.period.prevRange, dName = o.dName || 'Change';
        var up = rows.filter(function (x) { return x.d > 0; }).sort(function (a, b) { return b.d - a.d; }).slice(0, n);
        var dn = rows.filter(function (x) { return x.d < 0; }).sort(function (a, b) { return a.d - b.d; }).slice(0, n).reverse();
        var list = up.concat(dn);
        if (!list.length) return panel.empty('No comparison available for this period.');
        var col = TD.colors(), pos = TD.css('div-pos-2'), neg = TD.css('div-neg-2');
        var ch = panel.chart({
            grid: { left: 8, right: 64, top: 6, bottom: 4, containLabel: true },
            // Leave room left of the longest loss bar for its label.
            xAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney, hideOverlap: true, showMinLabel: false }, splitNumber: 4, min: function (v) { return v.min < 0 ? v.min * 1.9 : 0; } },
            yAxis: { type: 'category', inverse: true, data: list.map(function (x) { return o.flag ? c.isoLabel(x.r, o.label(x.r)) : o.label(x.r); }), axisLabel: Object.assign({ color: col.ink2, fontSize: 12.5, width: 200, overflow: 'truncate' }, o.flag ? c.flagAxis(list.map(function (x) { return o.flag(x.r); })) : {}), axisLine: { show: false } },
            tooltip: {
                trigger: 'item', formatter: function (p) {
                    var x = list[p.dataIndex];
                    return TD.tipHead(TD.esc(o.full ? o.full(x.r) : o.label(x.r))) +
                        TD.tipRow(x.d >= 0 ? pos : neg, dName, (x.d > 0 ? '+' : '') + TD.money(x.d)) +
                        TD.tipRow('transparent', aName, TD.money(x.a)) +
                        TD.tipRow('transparent', bName, TD.money(x.b)) +
                        (o.noGrowth ? '' : TD.tipRow('transparent', 'Growth', x.b > 0 ? TD.pct(TD.growth(x.a, x.b)) : 'new'));
                }
            },
            series: [{
                type: 'bar', barMaxWidth: 16, barCategoryGap: '30%',
                // Value label at the bar's data end: right for gains, left for losses.
                data: list.map(function (x) {
                    return TD.bar(x.d, true, { itemStyle: { color: x.d >= 0 ? pos : neg, borderRadius: x.d >= 0 ? [0, 4, 4, 0] : [4, 0, 0, 4] }, label: { position: x.d >= 0 ? 'right' : 'left' } });
                }),
                label: { show: true, color: col.ink2, fontSize: 12, formatter: function (p) { return (p.value > 0 ? '+' : '') + TD.money(p.value); } },
                cursor: o.onClick ? 'pointer' : 'default'
            }]
        });
        if (o.onClick) { ch.off('click'); ch.on('click', function (p) { o.onClick(list[p.dataIndex].r); }); }
        panel.setData([{ label: 'Code' }, { label: 'Name' }, { label: aName, num: true, fmt: TD.money }, { label: bName, num: true, fmt: TD.money },
            { label: dName, num: true, fmt: TD.money }, { label: 'Change %', num: true, fmt: function (v) { return TD.pct(v); } }],
            rows.sort(function (a, b) { return b.d - a.d; }).map(function (x) { return [x.r.k, o.full ? o.full(x.r) : o.label(x.r), x.a, x.b, x.d, x.b > 0 ? TD.growth(x.a, x.b) : null]; }));
        return ch;
    };

    /**
     * Monthly trend: exports & imports columns, balance line; shades the selected period.
     * rows: by=month rows with x/m arrays. o: {flows:['x','m'], balance:true, highlight:[from,to]}
     */
    c.trend = function (panel, rows, o) {
        o = o || {};
        var col = TD.colors(), flows = o.flows || ['x', 'm'];
        var cats = rows.map(function (r) { return P.monShort(+r.k); });
        var series = [];
        if (flows.indexOf('x') >= 0) series.push({ name: 'Exports', type: o.line ? 'line' : 'bar', color: col.x, barMaxWidth: 14, barGap: '10%', showSymbol: false, lineStyle: { width: 2 }, data: rows.map(function (r) { return TD.bar(TD.v(r.x)); }) });
        if (flows.indexOf('m') >= 0) series.push({ name: 'Imports', type: o.line ? 'line' : 'bar', color: col.m, barMaxWidth: 14, showSymbol: false, lineStyle: { width: 2 }, data: rows.map(function (r) { return TD.bar(TD.v(r.m)); }) });
        if (o.balance !== false && flows.length === 2)
            series.push({ name: 'Trade balance', type: 'line', color: col.b, symbol: 'circle', symbolSize: 6, showSymbol: false, lineStyle: { width: 2 }, z: 5, data: rows.map(function (r) { return TD.v(r.x) - TD.v(r.m); }) });
        if (o.highlight && series.length) {
            var i0 = rows.findIndex(function (r) { return +r.k >= o.highlight[0]; }), i1 = -1;
            rows.forEach(function (r, i) { if (+r.k <= o.highlight[1]) i1 = i; });
            if (i0 >= 0 && i1 >= i0 && (i1 - i0) < rows.length - 1)
                series[0].markArea = { silent: true, itemStyle: { color: col.surface2 === '' ? 'rgba(0,0,0,.04)' : col.surface2, opacity: .9 }, data: [[{ xAxis: cats[i0] }, { xAxis: cats[i1] }]], label: { show: true, position: 'insideTop', color: col.muted, fontSize: 11, formatter: 'Selected period' } };
        }
        var ch = panel.chart({
            legend: { data: series.map(function (s) { return s.name; }) },
            grid: { left: 8, right: 16, top: 40, bottom: 8, containLabel: true },
            xAxis: { type: 'category', data: cats, axisLabel: { hideOverlap: true } },
            yAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney }, splitNumber: 5 },
            tooltip: {
                trigger: 'axis', axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(127,127,127,.08)' } },
                formatter: function (ps) {
                    var r = rows[ps[0].dataIndex];
                    return TD.tipHead(P.mon(+r.k)) + ps.map(function (p) { return TD.tipRow(p.color, p.seriesName, TD.money(typeof p.value === 'object' ? p.value.value : p.value)); }).join('');
                }
            },
            dataZoom: rows.length > 40 ? [{ type: 'inside', start: Math.max(0, 100 - 40 / rows.length * 100), end: 100 }] : [],
            series: series
        });
        var cols = [{ label: 'Month' }];
        if (flows.indexOf('x') >= 0) cols.push({ label: 'Exports', num: true, fmt: TD.money });
        if (flows.indexOf('m') >= 0) cols.push({ label: 'Imports', num: true, fmt: TD.money });
        if (flows.length === 2) cols.push({ label: 'Trade balance', num: true, fmt: TD.money });
        panel.setData(cols, rows.map(function (r) {
            var a = [P.mon(+r.k)];
            if (flows.indexOf('x') >= 0) a.push(TD.v(r.x));
            if (flows.indexOf('m') >= 0) a.push(TD.v(r.m));
            if (flows.length === 2) a.push(TD.v(r.x) - TD.v(r.m));
            return a;
        }));
        return ch;
    };

    /**
     * Cumulative fiscal-year race: current FY vs previous FY (muted), by fiscal month.
     * months: by=month rows covering both FYs.
     */
    c.cumulative = function (panel, months, key, fy, color, flowName) {
        var col = TD.colors(), idx = TD.index(months);
        function cum(f) {
            var out = [], s = 0, any = false;
            TD.FMON.forEach(function (m) {
                var ym = (m >= 7 ? f : f + 1) * 100 + m, r = idx[ym];
                if (!r || ym > TD.latest) { out.push(null); return; }
                s += TD.v(r[key]); any = true; out.push(s);
            });
            return any ? out : null;
        }
        var cur = cum(fy), prev = cum(fy - 1);
        if (!cur) return panel.empty();
        var lastI = cur.reduce(function (a, v, i) { return v != null ? i : a; }, 0);
        var series = [];
        if (prev) series.push({ name: 'FY ' + P.fyLabel(fy - 1), type: 'line', data: prev, color: col.muted, showSymbol: false, lineStyle: { width: 2 }, endLabel: { show: true, color: col.muted, fontSize: 12, formatter: function (p) { return TD.money(p.value); } } });
        series.push({
            name: 'FY ' + P.fyLabel(fy), type: 'line', data: cur, color: color, showSymbol: false, lineStyle: { width: 2.5 },
            areaStyle: { color: color, opacity: .08 },
            markPoint: { symbol: 'circle', symbolSize: 9, itemStyle: { color: color, borderColor: col.surface, borderWidth: 2 }, label: { show: false }, data: [{ coord: [lastI, cur[lastI]] }] },
            endLabel: { show: true, color: col.ink, fontWeight: 600, fontSize: 12, formatter: function (p) { return TD.money(p.value); } }
        });
        var ch = panel.chart({
            legend: { data: series.map(function (s) { return s.name; }).reverse() },
            grid: { left: 8, right: 74, top: 40, bottom: 8, containLabel: true },
            xAxis: { type: 'category', boundaryGap: false, data: TD.FMON.map(function (m) { return TD.MON[m]; }) },
            yAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney }, splitNumber: 4 },
            tooltip: {
                trigger: 'axis', formatter: function (ps) {
                    var i = ps[0].dataIndex, a = cur[i], b = prev ? prev[i] : null;
                    return TD.tipHead('Jul – ' + TD.MON[TD.FMON[i]] + ' (cumulative ' + flowName.toLowerCase() + ')') +
                        ps.map(function (p) { return TD.tipRow(p.color, p.seriesName, p.value == null ? '–' : TD.money(p.value)); }).reverse().join('') +
                        (a != null && b ? TD.tipRow('transparent', 'Change', TD.pct(TD.growth(a, b))) : '');
                }
            },
            series: series
        });
        panel.setData([{ label: 'Fiscal month' }, { label: 'FY ' + P.fyLabel(fy) + ' cumulative', num: true, fmt: TD.money }, { label: 'FY ' + P.fyLabel(fy - 1) + ' cumulative', num: true, fmt: TD.money }],
            TD.FMON.map(function (m, i) { return ['Jul–' + TD.MON[m], cur[i], prev ? prev[i] : null]; }));
        return { cur: cur[lastI], prev: prev ? prev[lastI] : null, lastI: lastI };
    };

    /**
     * Month-by-month comparison: this fiscal year's monthly values (flow colour) beside the same
     * months last year (grey), July to June. Shows seasonal dips and spikes that a cumulative line hides.
     */
    c.monthCompare = function (panel, months, key, fy, color, flowName) {
        var col = TD.colors(), idx = TD.index(months);
        function series(f) {
            return TD.FMON.map(function (m) {
                var ym = (m >= 7 ? f : f + 1) * 100 + m, r = idx[ym];
                return r && ym <= TD.latest ? TD.v(r[key]) : null;
            });
        }
        var cur = series(fy), prev = series(fy - 1);
        if (!cur.some(function (v) { return v != null; })) return panel.empty();
        var lastI = cur.reduce(function (a, v, i) { return v != null ? i : a; }, 0);
        var curName = 'FY ' + P.fyLabel(fy), prevName = 'FY ' + P.fyLabel(fy - 1);
        var avg = TD.sum(cur.filter(function (v) { return v != null; }), function (v) { return v; }) / (lastI + 1);
        panel.chart({
            legend: { data: [curName, prevName] },
            grid: { left: 8, right: 16, top: 40, bottom: 8, containLabel: true },
            xAxis: { type: 'category', data: TD.FMON.map(function (m) { return TD.MON[m]; }) },
            yAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney }, splitNumber: 4 },
            tooltip: {
                trigger: 'axis', axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(127,127,127,.08)' } },
                formatter: function (ps) {
                    var i = ps[0].dataIndex, a = cur[i], b = prev[i];
                    return TD.tipHead(TD.MONTH[TD.FMON[i]] + ' · ' + flowName.toLowerCase()) +
                        TD.tipRow(color, curName, a == null ? 'not yet available' : TD.money(a)) +
                        TD.tipRow(col.muted, prevName, b == null ? '–' : TD.money(b)) +
                        (a != null && b ? TD.tipRow('transparent', 'Change', TD.pct(TD.growth(a, b))) : '');
                }
            },
            series: [
                {
                    name: curName, type: 'bar', color: color, barMaxWidth: 22, barGap: '12%', z: 3,
                    data: cur.map(function (v, i) {
                        return v == null ? null : TD.bar(v, false, i === lastI ? { label: { show: true, position: 'top', color: col.ink, fontWeight: 650, fontSize: 12, formatter: function (p) { return TD.money(p.value); } } } : {});
                    }),
                    markLine: { silent: true, symbol: 'none', lineStyle: { color: color, type: 'solid', width: 1, opacity: .55 },
                        label: { formatter: 'avg ' + TD.money(avg), color: col.muted, fontSize: 11, position: 'insideEndTop' }, data: [{ yAxis: avg }] }
                },
                { name: prevName, type: 'bar', color: col.muted, barMaxWidth: 22, itemStyle: { opacity: .45 }, data: prev.map(function (v) { return v == null ? null : TD.bar(v); }) }
            ]
        });
        panel.setData([{ label: 'Month' }, { label: curName, num: true, fmt: TD.money }, { label: prevName, num: true, fmt: TD.money }, { label: 'Change %', num: true, fmt: function (v) { return TD.pct(v); } }],
            TD.FMON.map(function (m, i) { return [TD.MONTH[m], cur[i], prev[i], cur[i] != null && prev[i] ? TD.growth(cur[i], prev[i]) : null]; }));
        return { lastI: lastI, avg: avg };
    };

    /** Treemap: HS section -> chapter (from hs2 or hs4 rows carrying ch/s attributes). */
    c.treemap = function (panel, rows, key, color, onClick) {
        var col = TD.colors(), secs = {};
        var chMap = {};
        rows.forEach(function (r) {
            var v = TD.v(r[key]); if (v <= 0) return;
            var ch = r.ch || String(r.k).slice(0, 2), s = r.s || (TD.chapters[ch] && TD.chapters[ch].s) || 'XXII';
            chMap[ch] = chMap[ch] || { ch: ch, s: s, v: 0 }; chMap[ch].v += v;
        });
        Object.keys(chMap).forEach(function (k) { var x = chMap[k]; (secs[x.s] = secs[x.s] || []).push(x); });
        var total = TD.sum(Object.keys(chMap).map(function (k) { return chMap[k]; }), function (x) { return x.v; });
        if (!total) return panel.empty();
        // Fixed colour per HS section (colour follows the section, never its rank); minor sections share grey.
        var pal = TD.palette();
        var SEC_SLOT = { XI: 0, IV: 1, II: 2, V: 3, XVI: 4, XVII: 5, VI: 6, XV: 7 };
        function secColor(s) { return SEC_SLOT[s] != null ? pal[SEC_SLOT[s]] : col.muted; }
        function inkOn(hex) {
            var m = /^#?([0-9a-f]{6})$/i.exec(String(hex).trim()); if (!m) return '#fff';
            var n = parseInt(m[1], 16), ch3 = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
            var L = 0.2126 * ch3[0] + 0.7152 * ch3[1] + 0.0722 * ch3[2];
            return L > 0.28 ? '#0f1a14' : '#ffffff';
        }
        var data = Object.keys(secs).map(function (s) {
            var sc = secColor(s), ink = inkOn(sc);
            return {
                name: TD.sections[s] || s, value: TD.sum(secs[s], function (x) { return x.v; }), sec: s,
                itemStyle: { color: sc },
                children: secs[s].map(function (x) {
                    return { name: (TD.chapters[x.ch] ? TD.chapters[x.ch].n : 'Chapter ' + x.ch), value: x.v, ch: x.ch, itemStyle: { color: sc }, label: { color: ink } };
                })
            };
        });
        var ch = panel.chart({
            tooltip: {
                formatter: function (p) {
                    var d = p.data; if (!d || d.value == null) return '';
                    var sw = d.itemStyle ? d.itemStyle.color : color;
                    return TD.tipHead(TD.esc((d.ch ? 'Ch. ' + d.ch + ' · ' : '') + d.name)) + TD.tipRow(sw, 'Value', TD.money(d.value)) + TD.tipRow('transparent', 'Share', TD.share(d.value, total));
                }
            },
            series: [{
                type: 'treemap', roam: false, nodeClick: onClick ? false : 'zoomToNode', width: '100%', height: '100%', top: 0, left: 0, right: 0, bottom: 0,
                breadcrumb: { show: false }, data: data,
                label: { show: true, fontSize: 12, fontWeight: 600, overflow: 'truncate', formatter: function (p) { return p.name + '\n' + TD.share(p.value, total, 0); } },
                upperLabel: { show: true, height: 22, color: col.ink2, fontWeight: 650, fontSize: 12, overflow: 'truncate' },
                itemStyle: { borderColor: col.surface, borderWidth: 2, gapWidth: 2, borderRadius: 4 },
                levels: [
                    { itemStyle: { borderColor: col.surface, borderWidth: 3, gapWidth: 3 } },
                    { itemStyle: { borderColor: col.surface, borderWidth: 1, gapWidth: 2, borderRadius: 4 } }
                ]
            }]
        });
        if (onClick) { ch.off('click'); ch.on('click', function (p) { if (p.data && p.data.ch) onClick(p.data.ch); }); }
        var tbl = [];
        data.forEach(function (s) { s.children.forEach(function (x) { tbl.push([s.name, x.ch, x.name, x.value, x.value / total * 100]); }); });
        tbl.sort(function (a, b) { return b[3] - a[3]; });
        panel.setData([{ label: 'Section' }, { label: 'Chapter' }, { label: 'Description' }, { label: 'Value', num: true, fmt: TD.money }, { label: 'Share %', num: true, fmt: function (v) { return TD.fmt(v, 2) + '%'; } }], tbl);
        return ch;
    };

    /** Long-run fiscal-year columns for one or two flows (+ balance line when both). */
    c.fyBars = function (panel, rows, flows, o) {
        o = o || {};
        var col = TD.colors(), first = TD.firstFy();
        rows = rows.filter(function (r) { return +r.k >= first; });
        if (!rows.length) return panel.empty();
        var latestFy = P.fy(TD.latest), partial = P.m(TD.latest) !== 6;
        var cats = rows.map(function (r) { return P.fyLabel(+r.k) + (+r.k === latestFy && partial ? '*' : ''); });
        var series = [];
        var flowInfo = { x: ['Exports', col.x], m: ['Imports', col.m], rx: ['Re-exports', col.x], rm: ['Re-imports', col.m] };
        flows.forEach(function (f) { var info = flowInfo[f]; if (info) series.push({ name: info[0], type: 'bar', color: info[1], barMaxWidth: 18, data: rows.map(function (r) { return TD.bar(TD.v(r[f])); }) }); });
        if (flows.indexOf('x') >= 0 && flows.indexOf('m') >= 0 && o.balance !== false) series.push({ name: 'Trade balance', type: 'line', color: col.b, showSymbol: false, lineStyle: { width: 2 }, data: rows.map(function (r) { return TD.v(r.x) - TD.v(r.m); }) });
        var ch = panel.chart({
            legend: { show: series.length > 1, data: series.map(function (s) { return s.name; }) },
            grid: { left: 8, right: 16, top: series.length > 1 ? 40 : 16, bottom: 8, containLabel: true },
            xAxis: { type: 'category', data: cats, axisLabel: { hideOverlap: true } },
            yAxis: { type: 'value', axisLabel: { formatter: TD.axisMoney }, splitNumber: 5 },
            tooltip: {
                trigger: 'axis', axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(127,127,127,.08)' } }, formatter: function (ps) {
                    var i = ps[0].dataIndex;
                    return TD.tipHead('FY ' + cats[i] + (cats[i].slice(-1) === '*' ? ' (to date)' : '')) + ps.map(function (p) { return TD.tipRow(p.color, p.seriesName, TD.money(typeof p.value === 'object' ? p.value.value : p.value)); }).join('');
                }
            },
            series: series
        });
        var cols = [{ label: 'Fiscal year' }];
        flows.forEach(function (f) { if (flowInfo[f]) cols.push({ label: flowInfo[f][0], num: true, fmt: TD.money }); });
        if (flows.indexOf('x') >= 0 && flows.indexOf('m') >= 0) cols.push({ label: 'Trade balance', num: true, fmt: TD.money });
        panel.setData(cols, rows.map(function (r, i) {
            var a = [cats[i]]; flows.forEach(function (f) { if (flowInfo[f]) a.push(TD.v(r[f])); });
            if (flows.indexOf('x') >= 0 && flows.indexOf('m') >= 0) a.push(TD.v(r.x) - TD.v(r.m)); return a;
        }));
        if (partial) panel.foot('* FY ' + P.fyLabel(latestFy) + ' to date (Jul–' + TD.MON[P.m(TD.latest)] + ').');
        return ch;
    };

    /** Seasonality heatmap: fiscal year (rows) x fiscal month (cols), sequential single hue. */
    c.heatmap = function (panel, rows, key, nFy) {
        var col = TD.colors(), byFy = {};
        rows.forEach(function (r) { var ym = +r.k, f = P.fy(ym); (byFy[f] = byFy[f] || {})[P.fyIndex(P.m(ym))] = TD.v(r[key]); });
        var fys = Object.keys(byFy).map(Number).filter(function (f) { return f >= TD.firstFy(); }).sort().slice(-(nFy || 10));
        var data = [], vals = [];
        fys.forEach(function (f, yi) { for (var i = 0; i < 12; i++) { var v = byFy[f][i]; if (v != null) { data.push([i, yi, v]); vals.push(v); } } });
        if (!data.length) return panel.empty();
        var ch = panel.chart({
            grid: { left: 8, right: 16, top: 8, bottom: 52, containLabel: true },
            xAxis: { type: 'category', data: TD.FMON.map(function (m) { return TD.MON[m]; }), splitLine: { show: false }, axisLine: { show: false } },
            yAxis: { type: 'category', data: fys.map(P.fyLabel), splitLine: { show: false }, axisLine: { show: false } },
            visualMap: {
                min: Math.min.apply(null, vals), max: Math.max.apply(null, vals), calculable: false, orient: 'horizontal', left: 'center', bottom: 0,
                itemHeight: 220, itemWidth: 12, inRange: { color: TD.rampDark(key) },
                text: ['High', 'Low'], textStyle: { color: col.muted }, formatter: TD.axisMoney
            },
            tooltip: { formatter: function (p) { return TD.tipHead(TD.MON[TD.FMON[p.value[0]]] + ' · FY ' + P.fyLabel(fys[p.value[1]])) + TD.tipRow(p.color, 'Value', TD.money(p.value[2])); } },
            series: [{ type: 'heatmap', data: data, itemStyle: { borderColor: col.surface, borderWidth: 2, borderRadius: 3 }, emphasis: { itemStyle: { borderColor: col.ink, borderWidth: 1 } } }]
        });
        panel.setData([{ label: 'Fiscal year' }].concat(TD.FMON.map(function (m) { return { label: TD.MON[m], num: true, fmt: TD.money }; })),
            fys.map(function (f) { var a = [P.fyLabel(f)]; for (var i = 0; i < 12; i++) a.push(byFy[f][i] == null ? null : byFy[f][i]); return a; }));
        return ch;
    };

    /** Multi-line chart, entities coloured by fixed slot order (max 8). series: [{name, data:[...]}] */
    c.lines = function (panel, cats, series, o) {
        o = o || {};
        var pal = TD.palette();
        var ch = panel.chart({
            legend: { type: 'scroll', data: series.map(function (s) { return s.name; }) },
            grid: { left: 8, right: o.right || 24, top: 40, bottom: 8, containLabel: true },
            xAxis: { type: 'category', data: cats, boundaryGap: false, axisLabel: { hideOverlap: true } },
            yAxis: { type: 'value', axisLabel: { formatter: o.yFmt || TD.axisMoney }, splitNumber: 5, min: o.min },
            tooltip: { trigger: 'axis', formatter: function (ps) { return TD.tipHead(cats[ps[0].dataIndex]) + ps.slice().sort(function (a, b) { return (b.value || 0) - (a.value || 0); }).map(function (p) { return TD.tipRow(p.color, p.seriesName, p.value == null ? '–' : (o.vFmt || TD.money)(p.value)); }).join(''); } },
            series: series.map(function (s, i) {
                return Object.assign({ type: 'line', showSymbol: false, symbolSize: 8, lineStyle: { width: 2 }, color: s.color || pal[i % 8], connectNulls: false }, s);
            })
        });
        panel.setData([{ label: o.catLabel || 'Period' }].concat(series.map(function (s) { return { label: s.name, num: true, fmt: o.vFmt || TD.money }; })),
            cats.map(function (cat, i) { return [cat].concat(series.map(function (s) { return s.data[i]; })); }));
        return ch;
    };

    /**
     * Concentration: how much of the flow the largest items hold. One 100% bar per period, split into
     * the top 5, the next 5, the next 10 and everything else; the tooltip names the items in each band.
     * o: { value(r), pvalue(r)?, label(r), unit ('HS headings'), flow ('x'|'m'), what ('exports') }
     */
    c.concentration = function (panel, rows, o) {
        var col = TD.colors(), ramp = TD.ramp(o.flow);
        var BANDS = [[0, 5, 'Largest 5'], [5, 10, 'Next 5 (6th–10th)'], [10, 20, 'Next 10 (11th–20th)'], [20, Infinity, 'All others']];
        var COLORS = [ramp[6], ramp[4], ramp[2], col.muted];
        function stats(fn) {
            var list = rows.map(function (r) { return { r: r, v: fn(r) || 0 }; }).filter(function (x) { return x.v > 0; }).sort(function (a, b) { return b.v - a.v; });
            var tot = TD.sum(list, function (x) { return x.v; });
            if (!tot) return null;
            var cum = 0, n80 = 0, hhi = 0;
            list.forEach(function (x, i) { x.s = x.v / tot * 100; hhi += x.s * x.s; cum += x.s; if (!n80 && cum >= 80) n80 = i + 1; });
            return { list: list, tot: tot, n80: n80, hhi: hhi, band: BANDS.map(function (b) { return TD.sum(list.slice(b[0], b[1]), function (x) { return x.s; }); }) };
        }
        var cur = stats(o.value), prev = o.pvalue ? stats(o.pvalue) : null;
        if (!cur) return panel.empty();
        var per = [cur].concat(prev ? [prev] : []), names = [TD.period.range].concat(prev ? [TD.period.prevRange] : []);
        function verdict(h) { return h < 1500 ? 'diversified' : h < 2500 ? 'moderately concentrated' : 'highly concentrated'; }
        panel.title(panel.titleText, 'The 5 largest ' + o.unit + ' make up <b>' + TD.fmt(cur.band[0], 0) + '%</b> of ' + o.what +
            (prev ? ' (a year earlier ' + TD.fmt(prev.band[0], 0) + '%)' : '') + ' · ' + cur.n80 + ' of ' + cur.list.length + ' ' + o.unit + ' make up 80%');
        var ch = panel.chart({
            legend: { data: BANDS.map(function (b) { return b[2]; }), top: 0 },
            grid: { left: 8, right: 16, top: 40, bottom: 4, containLabel: true },
            xAxis: { type: 'value', max: 100, axisLabel: { formatter: '{value}%' }, splitLine: { lineStyle: { color: col.grid } } },
            yAxis: { type: 'category', inverse: true, data: names, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: col.ink2, fontWeight: 600 } },
            tooltip: {
                trigger: 'item', confine: true, formatter: function (q) {
                    var s = per[q.dataIndex], b = BANDS[q.seriesIndex], items = s.list.slice(b[0], b[1]);
                    var h = TD.tipHead(b[2] + ' · ' + names[q.dataIndex]) + TD.tipRow(q.color, 'Share of ' + o.what, TD.fmt(s.band[q.seriesIndex], 1) + '%');
                    if (b[1] === Infinity) return h + '<div style="font-size:12px;margin-top:4px">' + TD.fmt(items.length, 0) + ' more ' + o.unit + '</div>';
                    return h + items.map(function (x, i) { return '<div style="font-size:12px;display:flex;gap:10px;justify-content:space-between"><span>' + (b[0] + i + 1) + '. ' + TD.esc(o.label(x.r)) + '</span><b>' + TD.fmt(x.s, 1) + '%</b></div>'; }).join('');
                }
            },
            series: BANDS.map(function (b, bi) {
                return {
                    name: b[2], type: 'bar', stack: 'c', barWidth: 34, data: per.map(function (s) { return +s.band[bi].toFixed(2); }),
                    itemStyle: { color: COLORS[bi], opacity: bi === 3 ? .35 : 1, borderColor: col.surface, borderWidth: 1 },
                    label: { show: true, formatter: function (q) { return q.value >= 7 ? TD.fmt(q.value, 0) + '%' : ''; }, color: bi < 2 ? '#fff' : col.ink, fontWeight: 650 }
                };
            })
        });
        var top = cur.list.slice(0, 5).map(function (x, i) { return (i + 1) + '. ' + TD.esc(o.label(x.r)) + ' <b>' + TD.fmt(x.s, 1) + '%</b>'; }).join(' · ');
        panel.foot('Largest: ' + top + '<br>Concentration index (HHI) ' + TD.fmt(cur.hhi, 0) + ' – ' + verdict(cur.hhi) +
            (prev ? ' (a year earlier ' + TD.fmt(prev.hhi, 0) + ')' : '') + '. Below 1,500 counts as diversified, above 2,500 as highly concentrated.');
        panel.setData([{ label: 'Rank' }, { label: 'Name' }, { label: 'Value', num: true }, { label: 'Share %', num: true }],
            cur.list.map(function (x, i) { return [i + 1, o.label(x.r), x.v, +x.s.toFixed(2)]; }));
        return ch;
    };

    /**
     * World choropleth of partner countries. rows need iN (ISO numeric), i2, n, k.
     * o: { value(r), flow ('x'|'m'|'t'), what ('Exports'), total }
     */
    c.worldMap = function (panel, rows, o) {
        panel.loading(true);
        return TD.loadWorld().then(function () {
            var col = TD.colors();
            var list = rows.filter(function (r) { return r.iN && o.value(r) > 0; });
            var by = {}; list.forEach(function (r) { by[r.iN] = r; });
            var data = list.map(function (r) { return { name: r.iN, value: o.value(r) }; });
            // Class breaks weighted to the top, where most of the value is: 30th, 50th, 70th, 85th and 95th percentiles.
            var sv = data.map(function (d) { return d.value; }).sort(function (x, y) { return x - y; });
            var br = [.3, .5, .7, .85, .95].map(function (q) { return TD.niceRound(sv[Math.min(sv.length - 1, Math.floor(sv.length * q))] || 0); })
                .filter(function (v, i, a) { return v > 0 && a.indexOf(v) === i; });
            var ramp = TD.ramp(o.flow).slice(1), pieces = [];
            for (var i = 0; i <= br.length; i++) {
                var lo = i === 0 ? 0 : br[i - 1], hi = br[i], pc = { color: ramp[Math.round(i * (ramp.length - 1) / Math.max(1, br.length))] };
                if (i === 0) pc.gt = 0; else pc.gte = lo;
                if (hi != null) pc.lt = hi;
                pc.label = hi == null ? 'Over ' + TD.money(lo) : (i === 0 ? 'Under ' + TD.money(hi) : TD.money(lo) + ' – ' + TD.money(hi));
                pieces.push(pc);
            }
            var ch = panel.chart({
                tooltip: {
                    trigger: 'item', formatter: function (q) {
                        var r = by[q.name]; if (!r) return '';
                        return TD.tipHead(TD.flag(r.i2) + TD.esc(r.n)) + TD.tipRow(pieces.length ? q.color : col.ink, o.what, TD.money(o.value(r)) + (o.total ? ' · ' + TD.share(o.value(r), o.total) : '')) +
                            '<div style="color:' + col.muted + ';font-size:12px;margin-top:4px">Click for the country profile</div>';
                    }
                },
                visualMap: { type: 'piecewise', pieces: pieces, left: 8, bottom: 8, orient: 'vertical', itemWidth: 14, itemHeight: 10, itemGap: 4, textStyle: { color: col.ink2, fontSize: 11.5 }, backgroundColor: col.surface, padding: 6, borderRadius: 6 },
                series: [{
                    type: 'map', map: 'world', roam: true, showLegendSymbol: false, scaleLimit: { min: 1, max: 12 }, zoom: 1.15, center: [20, 15], data: data, selectedMode: false,
                    itemStyle: { areaColor: col.surface2, borderColor: col.axis, borderWidth: 0.5 },
                    emphasis: { label: { show: false }, itemStyle: { areaColor: TD.css('s4'), borderColor: col.ink, borderWidth: 1 } }, label: { show: false }
                }]
            });
            ch.off('click');
            ch.on('click', function (q) { var r = by[q.name]; if (r) location.href = TD.link.country(r.k); });
            panel.setData([{ label: 'ISO' }, { label: 'Country' }, { label: o.what, num: true }],
                list.map(function (r) { return [r.i3 || r.k, r.n, o.value(r)]; }).sort(function (a, b) { return b[2] - a[2]; }));
            panel.foot('Boundaries are indicative (Natural Earth) and do not imply official endorsement. Grey: no recorded trade in this period. Scroll to zoom, drag to pan.');
            return ch;
        }).catch(function (e) { panel.error(e); });
    };
})();

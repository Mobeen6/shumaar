// Shumaar: sensitivity checks for three satellite measures, for Google Earth Engine.
// Re-runs night lights, "building back in the flood zone" and city belts with the cut-offs moved
// either side of the ones on the site, so each page can say how much the headline depends on them.
//
// 1. Paste into a NEW script and click Run. The Console prints the latest night and the latest land-cover year.
// 2. In Tasks you will see 7 exports. Click Run on each (defaults are fine). They land in Google Drive / "shumaar":
//      pak_nl_sens.csv            night-light totals and newly lit area at three thresholds (slowest; start it first)
//      pak_flood_rebuild_sens.csv flood-zone building with three definitions of "flooded"
//      city_sens_<name>.tif       5 city maps (Lahore, Karachi, Rawalpindi-Islamabad, Faisalabad, Peshawar)
// 3. Send back all 7 files.

var districts = ee.FeatureCollection('projects/shumaar-514920/assets/shumaar_districts_shp');
var pak = districts.geometry().bounds().buffer(10000);
var area1 = ee.Image.pixelArea().divide(1e6);   // km2

// =====================================================================================
// A. Night lights: light total and newly lit area at three thresholds
//    Site: light = sum of radiance above 1 nW/cm2/sr x km2; growth = mean(2024-26) / mean(2012-14);
//          newly lit = above 1 nW in 2025-26 and below 0.5 nW in 2012-13.
//    Here: thresholds 0.5, 1 and 2 nW for light; (0.5, 0.3), (1, 0.5) and (2, 1) for newly lit.
// =====================================================================================
var nl = ee.ImageCollection('NASA/VIIRS/002/VNP46A2').select('Gap_Filled_DNB_BRDF_Corrected_NTL');
var proj = nl.first().projection();
var lastNight = ee.Date(nl.aggregate_max('system:time_start'));
print('Latest night:', lastNight.format('YYYY-MM-dd'));

function yearMedian(start, end) {          // median of all nights, then mean of 500 m pixels to 1 km
  return nl.filterDate(start, end).median().setDefaultProjection(proj)
    .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 16})
    .reproject({crs: 'EPSG:4326', scale: 1000});
}
var P = {
  y2012: yearMedian('2012-01-01', '2013-01-01'), y2013: yearMedian('2013-01-01', '2014-01-01'),
  y2014: yearMedian('2014-01-01', '2015-01-01'), y2024: yearMedian('2024-01-01', '2025-01-01'),
  y2025: yearMedian('2025-01-01', '2026-01-01'), y2026: yearMedian(lastNight.advance(-12, 'month'), lastNight.advance(1, 'day'))
};
var bands = [];
['y2012', 'y2013', 'y2014', 'y2024', 'y2025', 'y2026'].forEach(function(k) {
  [0.5, 1, 2].forEach(function(t) {
    var r = P[k];
    bands.push(r.updateMask(r.gt(t)).multiply(area1).rename(k + '_light_gt' + String(t).replace('.', 'p')));
  });
});
var now = P.y2025.add(P.y2026).divide(2), then = P.y2012.add(P.y2013).divide(2);
[[0.5, 0.3], [1, 0.5], [2, 1]].forEach(function(c) {
  var tag = String(c[0]).replace('.', 'p') + '_' + String(c[1]).replace('.', 'p');
  bands.push(area1.updateMask(now.gt(c[0])).rename('lit_now_' + tag));
  bands.push(area1.updateMask(now.gt(c[0]).and(then.lt(c[1]))).rename('newlit_' + tag));
});
var nlTab = ee.Image.cat(bands).reduceRegions({collection: districts, reducer: ee.Reducer.sum(), scale: 1000, tileScale: 4})
  .map(function(f) { return f.setGeometry(null).set('last_night', lastNight.format('YYYY-MM-dd')); });
Export.table.toDrive({collection: nlTab, description: 'pak_nl_sens', folder: 'shumaar', fileFormat: 'CSV'});

// =====================================================================================
// B. Building back in the flood zone: three definitions of "flooded in 2022"
//    Site: Dynamic World water at ANY image 15 Aug - 30 Sep 2022, minus JRC permanent water (>= 50%).
//    Here: water in at least 1 (site), 2 or 3 clear images; plus permanent water at >= 25% and >= 75%.
// =====================================================================================
var esri = ee.ImageCollection('projects/sat-io/open-datasets/landcover/ESRI_Global-LULC_10m_TS');
var lastYear = ee.Date(esri.aggregate_max('system:time_start')).get('year');
print('Latest Esri land-cover year:', lastYear);
function esriYear(y) {
  y = ee.Number(y);
  return esri.filterDate(ee.Date.fromYMD(y, 1, 1), ee.Date.fromYMD(y.add(1), 1, 1)).mosaic()
    .setDefaultProjection(ee.Projection('EPSG:4326').atScale(10));
}
function to30(img) {
  return img.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 64})
    .reproject({crs: 'EPSG:4326', scale: 30}).gte(0.5);
}
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterDate('2022-08-15', '2022-10-01').filterBounds(pak).select('label');
var waterN = dw.map(function(i) { return i.eq(0); }).sum();               // number of clear images showing water
var occ = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence').unmask(0);
var built22 = to30(esriYear(2022).eq(7));
var newBuilt = to30(esriYear(lastYear).eq(7)).and(built22.not());
var fb = [area1.updateMask(newBuilt).rename('newbuilt_km2')];
[[1, 50, 'n1_p50'], [2, 50, 'n2_p50'], [3, 50, 'n3_p50'], [1, 25, 'n1_p25'], [1, 75, 'n1_p75']].forEach(function(v) {
  var flood = to30(waterN.gte(v[0]).and(occ.lt(v[1])));
  fb.push(area1.updateMask(flood).rename('flood_km2_' + v[2]));
  fb.push(area1.updateMask(newBuilt.and(flood)).rename('newbuilt_in_flood_km2_' + v[2]));
});
var fbTab = ee.Image.cat(fb).reduceRegions({collection: districts, reducer: ee.Reducer.sum(), scale: 30, tileScale: 8})
  .map(function(f) { return f.setGeometry(null).set('last_year', lastYear); });
Export.table.toDrive({collection: fbTab, description: 'pak_flood_rebuild_sens', folder: 'shumaar', fileFormat: 'CSV'});

// =====================================================================================
// C. City belts: the same 30 m maps as the city panel, for five cities.
//    The belt is built afterwards in Shumaar's processing, where the merge distance
//    (90 m, 150 m on the site, 300 m) is varied.
// =====================================================================================
var gaia = ee.Image('Tsinghua/FROM-GLC/GAIA/v10').select('change_year_index');
var builtLast = to30(esriYear(lastYear).eq(7));
var crop2017 = to30(esriYear(2017).eq(5));
var b1990 = gaia.gte(29), b2000 = gaia.gte(19), b2010 = gaia.gte(9), b2018 = gaia.gte(1);
var epoch = ee.Image(0).where(builtLast, 5).where(b2018, 4).where(b2010, 3).where(b2000, 2).where(b1990, 1)
  .unmask(0).toByte().rename('epoch');
var stack = epoch.addBands(crop2017.unmask(0).toByte().rename('crop2017'))
  .addBands(builtLast.unmask(0).toByte().rename('built_last'));
[['Lahore', 74.33, 31.52, 35], ['Karachi', 67.03, 24.90, 40], ['Rawalpindi_Islamabad', 73.06, 33.65, 30],
 ['Faisalabad', 73.08, 31.42, 25], ['Peshawar', 71.53, 34.01, 25]].forEach(function(c) {
  var lat = c[2], hw = c[3];
  var dLat = hw / 111.32, dLon = hw / (111.32 * Math.cos(lat * Math.PI / 180));
  var box = ee.Geometry.Rectangle([c[1] - dLon, lat - dLat, c[1] + dLon, lat + dLat]);
  Export.image.toDrive({image: stack.clip(box), description: 'city_sens_' + c[0], folder: 'shumaar',
    region: box, crs: 'EPSG:4326', scale: 30, maxPixels: 1e9, fileFormat: 'GeoTIFF'});
});

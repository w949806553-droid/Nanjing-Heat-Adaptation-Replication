// =============================================================================
// G03 / M04 / R2-07: RECONSTRUCTED 2025 Six-Scene Landsat 8/9 C2 L2 Recompute
// =============================================================================
// VERSION          : v1.2.1 (2026-11-28, Beijing Time)
// PROVENANCE LABEL : RECONSTRUCTED_NOT_ORIGINAL (historical GEE script unrecovered)
// REVIEW TARGET    : Reviewer 2 Comment 7 (R2-07) & Comment 11a (R2-11a)
//
// MINIMAL PATCHES IN v1.2 (v1.1 preserved untouched):
//   1. Explicit NoData encoding via `formatOptions: { noData: -9999 }` on BOTH
//      Core (float32) and QC (int16) GeoTIFF exports:
//        - Core: masked pixels written as -9999.0 with GeoTIFF NoData = -9999
//          (console min/max stats run on MASKED image prior to export).
//        - QC: all valid zero-observation counts and false flags are encoded
//          as integer `0`, strictly separated from GeoTIFF NoData = -9999.
//   2. Strictly decoupled optical band masks:
//        - NDVI uses ONLY SR_B4 (Red) & SR_B5 (NIR) validity/physical bounds.
//        - NDBI uses ONLY SR_B5 (NIR) & SR_B6 (SWIR1) validity/physical bounds.
//        - Diagnostic QC bands are split into NDVI-specific vs NDBI-specific
//          counts so an unrelated band never causes artificial observation loss.
//   3. Hard pre-export gate on exact six LANDSAT_PRODUCT_IDs and scene count:
//      `Export.*` tasks are registered ONLY when `PRE_EXPORT_SCENE_GATE == true`
//      (count == 6, distinct == 6, missing == 0, extra == 0) AND the author
//      explicitly sets `AUTHOR_APPROVED_TO_EXPORT = true` after console review.
//   4. WorldCover 2021 scope note: downstream overlay uses ESA WorldCover 2021
//      strictly for land-cover composition diagnostics (water, tree, built-up,
//      etc.); WorldCover 2021 does NOT contain an independent shadow class.
//   5. UNCHANGED from v1.1: EPSG:32650, crsTransform [30,0,649620,0,-30,3570030],
//      projected region [649620,3526980,711570,3570030] (no scale/dimensions),
//      locked 6 Product IDs, Track-1 LST QA, common-support gate & S02 formula.
// =============================================================================

// 0. AUTHOR EXECUTION SAFETY SWITCH
// Step 1: Run script with `false` to inspect Console QA1 (Scene Gate) & ranges.
// Step 2: ONLY if `PRE_EXPORT_SCENE_GATE_PASS is 1 or true` AND author approves export,
//         change to `true`, re-run, and trigger the 3 tasks in the Tasks tab.
var AUTHOR_APPROVED_TO_EXPORT = false;
var EXPORT_FOLDER = "Nanjing_heat_replication";

// 1. EXACT SIX LOCKED 2025 LANDSAT_PRODUCT_IDs (UNCHANGED)
// Source: specifications/landsat_2025_scene_manifest.csv
var LOCKED_PRODUCT_IDS = [
  'LC08_L2SP_120038_20250828_20250903_02_T1',  // DOY 240, cloud 1.17%
  'LC09_L2SP_120038_20250703_20250704_02_T1',  // DOY 184, cloud 0.73%
  'LC09_L2SP_120038_20250719_20250724_02_T1',  // DOY 200, cloud 30.84%
  'LC09_L2SP_120038_20250804_20250805_02_T1',  // DOY 216, cloud 3.09%
  'LC09_L2SP_120038_20250820_20250822_02_T1',  // DOY 232, cloud 17.73%
  'LC09_L2SP_120038_20250905_20250908_02_T1'   // DOY 248, cloud 0.33%
];

// 2. EXACT PROJECTED EXPORT FOOTPRINT, AFFINE TRANSFORM & NODATA CONSTANTS
// Matches frozen nanjing_main6_landsat_core_2025_stqa5K_v1.tif (UNCHANGED):
//   bounds       = [649620, 3526980, 711570, 3570030]
//   crsTransform = [30, 0, 649620, 0, -30, 3570030]
//   post-export QA target shape = 2065 x 1435 pixels (NOT an export parameter)
var TARGET_CRS = 'EPSG:32650';
var TARGET_TRANSFORM = [30, 0, 649620, 0, -30, 3570030];
var EXPORT_REGION_32650 = ee.Geometry.Rectangle(
  [649620, 3526980, 711570, 3570030],
  TARGET_CRS,
  false
);

// Explicit NoData sentinels (strictly outside valid LST, [-1,1] index, and >=0 QC ranges)
var CORE_NODATA = -9999;   // Float32 NoData for LST_C_MEDIAN_RECON, NDVI_MEDIAN_CLEAN, NDBI_MEDIAN_CLEAN
var QC_NODATA = -9999;     // Int16 NoData for QC raster; integer 0 strictly means zero observations / false

// Optional user-uploaded 6-district ROI asset for console diagnostics only (keep null for full box)
var OPTIONAL_ROI_ASSET = null;
var diagGeometry = OPTIONAL_ROI_ASSET
  ? ee.FeatureCollection(OPTIONAL_ROI_ASSET).geometry()
  : EXPORT_REGION_32650;

// Denominator guard threshold (strictly positive; with 0 < SR <= 1, denom > 0 automatically)
var DENOM_EPS = 1e-4;

// 3. LOAD SCENES & RUN HARD PRE-EXPORT SCENE-SET GATE
var l8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .filter(ee.Filter.inList('LANDSAT_PRODUCT_ID', LOCKED_PRODUCT_IDS));
var l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')
  .filter(ee.Filter.inList('LANDSAT_PRODUCT_ID', LOCKED_PRODUCT_IDS));
var rawCol = l8.merge(l9).sort('DATE_ACQUIRED');

var matchedIds = ee.List(rawCol.aggregate_array('LANDSAT_PRODUCT_ID'));
var expectedIds = ee.List(LOCKED_PRODUCT_IDS);
var distinctMatchedCount = matchedIds.distinct().size();
var missingIds = expectedIds.removeAll(matchedIds);
var extraIds = matchedIds.removeAll(expectedIds);

var sceneGatePass = rawCol.size().eq(6)
  .and(distinctMatchedCount.eq(6))
  .and(missingIds.size().eq(0))
  .and(extraIds.size().eq(0));

print('=== HARD PRE-EXPORT GATE: QA1 SCENE-SET EXACTNESS ===');
print('PRE_EXPORT_SCENE_GATE_PASS (MUST BE 1 or true):', sceneGatePass);
print('Matched scene count (MUST equal 6):', rawCol.size());
print('Distinct Product ID count (MUST equal 6):', distinctMatchedCount);
print('Missing Product IDs (MUST be empty []):', missingIds);
print('Extra Product IDs (MUST be empty []):', extraIds);
print('Matched LANDSAT_PRODUCT_IDs (sorted by date):', matchedIds);
print('Matched Acquisition Dates:', rawCol.aggregate_array('DATE_ACQUIRED'));

// 4. PER-SCENE QA1 + DECOUPLED TWO-BAND PHYSICAL SR MASKING
function processSceneQA1AndSR(img) {
  // --- A. QA_PIXEL mask (matches 93_build_thermal_input_final_v1.py) ---
  // Exclude Bit 0 Fill, Bit 1 Dilated Cloud, Bit 2 Cirrus,
  //         Bit 3 Cloud, Bit 4 Cloud Shadow, Bit 5 Snow
  var qaPixelValid = img.select('QA_PIXEL').bitwiseAnd(
    (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)
  ).eq(0);

  // --- B. QA_RADSAT mask ---
  // USGS Landsat 8/9 C2 L2 QA_RADSAT: Bits 0-6/8 band saturation, Bit 11 terrain occlusion.
  // Historical QA1 consistency is verified empirically via Track 1 post-export, not assumed.
  var qaRadsatValid = img.select('QA_RADSAT').eq(0);

  // --- C. Thermal ST_QA <= 5.0 K mask (QA1 rule; no cloud-distance filter) ---
  var stQaK = img.select('ST_QA').multiply(0.01);
  var stQaValid = stQaK.lte(5.0)
    .and(img.select('ST_B10').mask())
    .and(img.select('ST_QA').mask());

  // Combined QA1 reference thermal mask
  var qa1Mask = qaPixelValid.and(qaRadsatValid).and(stQaValid);

  // --- D. Track 1: Reconstructed QA1 LST_C for empirical alignment & mask QA ---
  var lstC = img.select('ST_B10')
    .multiply(0.00341802).add(149.0).subtract(273.15)
    .updateMask(qa1Mask)
    .rename('LST_C');

  // --- E. Optical Surface Reflectance (USGS C2 L2: DN * 0.0000275 - 0.2) ---
  var b4Raw = img.select('SR_B4');
  var b5Raw = img.select('SR_B5');
  var b6Raw = img.select('SR_B6');

  var srB4 = b4Raw.multiply(0.0000275).add(-0.2); // Red
  var srB5 = b5Raw.multiply(0.0000275).add(-0.2); // NIR
  var srB6 = b6Raw.multiply(0.0000275).add(-0.2); // SWIR1

  // Decoupled two-band finite masks (NO cross-band contamination)
  var ndviSrFinite = b4Raw.mask().unmask(0, false).and(b5Raw.mask().unmask(0, false)); // NDVI: B4 & B5 ONLY
  var ndbiSrFinite = b5Raw.mask().unmask(0, false).and(b6Raw.mask().unmask(0, false)); // NDBI: B5 & B6 ONLY

  // Per-band physical reflectance validity: 0 < SR <= 1.0 (NO post-hoc clipping)
  var b4Pos = srB4.gt(0.0); var b4Le1 = srB4.lte(1.0); var b4Phys = b4Pos.and(b4Le1);
  var b5Pos = srB5.gt(0.0); var b5Le1 = srB5.lte(1.0); var b5Phys = b5Pos.and(b5Le1);
  var b6Pos = srB6.gt(0.0); var b6Le1 = srB6.lte(1.0); var b6Phys = b6Pos.and(b6Le1);

  var ndviDenom = srB5.add(srB4);
  var ndbiDenom = srB6.add(srB5);

  var ndviValidMask = qa1Mask.and(ndviSrFinite).and(b4Phys).and(b5Phys).and(ndviDenom.gt(DENOM_EPS));
  var ndbiValidMask = qa1Mask.and(ndbiSrFinite).and(b5Phys).and(b6Phys).and(ndbiDenom.gt(DENOM_EPS));

  // Track 2: Primary Clean Spectral Indices (strictly in [-1, 1] by construction)
  var ndviClean = srB5.subtract(srB4).divide(ndviDenom)
    .updateMask(ndviValidMask)
    .rename('NDVI_CLEAN');

  var ndbiClean = srB6.subtract(srB5).divide(ndbiDenom)
    .updateMask(ndbiValidMask)
    .rename('NDBI_CLEAN');

  // --- F. Index-Specific Diagnostic Flags (Strictly Decoupled NDVI vs NDBI) ---
  // Every observation dropped from QA1-valid LST is attributed strictly to the
  // two optical bands used by that index (B4/B5 for NDVI; B5/B6 for NDBI).
  // Exclusive reason precedence: missing > nonpositive > >1 > denominator low.
  var diagNdviMissing = qa1Mask.and(ndviSrFinite.not())
    .rename('DIAG_NDVI_SR_MISSING').toInt16();
  var diagNdviNonPos = qa1Mask.and(ndviSrFinite).and(b4Pos.not().or(b5Pos.not()))
    .rename('DIAG_NDVI_SR_NONPOS').toInt16();
  var diagNdviGt1 = qa1Mask.and(ndviSrFinite).and(b4Pos).and(b5Pos).and(b4Le1.not().or(b5Le1.not()))
    .rename('DIAG_NDVI_SR_GT1').toInt16();
  var diagNdviDenomLow = qa1Mask.and(ndviSrFinite).and(b4Phys).and(b5Phys)
    .and(ndviDenom.lte(DENOM_EPS))
    .rename('DIAG_NDVI_DENOM_LOW').toInt16();

  var diagNdbiMissing = qa1Mask.and(ndbiSrFinite.not())
    .rename('DIAG_NDBI_SR_MISSING').toInt16();
  var diagNdbiNonPos = qa1Mask.and(ndbiSrFinite).and(b5Pos.not().or(b6Pos.not()))
    .rename('DIAG_NDBI_SR_NONPOS').toInt16();
  var diagNdbiGt1 = qa1Mask.and(ndbiSrFinite).and(b5Pos).and(b6Pos).and(b5Le1.not().or(b6Le1.not()))
    .rename('DIAG_NDBI_SR_GT1').toInt16();
  var diagNdbiDenomLow = qa1Mask.and(ndbiSrFinite).and(b5Phys).and(b6Phys)
    .and(ndbiDenom.lte(DENOM_EPS))
    .rename('DIAG_NDBI_DENOM_LOW').toInt16();

  return ee.Image.cat([
    lstC,
    ndviClean,
    ndbiClean,
    diagNdviMissing,
    diagNdviNonPos,
    diagNdviGt1,
    diagNdviDenomLow,
    diagNdbiMissing,
    diagNdbiNonPos,
    diagNdbiGt1,
    diagNdbiDenomLow
  ]).copyProperties(img, ['LANDSAT_PRODUCT_ID', 'LANDSAT_SCENE_ID', 'DATE_ACQUIRED', 'CLOUD_COVER']);
}

var processed = rawCol.map(processSceneQA1AndSR);

// 5. PER-PIXEL WARM-SEASON MEDIAN AT 30 m (NEVER median-reflectance-then-ratio)
var lstMedianRecon = processed.select('LST_C').median().rename('LST_C_MEDIAN_RECON');
var ndviMedianClean = processed.select('NDVI_CLEAN').median().rename('NDVI_MEDIAN_CLEAN');
var ndbiMedianClean = processed.select('NDBI_CLEAN').median().rename('NDBI_MEDIAN_CLEAN');

// Masked Core image (used for console min/max check; exported with formatOptions.noData = -9999)
var coreMasked = ee.Image.cat([
  lstMedianRecon,
  ndviMedianClean,
  ndbiMedianClean
]).toFloat();

// 13-band Int16 QC image: `0` strictly means zero observations / flag false;
// NoData tag is explicitly set to -9999 via formatOptions so 0 is never confused with NoData.
var validObsLst = processed.select('LST_C').count().unmask(0, false).toInt16().rename('VALID_OBS_LST');
var validObsNdvi = processed.select('NDVI_CLEAN').count().unmask(0, false).toInt16().rename('VALID_OBS_NDVI_CLEAN');
var validObsNdbi = processed.select('NDBI_CLEAN').count().unmask(0, false).toInt16().rename('VALID_OBS_NDBI_CLEAN');

var ndviMissingObs = processed.select('DIAG_NDVI_SR_MISSING').sum().unmask(0, false).toInt16().rename('NDVI_SR_MISSING_OBS_COUNT');
var ndviNonPosObs = processed.select('DIAG_NDVI_SR_NONPOS').sum().unmask(0, false).toInt16().rename('NDVI_SR_NONPOS_OBS_COUNT');
var ndviGt1Obs = processed.select('DIAG_NDVI_SR_GT1').sum().unmask(0, false).toInt16().rename('NDVI_SR_GT1_OBS_COUNT');
var ndviDenomLowObs = processed.select('DIAG_NDVI_DENOM_LOW').sum().unmask(0, false).toInt16().rename('NDVI_DENOM_LOW_OBS_COUNT');

var ndbiMissingObs = processed.select('DIAG_NDBI_SR_MISSING').sum().unmask(0, false).toInt16().rename('NDBI_SR_MISSING_OBS_COUNT');
var ndbiNonPosObs = processed.select('DIAG_NDBI_SR_NONPOS').sum().unmask(0, false).toInt16().rename('NDBI_SR_NONPOS_OBS_COUNT');
var ndbiGt1Obs = processed.select('DIAG_NDBI_SR_GT1').sum().unmask(0, false).toInt16().rename('NDBI_SR_GT1_OBS_COUNT');
var ndbiDenomLowObs = processed.select('DIAG_NDBI_DENOM_LOW').sum().unmask(0, false).toInt16().rename('NDBI_DENOM_LOW_OBS_COUNT');

var lstOnlyDropNdvi = validObsLst.gt(0).and(validObsNdvi.eq(0)).toInt16().rename('LST_VALID_NDVI_ZERO_FLAG');
var lstOnlyDropNdbi = validObsLst.gt(0).and(validObsNdbi.eq(0)).toInt16().rename('LST_VALID_NDBI_ZERO_FLAG');

var exportQc = ee.Image.cat([
  validObsLst,
  validObsNdvi,
  validObsNdbi,
  ndviMissingObs,
  ndviNonPosObs,
  ndviGt1Obs,
  ndviDenomLowObs,
  ndbiMissingObs,
  ndbiNonPosObs,
  ndbiGt1Obs,
  ndbiDenomLowObs,
  lstOnlyDropNdvi,
  lstOnlyDropNdbi
]).toInt16();

// 6. IN-CONSOLE SANITY CHECKS (RUNS ON MASKED CORE SO -9999 NEVER POLLUTES MIN/MAX)
var coreStats = coreMasked.reduceRegion({
  reducer: ee.Reducer.minMax().combine({reducer2: ee.Reducer.count(), sharedInputs: true}),
  geometry: diagGeometry,
  crs: TARGET_CRS,
  crsTransform: TARGET_TRANSFORM,
  maxPixels: 1e9,
  bestEffort: false
});
print('=== CONSOLE CHECK: 30 m MASKED CORE MIN/MAX/COUNT (NDVI & NDBI MUST BE IN [-1, 1]) ===', coreStats);

var dropStats = ee.Image.cat([lstOnlyDropNdvi, lstOnlyDropNdbi]).reduceRegion({
  reducer: ee.Reducer.sum(),
  geometry: diagGeometry,
  crs: TARGET_CRS,
  crsTransform: TARGET_TRANSFORM,
  maxPixels: 1e9,
  bestEffort: false
});
print('=== CONSOLE CHECK: PIXELS VALID IN LST BUT 0-OBS IN CLEAN NDVI/NDBI ===', dropStats);

// 7. HARD-GATED EXPORT REGISTRATION
// Tasks are registered ONLY IF:
//   (a) PRE_EXPORT_SCENE_GATE_PASS evaluates to 1 or true (6 exact Product IDs), AND
//   (b) AUTHOR_APPROVED_TO_EXPORT is explicitly set to true by the author.
// STRICT RULE: Pass ONLY `crs`, `crsTransform`, `region`, and `formatOptions.noData`.
// NEVER pass `scale` or `dimensions` alongside `crsTransform`.
var manifestFc = ee.FeatureCollection(rawCol.toList(rawCol.size()).map(function(element) {
  var img = ee.Image(element);
  return ee.Feature(null, {
    LANDSAT_PRODUCT_ID: img.get('LANDSAT_PRODUCT_ID'),
    LANDSAT_SCENE_ID: img.get('LANDSAT_SCENE_ID'),
    SPACECRAFT_ID: img.get('SPACECRAFT_ID'),
    DATE_ACQUIRED: img.get('DATE_ACQUIRED'),
    CLOUD_COVER: img.get('CLOUD_COVER'),
    WRS_PATH: img.get('WRS_PATH'),
    WRS_ROW: img.get('WRS_ROW'),
    COLLECTION_CATEGORY: img.get('COLLECTION_CATEGORY'),
    PROCESSING_LEVEL: img.get('PROCESSING_LEVEL'),
    SCRIPT_PROVENANCE: 'RECONSTRUCTED_v1_2_1_20261128'
  });
}));

sceneGatePass.evaluate(function(passed, error) {
  // ee.Number.and returns 0 or 1; accept only 1 or true, never arbitrary truthiness.
  if (error || (passed !== 1 && passed !== true)) {
    print('Scene gate result/error:', passed, error);
    print('*** EXPORT BLOCKED: PRE_EXPORT_SCENE_GATE_PASS FAILED (expected exact 6 locked Product IDs). DO NOT EXPORT. ***');
    return;
  }
  print('PRE_EXPORT_SCENE_GATE_PASS verified as PASS (1 or true) (exact 6 locked scenes).');

  if (!AUTHOR_APPROVED_TO_EXPORT) {
    print('Dry-run complete. No Export tasks registered because AUTHOR_APPROVED_TO_EXPORT is false.');
    print('After inspecting Console QA checks, set AUTHOR_APPROVED_TO_EXPORT = true and re-run to register the 3 Export tasks.');
    return;
  }

  Export.image.toDrive({
    image: coreMasked.unmask(CORE_NODATA, false).toFloat(),
    description: 'R3_RECONSTRUCTED_2025_SixScene_SR_Core_v1_2_1',
    folder: EXPORT_FOLDER,
    fileNamePrefix: 'R3_RECONSTRUCTED_2025_SixScene_SR_Core_v1_2_1',
    region: EXPORT_REGION_32650,
    crs: TARGET_CRS,
    crsTransform: TARGET_TRANSFORM,
    maxPixels: 1e13,
    fileFormat: 'GeoTIFF',
    formatOptions: { noData: CORE_NODATA }
  });

  Export.image.toDrive({
    image: exportQc,
    description: 'R3_RECONSTRUCTED_2025_SixScene_SR_QC_v1_2_1',
    folder: EXPORT_FOLDER,
    fileNamePrefix: 'R3_RECONSTRUCTED_2025_SixScene_SR_QC_v1_2_1',
    region: EXPORT_REGION_32650,
    crs: TARGET_CRS,
    crsTransform: TARGET_TRANSFORM,
    maxPixels: 1e13,
    fileFormat: 'GeoTIFF',
    formatOptions: { noData: QC_NODATA }
  });

  Export.table.toDrive({
    collection: manifestFc,
    description: 'R3_RECONSTRUCTED_2025_SixScene_Runtime_Manifest_v1_2_1',
    folder: EXPORT_FOLDER,
    fileFormat: 'CSV'
  });

  print('3 Export tasks registered in Tasks tab (Core GeoTIFF NoData=-9999, QC GeoTIFF NoData=-9999 with 0=zero-obs, Runtime Manifest CSV).');
});

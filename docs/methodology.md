# Methodology and evaluation

## Scene selection and study area

The study area is the rectangle `[71.30, 51.04, 71.58, 51.23]` in WGS84 longitude/latitude order. The selection rule was defined before modelling. We searched Landsat 8/9 Collection 2 Level-2 scenes between 15 June and 15 August 2023, kept L2SP scenes with a footprint covering all four corners, and ranked by whole-scene cloud cover and item ID. The selected Landsat 8 overpass was on 11 July 2023. The [candidate table](../prototype/data/catalog_search_candidates.csv), [source manifest](../prototype/data/source_manifest.json), and [STAC item metadata](../prototype/data/stac_item.json) record its provenance.

## Preprocessing and features

The pipeline uses product scale and offset metadata. The surface temperature digital numbers are converted to Celsius through `DN × 0.00341802 + 149 − 273.15`. The quality masks remove fill, dilated cloud, cirrus, cloud, cloud shadow, snow, saturated pixels, high aerosols, invalid values, and surface-temperature uncertainty above 3 K. Water is retained. Of 460,261 pixels within the study rectangle, 302,551 had both usable optical data and a valid temperature label.

The predictors are blue, green, red, near-infrared, SWIR1 and SWIR2 surface reflectance, plus NDVI, NDBI and NDWI. Temperature and quality bands, coordinates and sample IDs are excluded from model features. The model uses coordinates to define the split and produce maps.

## Evaluation protocol

The 150 m sampling grid yields 12,081 observations. We allocate 2 km groups using fixed grouped splits, with seed 42 for the outer split and 43 for the inner split. The 300 m exclusion buffer removes points around held-out observations. The [split audit](../prototype/results/split_audit.json) verifies unique sample locations, disjoint retained blocks and minimum pairwise separation.

The candidates are a training-mean baseline, standardized Ridge with alpha 10, and a Random Forest with 160 trees, maximum depth 16, minimum leaf size 5 and seed 42. The RF was selected by validation RMSE and evaluated on the fixed test split without refitting on validation. The [model record](../prototype/results/model_selection.json) lists the settings. The [block-level errors](../prototype/results/test_metrics_by_block.csv) show local variation that aggregate metrics can hide.

The [GeoTIFF outputs](../prototype/results/) use the crop grid. The observed and estimated rasters cover the study area, and the residual raster has values at held-out test points. The Landsat-derived target has a coarser native thermal resolution than the raster grid. Assessment on additional dates and independent measurements is needed to characterize transfer beyond this image.

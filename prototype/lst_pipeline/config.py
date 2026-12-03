"""Fixed pilot configuration, band contract and primary sources."""

CONFIG = {
    'stac_api': 'https://planetarycomputer.microsoft.com/api/stac/v1',
    'collection': 'landsat-c2-l2',
    'item_id': 'LC08_L2SP_155024_20230711_02_T1',
    'search_period': '2023-06-15T00:00:00Z/2023-08-15T23:59:59Z',
    'bbox_wgs84': [71.30, 51.04, 71.58, 51.23],
    'seed': 42,
    'sample_stride_pixels': 5,
    'block_size_m': 2000,
    'buffer_m': 300,
    'test_fraction_blocks': 0.20,
    'validation_fraction_remaining_blocks': 0.25,
    'max_st_uncertainty_k': 3.0,
    'rf_n_estimators': 160,
    'rf_max_depth': 16,
    'rf_min_samples_leaf': 5,
}

BANDS = ['blue', 'green', 'red', 'nir08', 'swir16', 'swir22',
         'lwir11', 'qa_pixel', 'qa_radsat', 'qa_aerosol', 'qa']

FEATURES = ['blue', 'green', 'red', 'nir08', 'swir16', 'swir22', 'NDVI', 'NDBI', 'NDWI']

SOURCES = {
    'Planetary Computer STAC': 'https://planetarycomputer.microsoft.com/docs/quickstarts/reading-stac/',
    'USGS scale factors': 'https://www.usgs.gov/faqs/how-do-i-use-a-scale-factor-landsat-level-2-science-products',
    'USGS QA': 'https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands',
    'USGS product caveats': 'https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature',
    'Spatial grouped split': 'https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html',
    'Windowed raster reading': 'https://rasterio.readthedocs.io/en/stable/topics/windowed-rw.html',
}

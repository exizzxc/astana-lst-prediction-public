"""Data functions for the Astana LST pilot."""
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import numpy as np
import pandas as pd
import requests
import planetary_computer
import rasterio
from rasterio.windows import from_bounds, Window
from rasterio.warp import transform_bounds
from pyproj import Transformer
from .config import CONFIG, BANDS, FEATURES
from .utils import write_json, sha256_file


def get_json(url, params=None):
    # No account, API key, or Earth Engine project is used.
    response = requests.get(url, params=params, timeout=(15, 60))
    response.raise_for_status()
    return response.json()


def fetch_crop(root, config=CONFIG, force=False):
    root = Path(root)
    data_dir = root / 'data'
    data_dir.mkdir(parents=True, exist_ok=True)
    crop = data_dir / 'landsat_crop_raw.tif'
    manifest_path = data_dir / 'source_manifest.json'
    if crop.exists() and manifest_path.exists() and not force:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if manifest['item_id'] != config['item_id'] or manifest['bbox_wgs84'] != config['bbox_wgs84']:
            raise ValueError('Cached crop differs from CONFIG. Use a new working folder or force=True.')
        if sha256_file(crop) != manifest['crop_sha256']:
            raise ValueError('Cached raster checksum failed; restore the original data.')
        print('Using verified local satellite crop:', manifest['item_id'])
        return crop, manifest

    item_url = f"{config['stac_api']}/collections/{config['collection']}/items/{config['item_id']}"
    item = get_json(item_url)
    props = item['properties']
    if props.get('platform') not in ('landsat-8', 'landsat-9') or props.get('landsat:correction') != 'L2SP':
        raise ValueError('Expected Landsat 8/9 L2SP with surface temperature.')
    if any(b not in item['assets'] for b in BANDS):
        raise ValueError('The STAC item lacks a required band.')
    write_json(data_dir / 'stac_item.json', item)  # Unsigned, public STAC metadata.
    env = {
        'GDAL_DISABLE_READDIR_ON_OPEN': 'EMPTY_DIR',
        'GDAL_HTTP_MAX_RETRY': '2', 'GDAL_HTTP_RETRY_DELAY': '1',
        'GDAL_HTTP_CONNECTTIMEOUT': '15', 'GDAL_HTTP_TIMEOUT': '60',
    }
    # Honor an existing trusted CA bundle; certificate verification stays enabled.
    ca_file = os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE')
    if ca_file and Path(ca_file).is_file():
        env.update(CURL_CA_BUNDLE=ca_file, GDAL_CURL_CA_BUNDLE=ca_file, SSL_CERT_FILE=ca_file)
    arrays = []
    profile = None
    reference = None
    with rasterio.Env(**env):
        for name in BANDS:
            # Short-lived public data signatures are kept only in memory.
            signed_href = planetary_computer.sign(item['assets'][name]['href'])
            with rasterio.open(signed_href) as src:
                if reference is None:
                    reference = (src.crs, src.transform, src.width, src.height)
                    bounds = transform_bounds('EPSG:4326', src.crs, *config['bbox_wgs84'], densify_pts=21)
                    fractional = from_bounds(*bounds, transform=src.transform)
                    col0, row0 = int(np.floor(fractional.col_off)), int(np.floor(fractional.row_off))
                    col1 = int(np.ceil(fractional.col_off + fractional.width))
                    row1 = int(np.ceil(fractional.row_off + fractional.height))
                    window = Window(col0, row0, col1-col0, row1-row0)
                    if col0 < 0 or row0 < 0 or col1 > src.width or row1 > src.height:
                        raise ValueError('AOI is outside the raster extent; choose another scene.')
                    profile = src.profile.copy()
                    profile.update(driver='GTiff', height=row1-row0, width=col1-col0,
                                   transform=src.window_transform(window), count=len(BANDS),
                                   dtype='uint16', nodata=0, compress='deflate', predictor=2,
                                   tiled=True, blockxsize=256, blockysize=256)
                elif (src.crs, src.transform, src.width, src.height) != reference:
                    raise ValueError(f'Grid mismatch for {name}; do not merge unaligned arrays.')
                values = src.read(1, window=window)
                if values.shape != (profile['height'], profile['width']):
                    raise ValueError(f'Unexpected crop size for {name}')
                arrays.append(values.astype('uint16'))
            print('Downloaded AOI band:', name, flush=True)
    temporary = crop.with_suffix('.partial.tif')
    with rasterio.open(temporary, 'w', **profile) as dst:
        dst.write(np.stack(arrays))
        for number, name in enumerate(BANDS, 1):
            dst.set_band_description(number, name)
        dst.update_tags(item_id=item['id'], acquisition_utc=props['datetime'], data_kind='unscaled_DN')
    temporary.replace(crop)
    manifest = {
        'item_id': item['id'], 'collection': item['collection'], 'stac_item_url': item_url,
        'acquisition_utc': props['datetime'], 'platform': props['platform'],
        'scene_cloud_cover_percent': props.get('eo:cloud_cover'),
        'bbox_wgs84': config['bbox_wgs84'], 'bands': BANDS,
        'crs': str(profile['crs']), 'transform': list(profile['transform'])[:6],
        'width': profile['width'], 'height': profile['height'], 'grid_spacing_m': 30,
        'thermal_native_resolution_m': 100,
        'crop_sha256': sha256_file(crop),
        'retrieved_utc': datetime.now(timezone.utc).isoformat(),
        'assets_unsigned': {b: item['assets'][b]['href'] for b in BANDS},
        'scaling': {b: item['assets'][b].get('raster:bands', [{}])[0] for b in BANDS},
        'selection': 'Lowest whole-scene eo:cloud_cover among Landsat 8/9 L2SP candidates whose STAC footprint contains the four AOI corners; then item ID. Selection made before modelling.',
        'search_period': config['search_period'],
        'scope': 'Rectangular pilot AOI covering central Astana and surroundings, not the administrative city boundary.',
    }
    write_json(manifest_path, manifest)
    return crop, manifest


def normalized_difference(a, b):
    denominator = a + b
    return np.divide(a-b, denominator, out=np.full(a.shape, np.nan, dtype='float32'),
                     where=np.abs(denominator) > 1e-6)


def prepare_arrays(crop, config=CONFIG):
    with rasterio.open(crop) as src:
        if list(src.descriptions) != BANDS:
            raise ValueError('Band descriptions do not match expected raw stack.')
        raw = dict(zip(BANDS, src.read()))
        profile = src.profile.copy()
        transform, crs = src.transform, src.crs
    if not crs or not crs.is_projected or crs.linear_units != 'metre':
        raise ValueError('Spatial splitting requires projected metre coordinates.')
    if not np.allclose([transform.a, transform.e, transform.b, transform.d], [30, -30, 0, 0]):
        raise ValueError('Expected a north-up 30 m Landsat grid.')
    shape = raw['lwir11'].shape
    rows, cols = np.indices(shape)
    xx = transform.c + (cols + .5) * transform.a
    yy = transform.f + (rows + .5) * transform.e
    lon, lat = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True).transform(xx, yy)
    west, south, east, north = config['bbox_wgs84']
    inside = (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)
    pixel_qa = raw['qa_pixel']
    clear = (pixel_qa & sum(1 << b for b in range(6))) == 0
    unsaturated = raw['qa_radsat'] == 0
    aerosol_ok = ((raw['qa_aerosol'] & 1) == 0) & (((raw['qa_aerosol'] >> 6) & 3) < 3)
    valid_sr = np.logical_and.reduce([raw[b] > 0 for b in BANDS[:6]])
    optical_mask = inside & clear & unsaturated & aerosol_ok & valid_sr
    features = {b: raw[b].astype('float32') * .0000275 - .2 for b in BANDS[:6]}
    features['NDVI'] = normalized_difference(features['nir08'], features['red'])
    features['NDBI'] = normalized_difference(features['swir16'], features['nir08'])
    features['NDWI'] = normalized_difference(features['green'], features['nir08'])
    all_finite = np.logical_and.reduce([np.isfinite(features[b]) for b in FEATURES])
    optical_mask &= all_finite
    lst_c = raw['lwir11'].astype('float32') * .00341802 + 149.0 - 273.15
    st_uncertainty = raw['qa'].astype('float32') * .01
    target_mask = (raw['lwir11'] > 0) & (st_uncertainty <= config['max_st_uncertainty_k'])
    valid = optical_mask & target_mask & np.isfinite(lst_c)
    qa = {
        'raster_pixels': int(inside.size), 'pixels_inside_bbox': int(inside.sum()),
        'inside_and_clear': int((inside & clear).sum()),
        'inside_clear_unsaturated': int((inside & clear & unsaturated).sum()),
        'usable_optical_pixels': int(optical_mask.sum()),
        'usable_labelled_pixels': int(valid.sum()),
        'usable_labelled_fraction_in_bbox': float(valid.sum() / max(1, inside.sum())),
        'QA_PIXEL_excluded_bits': list(range(6)),
        'QA_RADSAT_policy': 'Keep zero only',
        'aerosol_policy': 'Exclude fill bit and high aerosol; climatology/low/medium retained.',
        'water_policy': 'Water retained; the river/lakes are part of the pilot landscape.',
        'ST_QA_max_k': config['max_st_uncertainty_k'],
        'label_filter': 'Product validity and uncertainty only; no hot/cold target trimming.',
    }
    if valid.sum() < 1000:
        raise ValueError('Too few usable pixels; inspect QA and scene coverage before modelling.')
    return {'features': features, 'lst_c': lst_c, 'st_uncertainty_k': st_uncertainty,
            'valid': valid, 'optical_mask': optical_mask, 'x': xx, 'y': yy, 'lon': lon,
            'lat': lat, 'profile': profile, 'qa': qa}


def build_dataset(arrays, manifest, root, config=CONFIG):
    stride = config['sample_stride_pixels']
    lattice = np.zeros(arrays['valid'].shape, dtype=bool)
    lattice[stride//2::stride, stride//2::stride] = True
    rr, cc = np.where(lattice & arrays['valid'])
    values = {f: arrays['features'][f][rr, cc] for f in FEATURES}
    values.update(row=rr, col=cc, x_m=arrays['x'][rr, cc], y_m=arrays['y'][rr, cc],
                  lon=arrays['lon'][rr, cc], lat=arrays['lat'][rr, cc],
                  lst_c=arrays['lst_c'][rr, cc], st_uncertainty_k=arrays['st_uncertainty_k'][rr, cc])
    df = pd.DataFrame(values)
    df['sample_id'] = [f"{manifest['item_id']}:{r}:{c}" for r, c in zip(rr, cc)]
    df['acquisition_utc'] = manifest['acquisition_utc']
    block_x = np.floor(df['x_m'] / config['block_size_m']).astype(int)
    block_y = np.floor(df['y_m'] / config['block_size_m']).astype(int)
    df['block_id'] = block_x.astype(str) + '_' + block_y.astype(str)
    if df['block_id'].nunique() < 15:
        raise ValueError('Need at least 15 spatial blocks for this pilot split.')
    if df['sample_id'].duplicated().any() or df[['x_m', 'y_m']].duplicated().any():
        raise ValueError('Duplicate samples or locations found.')
    assert not any(f in FEATURES for f in ['lst_c', 'lwir11', 'qa', 'st_uncertainty_k', 'sample_id'])
    df.to_csv(Path(root) / 'data' / 'samples_before_split.csv', index=False)
    return df

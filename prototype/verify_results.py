"""Audit saved data/results independently without retraining or using the network."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
import rasterio
from scipy.spatial import cKDTree

root=Path(__file__).resolve().parent
manifest=json.loads((root/'data/source_manifest.json').read_text())
assert hashlib.sha256((root/'data/landsat_crop_raw.tif').read_bytes()).hexdigest()==manifest['crop_sha256']
df=pd.read_csv(root/'data/samples_with_split.csv')
assert df.sample_id.is_unique and not df[['x_m','y_m']].duplicated().any()
for a,b in [('train','validation'),('train','test'),('validation','test')]:
    aa,bb=df[df.split==a],df[df.split==b]
    assert not set(aa.block_id)&set(bb.block_id)
    assert cKDTree(bb[['x_m','y_m']]).query(aa[['x_m','y_m']],k=1)[0].min()>=300-1e-6
pred=pd.read_csv(root/'results/test_predictions.csv')
assert set(pred.sample_id)==set(df.loc[df.split=='test','sample_id'])
assert np.allclose(pred.residual_c,pred.predicted_lst_c-pred.lst_c,atol=1e-5)
# Independent arithmetic instead of calling the scoring helper.
observed=pred.lst_c.to_numpy(dtype='float64'); estimated=pred.predicted_lst_c.to_numpy(dtype='float64')
err=estimated-observed
scores=[np.sqrt(np.mean(err**2)),np.mean(np.abs(err)),1-np.sum(err**2)/np.sum((observed-observed.mean())**2)]
reported=pd.read_csv(root/'results/test_metrics.csv').iloc[0]
assert np.allclose(scores,reported[['RMSE_C','MAE_C','R2']].to_numpy(dtype=float),rtol=1e-5,atol=1e-6)
with rasterio.open(root/'data/landsat_crop_raw.tif') as src:
    raw=src.read(src.descriptions.index('lwir11')+1)
    expected=raw[pred.row.astype(int),pred.col.astype(int)].astype(float)*.00341802+149-273.15
    assert np.allclose(expected,observed,atol=5e-5)
    for name in ['observed_lst_c','predicted_lst_c','test_residual_c']:
        with rasterio.open(root/f'results/{name}.tif') as dst:
            assert dst.crs==src.crs and dst.transform==src.transform and dst.shape==src.shape
            assert dst.nodata==-9999 and dst.tags()['units']=='degree_Celsius'
            if name=='test_residual_c':assert dst.read(1,masked=True).count()==len(pred)
print('PASS: hashes, unique samples, disjoint blocks, 300 m distances, test IDs, independent metrics, LST scaling and GeoTIFF georeferencing.')
print('Independent test metrics: RMSE %.6f C, MAE %.6f C, R2 %.6f'%tuple(scores))

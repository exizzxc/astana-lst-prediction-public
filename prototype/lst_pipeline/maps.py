"""Maps functions for the Astana LST pilot."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import rasterio
from .config import FEATURES


def plot_split(df, root):
    fig, ax = plt.subplots(figsize=(9, 7))
    colors = {'train': '#2378a5', 'validation': '#e4a22d', 'test': '#bc3f54', 'buffer': '#c7cdd1'}
    for split, color in colors.items():
        g = df.loc[df['split'] == split]
        ax.scatter(g['x_m']/1000, g['y_m']/1000, s=3, c=color, label=f'{split}: {len(g):,}', linewidths=0)
    ax.set(xlabel='Easting (km, UTM 42N)', ylabel='Northing (km)', title='Fixed spatial block split; 300 m separation buffer')
    ax.set_aspect('equal'); ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1), markerscale=3)
    fig.tight_layout();fig.savefig(Path(root)/'results/spatial_split.png', dpi=170, bbox_inches='tight')
    return fig


def export_maps(arrays, df, candidates, selected_name, heldout, root, manifest):
    result_dir = Path(root)/'results'
    shape = arrays['valid'].shape
    # Map only locations with valid optical predictors. Missing target pixels may
    # receive predictions, but only held-out observed targets contribute to scores.
    rr, cc = np.where(arrays['optical_mask'])
    predicted_map = np.full(shape, np.nan, dtype='float32')
    selected = candidates[selected_name]
    for start in range(0, len(rr), 50000):
        r, c = rr[start:start+50000], cc[start:start+50000]
        data = pd.DataFrame({f: arrays['features'][f][r, c] for f in FEATURES})
        predicted_map[r, c] = selected.predict(data).astype('float32')
    observed_map = np.where(arrays['valid'], arrays['lst_c'], np.nan).astype('float32')
    residual_map = np.full(shape, np.nan, dtype='float32')
    residual_map[heldout['row'].astype(int), heldout['col'].astype(int)] = heldout['residual_c'].to_numpy()
    profile = arrays['profile'].copy()
    profile.update(dtype='float32', count=1, nodata=-9999.0, compress='deflate', predictor=3)
    for filename, values, description in [
        ('observed_lst_c.tif', observed_map, 'USGS Landsat surface temperature after QA, degree_Celsius'),
        ('predicted_lst_c.tif', predicted_map, f'{selected_name} predictions from optical features, degree_Celsius'),
        ('test_residual_c.tif', residual_map, 'Prediction minus observed LST; held-out test lattice only, degree_Celsius')]:
        path = result_dir/filename
        with rasterio.open(path, 'w', **profile) as dst:
            dst.write(np.where(np.isfinite(values), values, -9999).astype('float32'), 1)
            dst.set_band_description(1, description)
            dst.update_tags(units='degree_Celsius', item_id=manifest['item_id'],
                            acquisition_utc=manifest['acquisition_utc'],
                            caveat='30 m grid; native Landsat TIRS resolution 100 m; single-scene pilot')
        with rasterio.open(path) as check:
            assert check.crs == arrays['profile']['crs'] and check.transform == arrays['profile']['transform']
            assert check.shape == shape and check.nodata == -9999
    transform = arrays['profile']['transform']
    h, w = shape
    extent = [transform.c/1000, (transform.c+w*transform.a)/1000,
              (transform.f+h*transform.e)/1000, transform.f/1000]
    # Display limits affect colors only, not filtering, training, or evaluation.
    lower, upper = np.nanpercentile(observed_map, [2, 98])
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), constrained_layout=True)
    for ax, values, title in zip(axes[:2], [observed_map, predicted_map],
                                ['USGS product after QA', f'{selected_name} prediction (all valid optical pixels)']):
        im = ax.imshow(values, extent=extent, cmap='inferno', vmin=lower, vmax=upper)
        ax.set_title(title, fontsize=10)
    fig.colorbar(im, ax=list(axes[:2]), label='Surface temperature (°C)', shrink=.8)
    bound = max(1, float(np.nanpercentile(np.abs(heldout['residual_c']), 98)))
    scatter = axes[2].scatter(heldout['x_m']/1000, heldout['y_m']/1000,
            c=heldout['residual_c'], cmap='coolwarm', vmin=-bound, vmax=bound, s=6, linewidths=0)
    axes[2].set_title('Held-out test residuals only', fontsize=10)
    fig.colorbar(scatter, ax=axes[2], label='Predicted − observed (°C)', shrink=.8)
    for ax in axes:
        ax.set_xlabel('Easting (km, UTM 42N)'); ax.set_ylabel('Northing (km)'); ax.set_aspect('equal')
        ax.set_xlim(extent[:2]); ax.set_ylim(extent[2:])
    fig.suptitle(f"Astana pilot · {manifest['acquisition_utc'][:10]} · 30 m grid / 100 m native thermal", fontsize=13)
    fig.savefig(result_dir/'temperature_maps.png', dpi=170, bbox_inches='tight')
    fig2, axes2 = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    axes2[0].scatter(heldout['lst_c'], heldout['predicted_lst_c'], s=5, alpha=.3, color='#2378a5')
    limits = [min(heldout['lst_c'].min(), heldout['predicted_lst_c'].min()),
              max(heldout['lst_c'].max(), heldout['predicted_lst_c'].max())]
    axes2[0].plot(limits, limits, '--', color='#444444')
    axes2[0].set(xlabel='USGS LST (°C)', ylabel='Predicted LST (°C)', title='Held-out test observations')
    axes2[1].hist(heldout['residual_c'], bins=45, color='#2378a5', edgecolor='white')
    axes2[1].set(xlabel='Predicted − observed (°C)', ylabel='Samples', title='Held-out test residuals')
    fig2.savefig(result_dir/'test_diagnostics.png', dpi=170, bbox_inches='tight')
    return fig, fig2

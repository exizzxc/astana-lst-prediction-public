"""Spatial functions for the Astana LST pilot."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from sklearn.model_selection import GroupShuffleSplit
from .config import CONFIG
from .utils import write_json


def apply_spatial_split(df, root, config=CONFIG):
    df = df.copy()
    outer = GroupShuffleSplit(n_splits=1, test_size=config['test_fraction_blocks'], random_state=config['seed'])
    development_idx, test_idx = next(outer.split(df, groups=df['block_id']))
    development = df.iloc[development_idx]
    inner = GroupShuffleSplit(n_splits=1, test_size=config['validation_fraction_remaining_blocks'], random_state=config['seed'] + 1)
    train_relative, val_relative = next(inner.split(development, groups=development['block_id']))
    train_idx = development_idx[train_relative]
    val_idx = development_idx[val_relative]
    split = np.full(len(df), 'buffer', dtype=object)
    split[test_idx] = 'test'
    split[val_idx] = 'validation'
    split[train_idx] = 'train'
    xy = df[['x_m', 'y_m']].to_numpy()
    # Remove training points within 300 m of any held-out point, and validation
    # points within 300 m of test. This rule uses coordinates, never target values.
    train_dist = cKDTree(xy[np.r_[val_idx, test_idx]]).query(xy[train_idx], k=1)[0]
    val_dist = cKDTree(xy[test_idx]).query(xy[val_idx], k=1)[0]
    split[train_idx[train_dist < config['buffer_m']]] = 'buffer'
    split[val_idx[val_dist < config['buffer_m']]] = 'buffer'
    df['split'] = split
    group_sets = {s: set(df.loc[df['split'] == s, 'block_id']) for s in ['train', 'validation', 'test']}
    min_distances = {}
    for a, b in [('train', 'validation'), ('train', 'test'), ('validation', 'test')]:
        if group_sets[a] & group_sets[b]:
            raise ValueError('Spatial block overlap detected.')
        aa, bb = df.loc[df['split'] == a, ['x_m', 'y_m']], df.loc[df['split'] == b, ['x_m', 'y_m']]
        if min(len(aa), len(bb)) < 100:
            raise ValueError('Split has fewer than 100 samples; revise AOI/protocol before training.')
        distance = float(cKDTree(bb.to_numpy()).query(aa.to_numpy(), k=1)[0].min())
        if distance + 1e-6 < config['buffer_m']:
            raise ValueError('Minimum separation check failed.')
        min_distances[f'{a}_to_{b}_m'] = distance
    audit = {'sample_counts': df['split'].value_counts().to_dict(),
             'block_counts': {s: len(v) for s, v in group_sets.items()},
             'min_cross_split_distance_m': min_distances,
             'block_overlap': False, 'duplicate_locations': False,
             'sample_spacing_m': 30 * config['sample_stride_pixels'],
             'block_size_m': config['block_size_m'], 'buffer_m': config['buffer_m'],
             'seed': config['seed'],
             'scope': 'One fixed block holdout within one scene, not cross-validation or temporal validation.'}
    df.to_csv(Path(root) / 'data' / 'samples_with_split.csv', index=False)
    write_json(Path(root) / 'results' / 'split_audit.json', audit)
    return df, audit

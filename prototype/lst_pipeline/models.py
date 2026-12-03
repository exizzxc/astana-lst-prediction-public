"""Models functions for the Astana LST pilot."""
from pathlib import Path
import time
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import joblib
from .config import CONFIG, FEATURES
from .utils import write_json


def metrics(y, predicted):
    return {'RMSE_C': float(np.sqrt(mean_squared_error(y, predicted))),
            'MAE_C': float(mean_absolute_error(y, predicted)),
            'R2': float(r2_score(y, predicted))}


def train_validate_test(df, root, config=CONFIG):
    result_dir = Path(root) / 'results'
    result_dir.mkdir(parents=True, exist_ok=True)
    masks = {s: df['split'].eq(s) for s in ['train', 'validation', 'test']}
    train, val, test = [df.loc[masks[s]] for s in ['train', 'validation', 'test']]
    candidates = {
        'MeanBaseline': DummyRegressor(strategy='mean'),
        'Ridge': make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        'RandomForest': RandomForestRegressor(n_estimators=config['rf_n_estimators'],
            max_depth=config['rf_max_depth'], min_samples_leaf=config['rf_min_samples_leaf'],
            max_features=1.0, n_jobs=2, random_state=config['seed']),
    }
    validation_rows = []
    for name, model in candidates.items():
        start = time.perf_counter()
        model.fit(train[FEATURES], train['lst_c'])
        scores = metrics(val['lst_c'], model.predict(val[FEATURES]))
        validation_rows.append({'model': name, **scores, 'fit_seconds': time.perf_counter()-start})
    validation = pd.DataFrame(validation_rows).sort_values(['RMSE_C', 'model']).reset_index(drop=True)
    # Select without looking at test scores. No refit: training/holdout separation stays unchanged.
    selected_name = validation.iloc[0]['model']
    selected = candidates[selected_name]
    validation.to_csv(result_dir / 'validation_metrics.csv', index=False)
    selection = {'selected_model': selected_name, 'selection_rule': 'Lowest validation RMSE among fixed candidates; test not used for selection.',
                 'feature_columns': FEATURES, 'target': 'USGS Landsat C2 L2 surface temperature, Celsius',
                 'trained_on': 'train only; no refit on validation',
                 'parameters': {n: m.get_params(deep=False) if n != 'Ridge' else {'scaler': 'StandardScaler', 'ridge_alpha': 10.0} for n, m in candidates.items()}}
    # Params include only JSON-safe scalar values for these fixed models.
    write_json(result_dir / 'model_selection.json', selection)
    test_prediction = selected.predict(test[FEATURES])
    test_score = metrics(test['lst_c'], test_prediction)
    baseline_score = metrics(test['lst_c'], candidates['MeanBaseline'].predict(test[FEATURES]))
    test_metrics = pd.DataFrame([{'model': selected_name, 'role': 'selected_on_validation', **test_score},
                                {'model': 'MeanBaseline', 'role': 'reference', **baseline_score}])
    test_metrics.to_csv(result_dir / 'test_metrics.csv', index=False)
    heldout = test[['sample_id', 'row', 'col', 'x_m', 'y_m', 'lon', 'lat', 'block_id', 'lst_c']].copy()
    heldout['predicted_lst_c'] = test_prediction
    heldout['residual_c'] = heldout['predicted_lst_c'] - heldout['lst_c']
    heldout.to_csv(result_dir / 'test_predictions.csv', index=False)
    block_scores = [{'block_id': block, 'n': len(g), **metrics(g['lst_c'], g['predicted_lst_c'])}
                    for block, g in heldout.groupby('block_id') if len(g) >= 2]
    pd.DataFrame(block_scores).to_csv(result_dir / 'test_metrics_by_block.csv', index=False)
    joblib.dump({'model': selected, 'features': FEATURES, 'config': config, 'model_name': selected_name},
                result_dir / 'selected_model.joblib')
    return candidates, selected_name, validation, test_metrics, heldout

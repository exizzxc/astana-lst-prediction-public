"""Runlog functions for the Astana LST pilot."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.metadata
import platform
from .config import CONFIG, SOURCES
from .utils import write_json, sha256_file


def record_run(root, manifest, arrays, df, audit, selected_name, test_metrics, elapsed_seconds):
    versions = {p: importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','rasterio',
                'pyproj','matplotlib','requests','planetary-computer','joblib']}
    run = {'completed_utc': datetime.now(timezone.utc).isoformat(), 'config': CONFIG,
           'source_item_id': manifest['item_id'], 'crop_sha256': manifest['crop_sha256'],
           'samples_sha256': sha256_file(Path(root)/'data/samples_with_split.csv'),
           'selected_model': selected_name, 'test_metrics': test_metrics.to_dict(orient='records'),
           'qa': arrays['qa'], 'split_audit': audit, 'versions': versions,
           'python': platform.python_version(), 'platform': platform.platform(),
           'elapsed_seconds': elapsed_seconds,
           'interpretation': 'Spatial prediction/reconstruction of satellite-derived LST within one acquisition; not future forecasting, air temperature, or independent ground validation.'}
    write_json(Path(root)/'results/run_manifest.json', run)
    write_json(Path(root)/'config.json', CONFIG)
    write_json(Path(root)/'results/qa_report.json', arrays['qa'])
    write_json(Path(root)/'sources.json', SOURCES)
    (Path(root)/'requirements-tested.txt').write_text('\n'.join(f'{p}=={v}' for p,v in versions.items())+'\n', encoding='utf-8')
    return run

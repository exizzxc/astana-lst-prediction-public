"""Run the same fixed pilot experiment as the notebook from this folder."""
from pathlib import Path
import time
import matplotlib
matplotlib.use('Agg')
from astana_lst import *

if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    (root/'results').mkdir(exist_ok=True)
    started = time.perf_counter()
    crop, source = fetch_crop(root)
    arrays = prepare_arrays(crop)
    samples = build_dataset(arrays, source, root)
    samples, audit = apply_spatial_split(samples, root)
    plot_split(samples, root)
    models, selected, validation, test, heldout = train_validate_test(samples, root)
    export_maps(arrays, samples, models, selected, heldout, root, source)
    record_run(root, source, arrays, samples, audit, selected, test, time.perf_counter()-started)
    print('Validation:'); print(validation.to_string(index=False))
    print('Test:'); print(test.to_string(index=False))
    print('Saved:', root/'results')

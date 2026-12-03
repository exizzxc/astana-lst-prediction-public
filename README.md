# Land surface temperature estimation in Astana

An undergraduate Software Engineering research pilot at Astana IT University. We estimated land surface temperature (LST) across central Astana and its surroundings from optical Landsat 8 measurements and evaluated whether the model could generalize to held-out areas of the same scene.

## Research question and result

How accurately can optical reflectance and spectral indices estimate satellite-derived LST at locations that were held out spatially? We compared a constant mean, Ridge regression, and a Random Forest using the same spatial validation split. Random Forest achieved the lowest validation RMSE and was evaluated on 2,381 held-out observations.

| Model | Validation RMSE (°C) | Test RMSE (°C) | Test MAE (°C) | Test R² |
| --- | ---: | ---: | ---: | ---: |
| Mean baseline | 5.080 | 4.659 | 3.738 | −0.230 |
| Ridge regression | 2.872 | | | |
| Random Forest | 2.688 | 2.432 | 1.901 | 0.665 |

The final test table records the selected model and the mean baseline. Ridge was evaluated on validation. The hyperparameters and split were fixed before examining the test results. See the [validation metrics](prototype/results/validation_metrics.csv), [test metrics](prototype/results/test_metrics.csv), and [held-out predictions](prototype/results/test_predictions.csv).

![Landsat LST target, Random Forest estimates, and held-out residuals over the study area](prototype/results/temperature_maps.png)

The estimate map includes areas used for training. The residual panel shows held-out observations only. The [split map](prototype/results/spatial_split.png) shows the separate training, validation, and test areas. The [test diagnostics](prototype/results/test_diagnostics.png) show observed and predicted values and residuals.

## Data and method

We used Landsat 8 Collection 2 Level-2 scene `LC08_L2SP_155024_20230711_02_T1`, acquired on 11 July 2023. The study area is a rectangular crop around central Astana. We applied cloud, snow, saturation, aerosol, and temperature uncertainty masks and retained water pixels. The predictors are six optical reflectance bands and NDVI, NDBI, and NDWI. The target is the USGS surface temperature product in Celsius.

We sampled on a 150 m grid, assigned observations to 2 km spatial blocks, and enforced at least 300 m separation between retained points in different splits. The split includes 6,701 training, 2,016 validation, and 2,381 test observations, with 983 observations excluded by the buffer. See the [methodology](docs/methodology.md) and [source manifest](prototype/data/source_manifest.json).

## Reproduce the pilot

Use Python 3.12 for the original dependency set. The repository includes the cropped raster, source information, split tables, saved predictions, metrics, and figures. The CLI reuses the local raster after checking its SHA-256 checksum. Installing the packages or rebuilding a missing crop requires network access.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r prototype/requirements-tested.txt
python prototype/verify_results.py
```

The verification script checks the saved raster, spatial split, residuals, test metrics and georeferencing. To rerun the full pilot while preserving the packaged evidence, copy the `prototype` directory to a scratch location first.

```bash
rerun_dir=$(mktemp -d)
cp -R prototype "$rerun_dir/prototype"
python "$rerun_dir/prototype/run_prototype.py"
python "$rerun_dir/prototype/verify_results.py"
```

For the notebook workflow, install JupyterLab and start it inside `prototype/`. Open [Astana_LST_Prototype.ipynb](prototype/Astana_LST_Prototype.ipynb) and run the cells in order. The results shipped in this repository are recorded under `prototype/results/`. The notebook starts with cleared outputs.

| Path | Contents |
| --- | --- |
| `prototype/lst_pipeline/` | Data acquisition, masking, feature engineering, splitting, modelling, mapping and run records |
| `prototype/data/` | Landsat crop, provenance, candidates and sample tables |
| `prototype/results/` | Metrics, predictions, maps, figures and machine-readable audit records |
| `prototype/evidence/` | Historical comparisons and saved-results verification |

## Limitations and next steps

The study evaluates one scene and one spatial holdout with fixed seeds. It measures agreement with a satellite LST product, which incorporates ancillary emissivity and vegetation information. Future-date performance, independent field accuracy, and performance across the entire city remain unmeasured. Surface temperature represents a different quantity from near-surface air temperature and pedestrian thermal comfort. The thermal band has 100 m native resolution and is distributed on a 30 m grid. A useful follow-up would predefine unseen dates, compare against weather-informed baselines, and report sensitivity to split and buffer choices.

## Collaborators and contribution

This was a team project by **Yerulan Arman** and **Issabek Suleimenov** in Astana IT University's Software Engineering programme, supervised by **Ruslan Omirgaliev**. Issabek contributed to spatial partitioning, baseline and Random Forest comparison, held-out evaluation, notebook integration, and verification of the saved outputs. Data preparation, modelling, mapping, and interpretation were part of the collaborative research workflow.

Landsat data courtesy of the U.S. Geological Survey. [USGS surface temperature documentation](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature) · [Dataset citation](https://doi.org/10.5066/P9OGBGM6) · [Planetary Computer catalogue](https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2)

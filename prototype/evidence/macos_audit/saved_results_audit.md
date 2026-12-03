# Saved results audit on macOS

Observed during integration on 23 October 2026. The following output was supplied from the project terminal; this file records that completed check. The integration report was updated on 24 October 2026.

## Environment

Python 3.14 on macOS.

| Library | Installed version |
| --- | --- |
| NumPy | 2.5.4 |
| pandas | 3.1.0 |
| SciPy | 1.18.1 |
| Rasterio | 1.5.2 |

## Notebook syntax check

Each code cell was parsed with Python's `ast.parse`.

```text
NOTEBOOK SYNTAX PASSED: 15 code cells
```

## Saved results audit

Command, from the repository root:

```bash
python prototype/verify_results.py
```

Captured result:

```text
PASS: hashes, unique samples, disjoint blocks, 300 m distances, test IDs, independent metrics, LST scaling and GeoTIFF georeferencing.
Independent test metrics: RMSE 2.431975 C, MAE 1.900684 C, R2 0.664654
```

## Scope

This check audits the existing local raster, sample tables, predictions and exports. It verifies consistency and key spatial safeguards for the saved single-scene pilot. Full notebook execution, model fitting, temporal transfer, wider geographical validation and independent ground measurements are separate activities. The original run manifests retain their original environment versions.

# Verification of the user-supplied Google Colab run

Checked on 23 October 2026. Supplied manifest completion time: 2026-10-23 07:44:24 UTC / 12:44:24 Asia/Aqtobe.

The user supplied run_manifest.json and test_metrics.csv. These originals are retained byte-for-byte. Configuration, scene ID, reported crop/table SHA-256 values, QA, sample/block counts and minimum distances agree with the initial run. The CSV agrees with the supplied manifest.

| RF metric | Initial run | Colab | Absolute difference |
| --- | --- | --- | --- |
| RMSE °C | 2.4319749545 | 2.4320378699 | 0.0000629155 |
| MAE °C | 1.9006838834 | 1.9007620230 | 0.0000781396 |
| R² | 0.6646543462 | 0.6646369952 | 0.0000173511 |

Mean-baseline metrics agree exactly. This is close numerical reproduction, not a bitwise model match. Initial environment: Python 3.12.14 and scikit-learn 1.8.0; Colab: Python 3.13.16 and scikit-learn 1.6.1. The cause of numerical differences was not isolated.

The check is limited to supplied files and the original notebook capture. The complete Colab model, predictions and data files were not supplied. Colab metrics were not independently recalculated from predictions; reported hashes were compared rather than rehashing missing Colab data. This does not replace teammate code review or add spatial/temporal validation.

elapsed_seconds=920.13 measures the interval from the timer cell to manifest saving and may include pauses. It is not pure model-training time or a comparable benchmark.

The released notebook has cleared outputs. Figures and saved run records are available alongside the pilot.

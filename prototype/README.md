# Run the Astana LST pilot

The commands below assume the current directory is `prototype/` and the project environment is active. See the [repository overview](../README.md) for environment setup and a rerun that preserves the packaged evidence.

```bash
python verify_results.py
python run_prototype.py
```

`verify_results.py` audits the files already in `data/` and `results/`. `run_prototype.py` writes new results to this directory and regenerates the fitted model. The [notebook](Astana_LST_Prototype.ipynb) contains the same fixed pilot workflow in a form suitable for interactive execution. Start Jupyter from this directory so relative paths resolve.

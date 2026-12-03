# LightGBM feature-group ablation

`ablation_lgbm.json` is the output of `ablation_lgbm.py`, an extra run outside the `model_r2` package. The ablation inside the main pipeline (`_ablation` in `m3/src/experiments.py` at commit `222d1a4`) uses Logistic Regression regardless of the selected model; this run repeats the same procedure with the selected LightGBM ranker: `n_estimators=100`, `num_leaves=8`, `min_child_samples=5`, seed 2026. Each dropped group goes through `_fit_select` with a one-configuration grid (5-fold CV by train paper, fit on train, valid/test scored once).

`provenance.json` records the SHA-256 of the source file, of the published file and of the script. The only change to the source is that three local absolute paths (`source.experiments_json`, `source.model_input`, `source.label_meta`) are set to null. `code-repo-tools/export_ablation_lgbm.py` refuses to export unless the all-features reference (CV, valid, test, test CI95, hyper-parameters) and the Logistic Regression deltas repeated in the file match `data/m3/model_results/experiments.json`.

The run read `experiments.json` of `model_r1`; the Book package contains the one of `model_r2`. They differ only in `metadata.run_at` (see `model_results/reproducibility.json`). The full run took 589.2 s (9.8 minutes), including 79.5 s for the reference fit; this time is not part of the `model_r2` wall time.

Git attributes preserve LF bytes for this folder, so the published checksums are stable across Windows/Linux checkouts; the Book code hashes the raw bytes.

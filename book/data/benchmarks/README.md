# Benchmark evidence

`m2_results.json` keeps four different scopes: the 24120027 summary containing an estimate with unspecified environment/protocol, the 24120046 full-range Windows measurement, the 24120058 20-paper macOS pilot, and five sequential local WSL2 passes that together cover range 24120085 (one `measured_local_runs` record per pass, `code-repo-tools/export_m2_benchmark_085.py`). They do not form a controlled speed comparison or an official Colab cohort.

`sources/` contains the small source JSON reports. The 24120046 file is the benchmark object exported from the local QA report; its original QA hash is retained in the normalized record. The Drive package IDs, original download hashes, published source-file hashes, inspection time and availability notes are in `provenance.json`.

`24120058_M1_benchmark_status.json` explicitly reports `NOT_MEASURED` for its workload. It does not replace the separately supplied streaming/discard excerpts in `m1_colab_time_ram.json`. A packaging environment is not execution evidence.

Builds read these files offline. Raw archives, logs and pilot inputs stay outside Book data. LF attributes preserve the published JSON checksums across Windows/Linux checkouts.

The 24120085 passes (`selected_r1`, `autoreserve_r1`, `manual15_r2`, `rest_r1`, `rest_d1_r1`) are separate records and their walls are not stored as a total. Seven publications were processed in both `selected_r1` and `manual15_r2`; the merged snapshot keeps them from `manual15_r2`, so the passes attempt 5,007 publications for 5,000 assigned IDs. `manual15_r1` (older code, replaced by `manual15_r2`) is deliberately not included. Each benchmark report keeps at most 50 failure examples, while `publications_failed` is the full count; `provenance.json` records the source checksums, overlap counts and the per-pass publications kept in the merge.

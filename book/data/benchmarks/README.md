# Benchmark evidence

`m2_results.json` keeps three different scopes: the 24120027 summary containing an estimate with unspecified environment/protocol, the 24120046 full-range Windows measurement, and the 24120058 20-paper macOS pilot. They do not form a controlled speed comparison or an official Colab cohort.

`sources/` contains the small source JSON reports. The 24120046 file is the benchmark object exported from the local QA report; its original QA hash is retained in the normalized record. The Drive package IDs, original download hashes, published source-file hashes, inspection time and availability notes are in `provenance.json`.

`24120058_M1_benchmark_status.json` explicitly reports `NOT_MEASURED` for its workload. It does not replace the separately supplied streaming/discard excerpts in `m1_colab_time_ram.json`. A packaging environment is not execution evidence.

Builds read these files offline. Raw archives, logs and pilot inputs stay outside Book data. LF attributes preserve the published JSON checksums across Windows/Linux checkouts.

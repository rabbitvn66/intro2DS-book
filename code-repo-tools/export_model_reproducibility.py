"""Export a small JSON comparing two independent training runs of the M3 model.

Reads the output folders of two runs started from the same input
(``model_r1`` and ``model_r2``), compares the bytes of the shared output files
and writes ``reproducibility.json``. The run folders are read only; no model is
trained and nothing touches the network.

Only the claims that can be shown from the files are exported:

* SHA-256 of ``predictions.parquet`` and ``metrics.json`` per run;
* ``experiments.json`` compared after removing ``metadata.run_at``;
* the manifests compared after removing ``output_sha256`` (input checksums,
  commit, seed and arguments recorded by the run);
* each run's own recorded hashes are checked against the files on disk.

Example (paths are illustrative)::

    python code-repo-tools/export_model_reproducibility.py \
        --run-a <run-1-folder> --run-b <run-2-folder> \
        --out book/data/m3/model_results/reproducibility.json
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

BYTE_IDENTICAL = ("predictions.parquet", "metrics.json")
IGNORED = ("metadata", "run_at")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def without_run_at(document: dict) -> dict:
    clean = copy.deepcopy(document)
    parent = clean
    for key in IGNORED[:-1]:
        parent = parent[key]
    assert IGNORED[-1] in parent, "run_at not found at the expected position"
    value = parent.pop(IGNORED[-1])
    return clean, value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--run-a", required=True, type=Path, help="first run folder (read only)")
    parser.add_argument("--run-b", required=True, type=Path, help="second run folder (read only)")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    runs = {"run_a": args.run_a, "run_b": args.run_b}

    manifests = {key: read(path / "manifest.json") for key, path in runs.items()}
    for key, path in runs.items():  # each run's own recorded hashes must match its files
        for name in (*BYTE_IDENTICAL, "experiments.json"):
            recorded = manifests[key]["output_sha256"][name]
            assert recorded == sha256(path / name), f"{path.name}: manifest hash differs for {name}"

    files = {}
    for name in BYTE_IDENTICAL:
        a, b = (sha256(path / name) for path in runs.values())
        entry = {"sha256_run_a": a, "sha256_run_b": b, "byte_identical": a == b,
                 "bytes": (args.run_a / name).stat().st_size}
        if name.endswith(".parquet"):
            entry["rows"] = pq.ParquetFile(args.run_a / name).metadata.num_rows
            assert entry["rows"] == pq.ParquetFile(args.run_b / name).metadata.num_rows
        files[name] = entry

    docs = {key: read(path / "experiments.json") for key, path in runs.items()}
    (clean_a, run_at_a), (clean_b, run_at_b) = (without_run_at(docs[k]) for k in ("run_a", "run_b"))
    files["experiments.json"] = {
        "sha256_run_a": sha256(args.run_a / "experiments.json"),
        "sha256_run_b": sha256(args.run_b / "experiments.json"),
        "byte_identical": sha256(args.run_a / "experiments.json") == sha256(args.run_b / "experiments.json"),
        "identical_after_removing": ".".join(IGNORED),
        "content_identical_after_removal": clean_a == clean_b,
    }

    def manifest_core(manifest):
        core = copy.deepcopy(manifest)
        core.pop("output_sha256")
        return core
    core_a, core_b = (manifest_core(manifests[k]) for k in ("run_a", "run_b"))

    result = {
        "schema_version": 1,
        "definition": ("Two independent trainings of the same code on the same recorded inputs. "
                       "Bytes compared with SHA-256; experiments.json is compared after removing "
                       "metadata.run_at (the only field that differs); manifests are compared after "
                       "removing output_sha256."),
        "runs": {"run_a": args.run_a.name, "run_b": args.run_b.name},
        "run_at": {"run_a": run_at_a, "run_b": run_at_b},
        "manifest_without_outputs_identical": core_a == core_b,
        "code_commit": manifests["run_a"]["commit"] if core_a == core_b else None,
        "files": files,
        "scope": ("Shows determinism of this pipeline in the recorded environment (library "
                  "versions are part of metrics.json). It does not show the same bytes on other "
                  "library versions or hardware, and the original input bytes are not re-verified."),
    }
    assert files["predictions.parquet"]["byte_identical"] and files["metrics.json"]["byte_identical"], \
        "outputs differ: do not publish a determinism claim"
    assert files["experiments.json"]["content_identical_after_removal"] and result["manifest_without_outputs_identical"]
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "definition"}, indent=1)[:1500])


if __name__ == "__main__":
    main()

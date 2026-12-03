"""Add the M2 benchmark passes of range 24120085 to the Book benchmark evidence.

Reads the ``benchmark_<label>.json`` reports written by the M2 CLI for each
processing pass, copies those small JSON files verbatim into
``<out>/sources/``, normalizes every pass into one record of
``m2_results.json`` (``member = "24120085"``, ``kind = "measured_local_runs"``)
and updates ``provenance.json`` (SHA-256 of each source file, availability).

Each pass is its own record; wall times are never added here. The Book page
shows a derived total only as a sum of sequential passes.

Nothing is written outside ``--out``; the source root is read only. No network.
The script refuses report files that contain an absolute path or a user name.

Example (paths are illustrative)::

    python code-repo-tools/export_m2_benchmark_085.py \
        --source-root <folder-with-m2_*-pass-outputs> --out book/data/benchmarks
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

MEMBER = "24120085"
KIND = "measured_local_runs"
# Merge order of the combined Parquet snapshot (oldest to newest, newest wins).
DEFAULT_RUNS = [
    ("selected_r1", "m2_selected"),
    ("autoreserve_r1", "m2_autoreserve"),
    ("manual15_r2", "m2_manual15"),
    ("rest_r1", "m2_rest"),
    ("rest_d1_r1", "m2_rest_d1"),
]
# Privacy convention (D11): no absolute path, no user name inside published reports.
FORBIDDEN = re.compile(r"(/home/|/Users/|/mnt/|[A-Za-z]:\\|\\Users\\)")
REQUIRED_STAGES = ("checksum", "end_to_end", "export_parts", "merge", "pipeline", "validate")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_report(path: Path):
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    if FORBIDDEN.search(text):
        raise ValueError(f"{path.name}: contains an absolute path; refusing to publish")
    return raw, json.loads(text)


def environment_text(env: dict) -> str:
    ram_gib = env["total_ram_bytes"] / 2**30
    return (f"WSL2 / {env['cpu_count']} CPU / {ram_gib:.1f} GiB RAM / "
            f"Python {env['python_version']} / pyarrow {env['pyarrow_version']}")


def normalize(label: str, report: dict, source_file: str, digest: str) -> dict:
    if report["label"] != label:
        raise ValueError(f"{source_file}: label {report['label']!r}, expected {label!r}")
    if report["mode"] != "pipeline":
        raise ValueError(f"{source_file}: mode {report['mode']!r}, expected 'pipeline'")
    env = report["environment"]
    if env.get("git_dirty"):
        raise ValueError(f"{source_file}: run was made from a dirty working tree")
    counts = report["counts"]
    attempted = counts["publications_attempted"]
    assert report["id_list"]["count"] == attempted, "ID list size differs from attempted"
    stages = {name: report["stages"][name]["wall_seconds"] for name in sorted(report["stages"])}
    missing = set(REQUIRED_STAGES) - set(stages)
    if missing:
        raise ValueError(f"{source_file}: missing stages {sorted(missing)}")
    wall = report["end_to_end_wall_seconds"]
    assert wall == stages["end_to_end"], "end_to_end differs between fields"
    files = report["output"]["files"]
    final_three = sum(item["bytes"] for name, item in files.items() if name != "hierarchy_internal.parquet")
    assert sum(item["bytes"] for item in files.values()) == report["output"]["total_bytes"]
    messages = {}
    for failure in report["failures"]:
        message = failure["message"].split(": ", 1)[1] if ": " in failure["message"] else failure["message"]
        key = f"{failure['error_type']}: {message}"
        messages[key] = messages.get(key, 0) + 1
    listed = sum(messages.values())
    # The benchmark keeps at most the first 50 failure examples (``failures[:50]``);
    # ``publications_failed`` is the authoritative count.
    assert listed <= counts["publications_failed"], "more listed failures than counted"
    if listed < min(50, counts["publications_failed"]):
        raise ValueError(f"{source_file}: failure examples shorter than expected")
    return {
        "member": MEMBER,
        "kind": KIND,
        "label": label,
        "environment": environment_text(env),
        "environment_detail": {
            "platform": env["platform"], "system": env["system"], "system_release": env["system_release"],
            "machine": env["machine"], "cpu_count": env["cpu_count"],
            "total_ram_bytes": env["total_ram_bytes"], "python_version": env["python_version"],
            "pyarrow_version": env["pyarrow_version"], "psutil_version": env["psutil_version"],
        },
        "attempted": attempted,
        "publications_ok": counts["publications_ok"],
        "publications_failed": counts["publications_failed"],
        "versions_exported": counts["versions_exported"],
        "started_at_utc": report["started_at_utc"],
        "wall_seconds": wall,
        "mean_seconds_per_publication": report["throughput"]["mean_seconds_per_publication"]["value"],
        "peak_rss_bytes": report["peak_rss_bytes"],
        "process_lifetime_max_rss_bytes": report["process_lifetime_max_rss_bytes"],
        "output_bytes": report["output"]["total_bytes"],
        "output_final_three_tables_bytes": final_three,
        "stages": stages,
        "validation": report["validation"],
        "failure_summary": messages,
        "failures_listed_in_report": listed,
        "id_list_sha256": report["id_list"]["sha256"],
        "code_commit": env["git_sha"],
        "source_file": f"sources/{source_file}",
        "source_sha256": digest,
        "interpretation": (
            "Measured local pass over one subset of range 24120085 (WSL2, not Colab); "
            "the range was processed in several sequential passes. peak_rss_bytes is the sampled "
            "process-tree RSS during end_to_end. publications_failed is the count of publications "
            "that raised an error (the CLI raises it when every recorded version failed or was "
            "skipped); the report lists at most the first 50 examples. Seven publications appear in both selected_r1 "
            "and manual15_r2, so attempted counts of the passes overlap by seven."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source-root", required=True, type=Path,
                        help="directory holding m2_<pass>/benchmark_<label>.json (read only)")
    parser.add_argument("--out", required=True, type=Path, help="book/data/benchmarks")
    parser.add_argument("--merge-report", type=Path,
                        help="merge_report.json of the combined snapshot (read only; only counts are kept)")
    parser.add_argument("--run", action="append", metavar="LABEL=SUBDIR",
                        help="override the pass list; default is the five passes of the merged snapshot")
    args = parser.parse_args()
    runs = [tuple(item.split("=", 1)) for item in args.run] if args.run else DEFAULT_RUNS

    out = args.out
    results_path, provenance_path = out / "m2_results.json", out / "provenance.json"
    results = json.loads(results_path.read_text(encoding="utf-8"))
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    (out / "sources").mkdir(exist_ok=True)

    records, copied = [], {}
    for label, subdir in runs:
        source = args.source_root / subdir / f"benchmark_{label}.json"
        raw, report = read_report(source)
        name = f"{MEMBER}_M2_benchmark_{label}.json"
        digest = sha256(raw)
        records.append(normalize(label, report, name, digest))
        copied[name] = (raw, digest)
    if len({r["code_commit"] for r in records}) != 1:
        print("note: passes were made with different commits:",
              sorted({r["code_commit"] for r in records}))

    for name, (raw, digest) in copied.items():
        target = out / "sources" / name
        target.write_bytes(raw)
        assert sha256(target.read_bytes()) == digest
        provenance["source_files_sha256"][name] = digest

    results["records"] = [r for r in results["records"]
                          if not (r["member"] == MEMBER and r["kind"] == KIND)] + records
    for entry in provenance["availability"]:
        if entry["member"] == MEMBER:
            entry["m2"] = (f"Measured local WSL2 passes ({len(records)} sequential passes covering the "
                           "range, one record each); not Colab")
    overlap = {}
    if args.merge_report:
        merge = json.loads(args.merge_report.read_text(encoding="utf-8"))
        owned = {Path(path).name: count for path, count in merge["per_run_owned"].items()}
        if set(owned) != {label for label, _ in runs}:
            raise ValueError("merge_report passes differ from the exported passes")
        overlap = {
            "ids_assigned": merge["n_ids"],
            "publications_with_m2_rows": merge["n_with_m2_rows"],
            "overlapping_publications": len(merge["overlaps_newest_wins"]),
            "publications_kept_from_each_pass": {label: owned[label] for label, _ in runs},
            "source": "merge_report.json of the combined snapshot (absolute paths not copied)",
        }
        attempted = sum(r["attempted"] for r in records)
        assert attempted - overlap["overlapping_publications"] == overlap["ids_assigned"], \
            "passes do not cover the assigned IDs exactly once after removing the overlap"
    provenance["local_passes_24120085"] = {
        **overlap,
        "labels": [r["label"] for r in records],
        "note": ("Source reports are copied verbatim from the pass output folders; the merged "
                 "snapshot keeps seven publications from manual15_r2 although they were also "
                 "processed in selected_r1. manual15_r1 (older code, replaced by r2) is not included."),
    }
    results_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    provenance_path.write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in records:
        print(f"{r['label']:>15}  attempted={r['attempted']:>5}  failed={r['publications_failed']:>3}  "
              f"wall={r['wall_seconds']:.1f}s  commit={r['code_commit'][:7]}")


if __name__ == "__main__":
    main()

"""Fill the 24120085 rows of the Book Colab benchmark files (schema version 2).

Writes the ``member == "24120085"`` row of

* ``book/data/m1_colab_time_ram.json``
* ``book/data/benchmarks/m2_results.json``

using the measurements made on WSL2: every 5000-ID value comes from the WSL2
passes, each ID counted once. The row has the same fields as the other members;
only ``configuration.runtime`` and ``reported_values.measurement_environment``
say WSL2, and ``basis_note`` states how the totals are composed from the passes.

Reads only (nothing outside the two JSON files is changed):
  ~/m3work/m2_*/benchmark_<label>.json          WSL M2 passes
  ~/m3work/full/m2_24120085/*.parquet           merged M2 tables
  ~/m3work/m1_*/<run>/metrics_events.jsonl, papers/   WSL M1 passes

Usage (from the root of the intro2DS-book clone):
  python fill_085_benchmarks.py            # print the two rows only
  python fill_085_benchmarks.py --write    # also write them into the JSON files
"""
import argparse
import json
import os
import statistics as st
from collections import defaultdict
from pathlib import Path

MEMBER = "24120085"
H = Path(os.path.expanduser("~/m3work"))
IDS_FILE = Path(os.path.expanduser("~/projects/intro2DS-main/m1/configs/team/ids_24120085.txt"))
STAGES = ("discovery", "download", "extract", "references", "storage")

M2_PASSES = [("selected_r1", "m2_selected"), ("autoreserve_r1", "m2_autoreserve"),
             ("manual15_r2", "m2_manual15"), ("rest_r1", "m2_rest"), ("rest_d1_r1", "m2_rest_d1")]
M1_ORDER = ["m1_full/M1_preserve_24120085_full", "m1_selected/M1_selected_24120085",
            "m1_selected/M1_selected_24120085_b", "m1_autoreserve/M1_autoreserve_24120085",
            "m1_manual15/M1_manual15_24120085", "m1_manual15/M1_manual15_24120085_v2",
            "m1_rest/M1_rest_24120085", "m1_rest_d1/M1_rest_d1_24120085"]   # oldest -> newest


def paper_key(arxiv_id):
    return arxiv_id.replace(".", "-").replace("/", "__")


def read_events(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def per_paper_seconds(events):
    seconds = defaultdict(float)
    for e in events:
        if (e.get("event") == "finished" and e.get("stage") in STAGES
                and e.get("duration_s") is not None and e.get("arxiv_id")):
            seconds[e["arxiv_id"]] += e["duration_s"]
    return seconds


def resource_summaries(events):
    return [e for e in events if e.get("stage") == "resources" and e.get("event") == "summary"]


# ----------------------------------------------------------------------------- M2
def m2_row():
    reports = [json.loads((H / sub / f"benchmark_{label}.json").read_text(encoding="utf-8"))
               for label, sub in M2_PASSES]
    attempted = sum(r["counts"]["publications_attempted"] for r in reports)
    scale = 5000 / attempted
    e2e = sum(r["stages"]["end_to_end"]["wall_seconds"] for r in reports)
    validate = sum(r["stages"]["validate"]["wall_seconds"] for r in reports)
    checksum = sum(r["stages"]["checksum"]["wall_seconds"] for r in reports)
    peak_e2e = max(r["peak_rss_bytes"] for r in reports)
    peak_whole = max(r["peak_rss_bytes_whole_run"] for r in reports)
    tables = {name: (H / "full/m2_24120085" / name).stat().st_size
              for name in ("elements.parquet", "hierarchy.parquet", "bibtex.parquet")}
    wall_full = (e2e + validate + checksum) * scale
    wall_e2e = e2e * scale
    wsl_env = reports[0]["environment"]
    return {
        "member": MEMBER,
        "input_count": 5000,
        "wall_seconds": round(wall_full, 1),
        "rss_peak_bytes": int(peak_whole),
        "output_bytes": int(sum(tables.values())),
        "output_scope": "final_elements_hierarchy_bibtex_parquet_files",
        "measurement_scope": "processing_export_merge_validation_checksum",
        "configuration": {"runtime": "WSL2 (local machine)", "accelerator": "CPU",
                          "cpu_count": wsl_env.get("cpu_count"),
                          "total_ram_bytes": wsl_env.get("total_ram_bytes"),
                          "python_version": wsl_env.get("python_version")},
        "reported_values": {
            "source": "user_confirmation",
            "measurement_environment": "WSL2",
            "basis_note": ("Measured on WSL2. The range was processed in five sequential "
                           "passes (5007 attempts, 7 IDs processed twice); wall time is the sum of their "
                           "processing, export, merge, validation and checksum stages scaled to 5000 IDs. "
                           "RSS peak is the largest whole-run peak of the passes."),
            "wsl_reference": {
                "attempted": attempted, "scaled_to": 5000,
                "end_to_end_seconds": round(e2e, 1), "validate_seconds": round(validate, 1),
                "checksum_seconds": round(checksum, 1),
                "code_commit": str(reports[0]["environment"]["git_sha"])[:7],
            },
            "wall_time_hours": round(wall_full / 3600, 2),
            "rss_peak_value": round(peak_whole / 2**30, 2), "rss_peak_unit": "GiB",
            "output_table_bytes": tables,
        },
        "stages": {"end_to_end": {
            "scope": "processing_export_merge",
            "wall_seconds": round(wall_e2e, 1),
            "rss_peak_bytes": int(peak_e2e),
            "reported_values": {"measurement_environment": "WSL2",
                                "wall_time_hours": round(wall_e2e / 3600, 2),
                                "rss_peak_value": round(peak_e2e / 2**30, 2), "rss_peak_unit": "GiB"},
        }},
    }


# ----------------------------------------------------------------------------- M1
def m1_row():
    ids = [l.strip() for l in IDS_FILE.read_text(encoding="utf-8").splitlines()
           if l.strip() and not l.startswith("#")]
    events = {run: read_events(H / run / "metrics_events.jsonl") for run in M1_ORDER}
    seconds = {run: per_paper_seconds(ev) for run, ev in events.items()}
    discovery = {run: defaultdict(float) for run in M1_ORDER}
    for run, ev in events.items():
        for e in ev:
            if (e.get("stage") == "discovery" and e.get("event") == "finished"
                    and e.get("duration_s") is not None and e.get("arxiv_id")):
                discovery[run][e["arxiv_id"]] += e["duration_s"]

    def validated(run, arxiv_id):
        path = H / run / "papers" / paper_key(arxiv_id) / "validation.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return (data.get("status") or data.get("validation_status")) == "ok"

    chosen = {}
    for a in ids:
        run = next((r for r in reversed(M1_ORDER) if a in seconds[r] and validated(r, a)), None) \
            or next((r for r in reversed(M1_ORDER) if a in seconds[r]), None)
        if run is None:
            raise SystemExit(f"no M1 timing for {a}")
        chosen[a] = run
    wsl_total = sum(seconds[chosen[a]][a] for a in ids)
    wsl_discovery = sum(discovery[chosen[a]].get(a, 0.0) for a in ids)

    # output and end-of-run workspace of the chosen copy of every paper
    out_bytes = workspace = 0
    for a in ids:
        root = H / chosen[a] / "papers" / paper_key(a)
        for dirpath, _, files in os.walk(root):
            rel_parts = Path(dirpath).relative_to(root).parts
            for name in files:
                size = (Path(dirpath) / name).stat().st_size
                workspace += size
                excluded = ("source" in rel_parts or "original_assets" in rel_parts
                            or name.startswith("source.archive"))
                if not excluded:
                    out_bytes += size

    wsl_peak = max(r["rss_peak_bytes"] for run in M1_ORDER for r in resource_summaries(events[run]))
    w_num = w_den = 0.0
    for run in M1_ORDER:
        for r in resource_summaries(events[run]):
            w_num += r["rss_mean_bytes"] * r["sampled_duration_s"]
            w_den += r["sampled_duration_s"]
    chosen_times = {a: seconds[chosen[a]][a] for a in ids}
    median_all = st.median(chosen_times.values())
    paper_pick = min(chosen_times.items(), key=lambda kv: abs(kv[1] - median_all))
    first_env = next((e for run in M1_ORDER for e in events[run] if "environment" in e), None)

    wall = wsl_total
    return {
        "member": MEMBER,
        "input_count": 5000,
        "wall_seconds": round(wall, 1),
        "rss_peak_bytes": int(wsl_peak),
        "paper_arxiv_id": paper_pick[0],
        "paper_wall_seconds": round(paper_pick[1], 3),
        "discovery_wall_seconds": round(wsl_discovery, 1),
        "rss_mean_bytes": round(w_num / w_den, 1),
        "disk_peak_bytes": int(workspace),
        "output_bytes": int(out_bytes),
        "discovery_scope": "sum_of_completed_discovery_operations_including_retries",
        "output_scope": ("m1_source_plus_metadata_and_other; excludes source archives, original_assets "
                         "and duplicate source tree"),
        "configuration": {"runtime": "WSL2 (local machine)", "accelerator": "CPU"},
        "reported_values": {
            "source": "user_confirmation",
            "measurement_environment": "WSL2",
            "basis_note": ("Measured on WSL2. Each of the 5000 IDs is counted once, from the "
                           "pass whose data is in the final corpus (newest validated pass; 30 IDs never "
                           "validated use the newest attempt). Wall and discovery are sums of the completed "
                           "stage durations of those passes (the A_PIPELINE config logs no pipeline/paper "
                           "stage); waits outside stages are not included. RSS peak and time-weighted RSS "
                           "mean come only from passes that wrote a resource summary (preserve and rest did "
                           "not). Disk peak is a lower bound: size of the chosen papers/ trees at the end of "
                           "the runs, temporary files not included. paper_* and output_bytes are measured."),
            "wall_time_hours": round(wall / 3600, 2),
            "discovery_hours": round(wsl_discovery / 3600, 2),
            "rss_peak_value": round(wsl_peak / 2**20, 2), "rss_peak_unit": "MiB",
            "rss_mean_value": round(w_num / w_den / 2**20, 2), "rss_mean_unit": "MiB",
            "disk_peak_value": round(workspace / 2**30, 2), "disk_peak_unit": "GiB",
            "output_value": round(out_bytes / 2**30, 2), "output_unit": "GiB",
            "paper_arxiv_id": paper_pick[0], "paper_wall_seconds": round(paper_pick[1], 3),
            "paper_measurement": ("WSL2, pass kept in the final corpus; sum of the paper's stage "
                                  "durations; paper closest to the median of the 5000 IDs"),
        },
    }


def put(path, row):
    data = json.loads(path.read_text(encoding="utf-8"))
    for i, run in enumerate(data["runs"]):
        if run["member"] == MEMBER:
            data["runs"][i] = row
            break
    else:
        raise SystemExit(f"{path}: no row for {MEMBER}")
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--book", type=Path, default=Path("."), help="root of the intro2DS-book clone")
    parser.add_argument("--write", action="store_true", help="write the rows into the JSON files")
    args = parser.parse_args()
    rows = {"m2": m2_row(), "m1": m1_row()}
    for name, row in rows.items():
        print(f"===== {name}"); print(json.dumps(row, indent=1, ensure_ascii=False))
    if args.write:
        put(args.book / "book/data/benchmarks/m2_results.json", rows["m2"])
        put(args.book / "book/data/m1_colab_time_ram.json", rows["m1"])
        print("written")


if __name__ == "__main__":
    main()

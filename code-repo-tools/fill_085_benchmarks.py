"""Fill the 24120085 rows of the Book Colab benchmark files (schema version 2).

Writes the ``member == "24120085"`` row of

* ``book/data/m1_colab_time_ram.json``
* ``book/data/benchmarks/m2_results.json``

using the measurements made on WSL2 (agreed by the team): every 5000-ID value
comes from the WSL2 passes, each ID counted once. Values that are composed from
several passes or are lower bounds are listed in ``estimated_fields`` (the Book
shows them with "≈"). ``configuration`` and ``reported_values`` state that the
row is WSL2, not Colab; the Colab measurements of the subsets are kept in
``reported_values`` as a reference only.

Reads only (nothing outside the two JSON files is changed):
  ~/m3work/m2_*/benchmark_<label>.json          WSL M2 passes
  ~/m3work/full/m2_24120085/*.parquet           merged M2 tables
  ~/m3work/full/colab_m2_20261204/colab_vs_wsl_summary.json
  ~/m3work/m1_*/<run>/metrics_events.jsonl, papers/   WSL M1 passes
  ~/m3work/full/colab_m1_20261204/                    Colab M1 runs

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
COLAB_M2 = H / "full/colab_m2_20261204/colab_vs_wsl_summary.json"
COLAB_M1_DIR = H / "full/colab_m1_20261204"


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
    colab = json.loads(COLAB_M2.read_text(encoding="utf-8"))
    ratio = colab["colab_over_wsl"]
    tables = {name: (H / "full/m2_24120085" / name).stat().st_size
              for name in ("elements.parquet", "hierarchy.parquet", "bibtex.parquet")}
    env = colab["colab_environment"]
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
        "configuration": {"runtime": "WSL2 (local machine), not Google Colab", "accelerator": "CPU",
                          "cpu_count": wsl_env.get("cpu_count"),
                          "total_ram_bytes": wsl_env.get("total_ram_bytes"),
                          "python_version": wsl_env.get("python_version")},
        "estimated_fields": ["wall_seconds"],
        "reported_values": {
            "source": "user_confirmation",
            "measurement_environment": "WSL2",
            "reference_basis": "wsl_passes_scaled_to_5000_ids",
            "basis_note": ("Measured on WSL2, not Colab. The range was processed in five sequential "
                           "passes (5007 attempts, 7 IDs processed twice); wall time is the sum of their "
                           "processing, export, merge, validation and checksum stages scaled to 5000 IDs. "
                           "RSS peak is the largest whole-run peak of the passes."),
            "colab_reference_only": {
                "publications": colab["publications"],
                "colab_end_to_end_seconds": round(colab["colab_end_to_end_s"], 1),
                "wsl_end_to_end_seconds": round(colab["wsl_end_to_end_s"], 1),
                "colab_over_wsl": round(ratio, 3),
                "colab_peak_rss_gib": round(colab["colab_peak_rss_gib"], 3),
                "outputs_byte_identical_to_wsl": all(r["same_bytes"] for r in colab["runs"]),
                "colab_estimate_5000_ids_seconds": round(wall_full * ratio, 1),
                "colab_python": env.get("python_version"), "colab_cpu_count": env.get("cpu_count"),
                "colab_total_ram_bytes": env.get("total_ram_bytes"),
                "code_commit": str(env.get("git_sha"))[:7],
            },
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
            "reported_values": {"measurement_environment": "WSL2", "estimated": True,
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

    # Colab M1 runs that finished
    colab = json.loads((COLAB_M1_DIR / "m1_colab_vs_wsl_summary.json").read_text(encoding="utf-8"))
    c_pipe = sum(v["colab"]["pipeline_s"] for v in colab.values())
    w_pipe = sum(v["wsl"]["pipeline_s"] for v in colab.values())
    c_disc = sum(v["colab"]["stage_sum_s"]["discovery"] for v in colab.values())
    w_disc = sum(v["wsl"]["stage_sum_s"]["discovery"] for v in colab.values())
    ratio, disc_ratio = c_pipe / w_pipe, c_disc / w_disc
    colab_runs = sorted(p for p in COLAB_M1_DIR.glob("colab_m1_*_20261204")
                        if (p / "metrics_events.jsonl").exists() and "selected_b" not in p.name)
    rss_peak, mean_num, mean_den, paper_pick = 0, 0.0, 0.0, None
    for run_dir in colab_runs:
        ev = read_events(run_dir / "metrics_events.jsonl")
        for r in resource_summaries(ev):
            rss_peak = max(rss_peak, r["rss_peak_bytes"])
            mean_num += r["rss_mean_bytes"] * r["sampled_duration_s"]
            mean_den += r["sampled_duration_s"]
        if "autoreserve" in run_dir.name:
            per = per_paper_seconds(ev)
            median = st.median(per.values())
            paper_pick = min(per.items(), key=lambda kv: abs(kv[1] - median))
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
        "configuration": {"runtime": "WSL2 (local machine), not Google Colab", "accelerator": "CPU"},
        "estimated_fields": ["wall_seconds", "rss_peak_bytes", "rss_mean_bytes", "disk_peak_bytes"],
        "reported_values": {
            "source": "user_confirmation",
            "measurement_environment": "WSL2",
            "reference_basis": "wsl_passes_each_id_counted_once",
            "basis_note": ("Measured on WSL2, not Colab. Each of the 5000 IDs is counted once, from the "
                           "pass whose data is in the final corpus (newest validated pass; 30 IDs never "
                           "validated use the newest attempt). Wall and discovery are sums of the completed "
                           "stage durations of those passes (the A_PIPELINE config logs no pipeline/paper "
                           "stage); waits outside stages are not included. RSS peak and time-weighted RSS "
                           "mean come only from passes that wrote a resource summary (preserve and rest did "
                           "not). Disk peak is a lower bound: size of the chosen papers/ trees at the end of "
                           "the runs, temporary files not included. paper_* and output_bytes are measured."),
            "colab_reference_only_sets": {k: {"papers": v["colab"]["papers"],
                                        "colab_pipeline_s": round(v["colab"]["pipeline_s"], 1),
                                        "wsl_pipeline_s": round(v["wsl"]["pipeline_s"], 1)}
                                    for k, v in colab.items()},
            "colab_over_wsl": round(ratio, 3),
            "colab_estimate_5000_ids_seconds": round(wsl_total * ratio, 1),
            "colab_rss_peak_value": round(rss_peak / 2**20, 2), "colab_rss_peak_unit": "MiB",
            "wall_time_hours": round(wall / 3600, 2),
            "discovery_hours": round(wsl_discovery / 3600, 2),
            "rss_peak_value": round(wsl_peak / 2**20, 2), "rss_peak_unit": "MiB",
            "rss_mean_value": round(w_num / w_den / 2**20, 2), "rss_mean_unit": "MiB",
            "disk_peak_value": round(workspace / 2**30, 2), "disk_peak_unit": "GiB",
            "output_value": round(out_bytes / 2**30, 2), "output_unit": "GiB",
            "paper_arxiv_id": paper_pick[0], "paper_wall_seconds": round(paper_pick[1], 3),
            "paper_measurement": ("WSL2, pass kept in the final corpus; sum of the paper's stage "
                                  "durations; paper closest to the median of the 5000 IDs"),
            "selected_b_note": ("selected_b (507 IDs) did not finish on Colab (two interrupted cold runs, "
                                "282 and 314 papers) and is not used in the ratio"),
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

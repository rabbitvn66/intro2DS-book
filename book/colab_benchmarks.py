"""Shared Colab benchmark tables and interactive charts for M1 and M2."""
import json
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

MEMBERS = ("24120027", "24120046", "24120058", "24120085")
DATA = Path(__file__).parent / "data"
FILES = {"m1": DATA / "m1_colab_time_ram.json", "m2": DATA / "benchmarks" / "m2_results.json"}


def load_runs(milestone):
    data = json.loads(FILES[milestone].read_text(encoding="utf-8"))
    if data["schema_version"] != 2 or data["milestone"] != milestone:
        raise ValueError("Sai schema benchmark Colab")
    if data["environment"] != "Google Colab CPU":
        raise ValueError("Bảng benchmark chỉ nhận phép đo Google Colab CPU")
    indexed = {}
    for run in data["runs"]:
        member = str(run["member"])
        if member not in MEMBERS or member in indexed:
            raise ValueError(f"Range không hợp lệ hoặc trùng: {member}")
        if run["input_count"] != 5000:
            raise ValueError("Benchmark toàn range cần đúng 5.000 ID")
        for key in ("wall_seconds", "rss_peak_bytes", "output_bytes"):
            value = run.get(key)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0):
                raise ValueError(f"{member}: {key} phải là số dương hoặc null")
        indexed[member] = run
    if set(indexed) != set(MEMBERS):
        raise ValueError("Cần giữ đủ bốn range trong mẫu benchmark")
    return [indexed[member] for member in MEMBERS]


def table(runs, milestone):
    rows = []
    for run in runs:
        wall, rss = run["wall_seconds"], run["rss_peak_bytes"]
        row = {"Range": run["member"], "Cỡ tập ID": run["input_count"],
               "Wall time (giây)": wall, "Wall time (giờ)": wall / 3600 if wall is not None else None,
               "RAM RSS cực đại (MiB)": rss / 1024**2 if rss is not None else None}
        if milestone == "m2":
            output = run.get("output_bytes")
            row["Giây/publication"] = wall / run["input_count"] if wall is not None else None
            row["Đầu ra (MiB)"] = output / 1024**2 if output is not None else None
        rows.append(row)
    frame = pd.DataFrame(rows)
    formats = {name: "{:,.2f}" for name in frame.columns if name not in ("Range", "Cỡ tập ID")}
    formats["Cỡ tập ID"] = "{:,.0f}"
    return frame.style.hide(axis="index").format(formats, na_rep="Chưa có số đo")


def figures(runs):
    for key, divisor, title, axis in (
        ("wall_seconds", 3600, "Thời gian xử lý trên Colab CPU", "Wall time (giờ)"),
        ("rss_peak_bytes", 1024**2, "RAM cực đại trên Colab CPU", "RSS cực đại (MiB)"),
    ):
        values = [run[key] / divisor if run[key] is not None else None for run in runs]
        fig = go.Figure(go.Bar(x=[r["member"] for r in runs], y=values,
                              marker_color=["#168678", "#4C72B0", "#D69A2D", "#8C77AB"],
                              hovertemplate="Range %{x}<br>%{y:,.2f}<extra></extra>"))
        for run, value in zip(runs, values):
            if value is None:
                fig.add_annotation(x=run["member"], y=.08, yref="paper", text="Chưa có số đo",
                                   showarrow=False, font=dict(size=11, color="#666666"))
        fig.update_layout(template="plotly_white", title=title, yaxis_title=axis,
                          xaxis=dict(title="Range", type="category", categoryorder="array",
                                     categoryarray=list(MEMBERS), tickvals=list(MEMBERS), range=[-.5, len(MEMBERS)-.5]),
                          showlegend=False, height=420)
        if all(value is None for value in values):
            fig.update_yaxes(range=[0, 1], showticklabels=False)
        yield fig

# The reference and planning views are intentionally separate from schema-2
# measured runs. Never feed an estimated/reference value into figures(runs).
def load_group_reference():
    data = json.loads((DATA / "benchmarks" / "group_reference.json").read_text(encoding="utf-8"))
    if data["schema_version"] != 1 or data["planning"]["status"] != "ESTIMATED_NOT_MEASURED":
        raise ValueError("Sai schema/trạng thái dữ liệu tham chiếu")
    records = {row["member"]: row for row in data["members"]}
    if len(data["members"]) != len(MEMBERS) or set(records) != set(MEMBERS):
        raise ValueError("Dữ liệu tham chiếu phải có đủ bốn thành viên")
    return data, records


def reference_table(milestone):
    _, records = load_group_reference()
    rows = []
    for member in MEMBERS:
        r = records[member][milestone]
        wall, rss = r["wall_seconds"], r["rss_peak_bytes"]
        row = {"Range": member, "Môi trường": r["environment"], "Phạm vi": r["scope"],
               "Giờ tham chiếu": wall / 3600 if wall is not None else None,
               "RSS tham chiếu (MiB)": rss / 2**20 if rss is not None else None}
        if milestone == "m2":
            row["Đầu ra tham chiếu (MB)"] = r.get("output_mb")
        row["Trạng thái"] = r["status"]
        rows.append(row)
    df = pd.DataFrame(rows)
    formats = {col: "{:,.2f}" for col in df.columns if col.startswith(("Giờ", "RSS", "Đầu ra"))}
    return df.style.hide(axis="index").format(formats, na_rep="Chưa xác minh")


def planning_rows(milestone):
    data, _ = load_group_reference()
    scenario = data["planning"][milestone]
    rows = []
    for member in MEMBERS:
        corpus = json.loads((DATA / "corpus_results" / f"{member}.json").read_text(encoding="utf-8"))
        if corpus["member"] != member or corpus["m1"]["assigned"] != 5000:
            raise ValueError(f"Sai phạm vi corpus: {member}")
        row = {"Range": member, "ID được giao": corpus["m1"]["assigned"],
               "Version": corpus["m1"]["versions"]}
        if milestone == "m1":
            workload = corpus["m1"]["versions"]
            denominator = scenario["reference_versions"]
        else:
            workload = corpus["m2"]["versions_with_tex"]
            denominator = scenario["reference_tex_versions"]
            row["Version có TeX"] = workload
        wall = scenario["reference_wall_seconds"] * workload / denominator
        row["Giờ ước tính"] = wall / 3600
        row["Giây/ID ước tính"] = wall / row["ID được giao"]
        row["RAM dự trù (MiB)"] = scenario["rss_budget_mib"]
        if milestone == "m2":
            table_rows = corpus["m2"].get("partial_qa", {}).get("table_rows")
            if not table_rows:
                table_rows = {"elements": corpus["m2"]["elements_after"] + corpus["m2"]["output_root_versions"],
                              "hierarchy": corpus["m2"]["elements_before"], "bibtex": corpus["m2"]["bibtex_after"]}
            row["Đầu ra ước tính (MB)"] = sum(
                item["historical_reported_mb"] * table_rows[item["table"]] / item["historical_rows"]
                for item in scenario["output_rows"])
        rows.append(row)
    return rows


def planning_table(milestone):
    df = pd.DataFrame(planning_rows(milestone))
    formats = {col: "{:,.2f}" for col in df.columns if col != "Range"}
    for col in ("ID được giao", "Version", "Version có TeX", "RAM dự trù (MiB)"):
        if col in df.columns:
            formats[col] = "{:,.0f}"
    return df.style.hide(axis="index").format(formats)


def planning_figures(milestone):
    rows = planning_rows(milestone)
    axes = [("Giờ ước tính", "Wall time dự toán (giờ)")]
    if milestone == "m2":
        axes.append(("Đầu ra ước tính (MB)", "Dung lượng dự toán (MB)"))
    for key, label in axes:
        fig = go.Figure(go.Bar(x=[r["Range"] for r in rows], y=[r[key] for r in rows],
                              marker=dict(color=["#168678", "#4C72B0", "#D69A2D", "#8C77AB"],
                                          pattern=dict(shape="/")),
                              hovertemplate="Range %{x}<br>Ước tính: %{y:,.2f}<extra></extra>"))
        fig.update_layout(template="plotly_white", title=f"{label} — KỊCH BẢN GIẢ ĐỊNH",
                          yaxis_title=label, xaxis=dict(title="Range", type="category",
                          categoryorder="array", categoryarray=list(MEMBERS)),
                          showlegend=False, height=390)
        yield fig

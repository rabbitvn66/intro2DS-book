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

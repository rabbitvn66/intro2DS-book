"""Offline presentation helpers for per-range corpus summaries in data/."""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

DATA = Path(__file__).parent / "data" / "corpus_results"
pio.renderers.default = "plotly_mimetype"
COLORS = {"ok": "#168678", "partial": "#D69A2D", "empty": "#7D9EB5",
          "no_tex": "#7D9EB5", "failed": "#C44E52", "pending": "#8C77AB",
          "skipped": "#999999", "missing": "#555555"}


def load_ranges():
    ranges, pending = [], []
    for path in sorted(DATA.glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if row.get("status") != "available":
            pending.append(str(row["member"]))
            continue
        assert row["schema_version"] == 1
        assert row["m1"]["assigned"] == row["expected_publications"]
        assert sum(row["m2"]["version_status"].values()) == row["m2"]["versions"]
        assert (sum(row["m2"]["publication_status"].values()) + row["m2"]["publications_missing"]
                == row["expected_publications"])
        ranges.append(row)
    if not ranges:
        raise ValueError("Không có snapshot corpus đã xác minh trong data/corpus_results")
    return ranges, pending


def table(rows, percent=(), decimals=()):
    frame = pd.DataFrame(rows)
    formats = {c: "{:,.0f}" for c in frame.select_dtypes(include="number").columns}
    formats.update({c: "{:.2%}" for c in percent})
    formats.update({c: "{:,.2f}" for c in decimals})
    return frame.style.hide(axis="index").format(formats, na_rep="Không có số đo")


def stacked(ranges, milestone, title):
    field = "extract_status" if milestone == "m1" else "version_status"
    states = sorted({state for r in ranges for state in r[milestone][field]})
    fig = go.Figure()
    for state in states:
        fig.add_bar(x=[r["member"] for r in ranges], y=[r[milestone][field].get(state, 0) for r in ranges],
                    name=state, marker_color=COLORS.get(state),
                    hovertemplate="Range %{x}<br>"+state+": %{y:,} version<extra></extra>")
    fig.update_layout(barmode="stack", title=title, xaxis_title="Range", xaxis_type="category",
                      yaxis_title="Số version ghi nhận", template="plotly_white", height=420)
    return fig


def coverage_frames(ranges):
    frames = []
    for row in ranges:
        frame = pd.read_csv(DATA / row["coverage_file"], dtype={"arxiv_id": str})
        frame.insert(0, "member", row["member"])
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)

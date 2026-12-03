"""Offline presentation helpers for per-range corpus summaries in data/."""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

DATA = Path(__file__).parent / "data" / "corpus_results"
pio.renderers.default = "plotly_mimetype"
COLORS = {"ok": "#168678", "partial": "#D69A2D", "empty": "#7D9EB5",
          "no_tex": "#7D9EB5", "failed": "#C44E52", "pending": "#8C77AB",
          "skipped": "#999999", "missing": "#555555", "ok_or_partial": "#4C72B0"}


def strict_count(summary, level, status="ok"):
    """A combined output count does not identify individual parser statuses."""
    counts = summary[f"{level}_status"]
    if "ok_or_partial" in counts and status in ("ok", "partial"):
        return None
    return counts.get(status, 0)


def usage_count(summary, level):
    counts = summary[f"{level}_status"]
    return sum(counts.get(key, 0) for key in ("ok", "partial", "ok_or_partial"))


def total_known(values):
    values = list(values)
    return None if any(v is None for v in values) else sum(values)


def group_summary(ranges):
    """Pool counts over the same ranges; unavailable classifications stay null."""
    assigned = sum(r["expected_publications"] for r in ranges)
    complete = sum(r["m1"]["complete"] for r in ranges)
    usable = sum(usage_count(r["m2"], "publication") for r in ranges)
    return {"ranges": len(ranges), "assigned": assigned,
            "m1_observed": sum(r["m1"]["observed"] for r in ranges),
            "m1_complete": complete, "m1_complete_rate": complete / assigned,
            "m1_versions": sum(r["m1"]["versions"] for r in ranges),
            "m2_usable": usable, "m2_usage_rate": usable / assigned,
            "m2_ok": total_known(strict_count(r["m2"], "publication") for r in ranges),
            "m2_partial": total_known(strict_count(r["m2"], "publication", "partial") for r in ranges),
            "m2_no_tex": sum(r["m2"]["publication_status"].get("no_tex", 0) for r in ranges),
            "m2_failed": sum(sum(v for k, v in r["m2"]["publication_status"].items()
                                 if k not in ("ok", "partial", "ok_or_partial", "no_tex")) for r in ranges),
            "m2_missing": sum(r["m2"]["publications_missing"] for r in ranges)}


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
    # Avoid binary-float ties such as 18351/20000 rendering as 91.75%.
    def format_percent(value):
        rounded = (Decimal(str(value)) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return f"{rounded}%"
    formats.update({c: format_percent for c in percent})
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

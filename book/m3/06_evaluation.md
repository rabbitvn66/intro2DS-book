---
title: 6. Experiments & Evaluation
short_title: 06. Evaluation
label: m3-06-evaluation
execute:
  cache: false
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 6. Experiments & Evaluation

## 6.1. Phạm vi, ground truth và MRR@5

Kết quả thuộc một lần chạy model chung của nhóm, với split theo publication
được mô tả ở [chương 5](05_modeling.md). Mẫu số đánh giá là entry có GT của
partition được chấm. Entry GT trống không được biến thành một lỗi xếp hạng hoặc
một nhãn âm đã xác minh. Phạm vi `all_entries` của predictions rộng hơn tập Q
đánh giá này.

Theo [yêu cầu M3](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/matching/),
điểm của mỗi query là nghịch đảo vị trí GT trong top-5; GT ngoài top-5 nhận 0:

$$
\mathrm{MRR@5}=\frac{1}{|Q|}\sum_{q\in Q}
\begin{cases}1/\mathrm{rank}_q,&\mathrm{rank}_q\leq5,\\0,&\text{otherwise}.\end{cases}
$$

Các điểm holdout dưới đây là micro-average theo entry. Khoảng tin cậy chính
lấy bootstrap **theo publication**, 1.000 lần với seed 2026: lấy lại các paper
có hoàn lại, giữ mọi entry của paper được lấy rồi tính lại tổng RR chia tổng Q.
Đây là trung bình có trọng số theo entry trong mỗi mẫu, khác tiêu chí CV
manual-paper macro. Khoảng tin cậy phản ánh tập paper được lấy mẫu, chưa bao
phủ sai số gán nhãn hoặc mọi thay đổi của candidate pool.

```{code-cell} python
:tags: [remove-input]
import sys
from pathlib import Path
from IPython.display import display
import pandas as pd
import plotly.graph_objects as go
for base in [Path.cwd(), *Path.cwd().parents]:
    if (base / "model_results.py").is_file():
        sys.path.insert(0, str(base)); break
import model_results as mr
data = mr.load()
metrics, experiments, summary = data["metrics"], data["experiments"], data["summary"]
display(mr.table([{"Model chọn qua CV": mr.MODELS[summary["selected_model"]],
    "Paper test": summary["test_papers"], "Entry test có GT": summary["test_entries"],
    "MRR@5 test": summary["mrr_at_5"], "CI95 thấp": summary["test_ci95"]["low"],
    "CI95 cao": summary["test_ci95"]["high"], "Dòng predictions toàn split": summary["predictions"]}],
    decimals=["MRR@5 test", "CI95 thấp", "CI95 cao"]))
```

Snapshot model có số GT manual khác tập replay rule ở [chương 3](03_labelling.md).
Bảng đối chiếu giữ riêng hai phạm vi; kết quả model không thay thế precision/
recall của replay. Các entry có GT ở replay nhưng trống trong model thuộc train,
nên không tự thêm chúng vào nhãn của artifact đã chạy.

```{code-cell} python
:tags: [remove-input]
display(mr.table(data["label_snapshot_comparison"].rename(columns={"member_id":"Range",
    "replay_manual_gt":"GT manual trong replay", "model_manual_gt":"GT manual trong model",
    "difference":"Chênh lệch model - replay"})))
display(mr.table(data["label_snapshot_differences"].rename(columns={"member_id":"Range",
    "arxiv_id":"Publication", "citation_key":"Citation key", "replay_gt":"GT replay",
    "model_gt":"GT model", "partition":"Partition"})))
```

## 6.2. Baseline và so sánh model

Title baseline xếp hạng trực tiếp bằng `title_similarity`, dùng cùng cách phá
hòa và top-5 của pipeline. Baseline ngẫu nhiên là kỳ vọng giải tích
$H_{\min(5,n)}/n$ trên từng entry có nhãn với $n$ candidate; không phải một lần
shuffle được chọn vì điểm tốt. Các model học dùng kết quả CV train của từng
lưới như chương 5, rồi báo cáo cùng valid/test split.

```{code-cell} python
:tags: [remove-input]
comparison = []
for name, label in mr.MODELS.items():
    item = experiments[name]
    comparison.append({"Phương án": label,
        "CV train manual macro": (item.get("selection") or {}).get("cv_mrr_at_5"),
        "Valid MRR@5": item["valid"]["mrr_at_5"], "Test MRR@5": item["test"]["mrr_at_5"],
        "Test manual": item["test"]["manual"]["mrr_at_5"], "Test auto": item["test"]["auto"]["mrr_at_5"],
        "Model xuất predictions": name == summary["selected_model"]})
display(mr.table(comparison, decimals=["CV train manual macro", "Valid MRR@5", "Test MRR@5", "Test manual", "Test auto"]))
fig = go.Figure()
for part, color in [("valid", "#7D9EB5"), ("test", "#168678")]:
    fig.add_bar(x=list(mr.MODELS.values()), y=[experiments[name][part]["mrr_at_5"] for name in mr.MODELS],
                name=part, marker_color=color, hovertemplate="%{x}<br>MRR@5 %{y:.6f}<extra>%{fullData.name}</extra>")
buttons = []
for pool, label in [(None, "Tất cả GT"), ("manual", "Manual"), ("auto", "Auto")]:
    values = [[(experiments[name][part] if pool is None else experiments[name][part][pool])["mrr_at_5"]
               for name in mr.MODELS] for part in ["valid", "test"]]
    buttons.append(dict(label=label, method="update", args=[{"y": values}, {"title": f"MRR@5 holdout — {label}"}]))
fig.update_layout(barmode="group", template="plotly_white", yaxis_title="MRR@5", yaxis_range=[0,1.03],
                  title="MRR@5 holdout — Tất cả GT", updatemenus=[dict(buttons=buttons, x=0, y=1.18)])
fig.show()
```

Trong snapshot này, Logistic Regression có test MRR nhỉnh hơn LightGBM, trong
khi LightGBM được chọn bởi CV train. Title baseline cũng đạt điểm cao trên
holdout. Các chênh lệch nhỏ trên ít paper chưa chứng minh một họ model luôn
tốt hơn, hoặc feature phức tạp hơn luôn mang lại cải thiện. Không chọn lại
model chỉ từ thứ tự điểm test trong bảng.

## 6.3. Manual/auto, từng range và độ khó

```{code-cell} python
:tags: [remove-input]
pool_rows = []
for part in ["valid", "test"]:
    for pool in ["manual", "auto"]:
        item = metrics[part][pool]; ci = item["ci95"]
        pool_rows.append({"Partition": part, "Pool": pool, "Paper": item["papers_total"], "Q": item["entries"],
            "MRR@5": item["mrr_at_5"], "CI95 thấp": ci["low"], "CI95 cao": ci["high"]})
display(mr.table(pool_rows, decimals=["MRR@5", "CI95 thấp", "CI95 cao"]))
member_rows = [{"Range": member, "Q test (manual + auto)": item["entries"], "MRR@5": item["mrr_at_5"],
                "CI95 thấp": item["ci95"]["low"], "CI95 cao": item["ci95"]["high"]}
               for member, item in metrics["test"]["by_member"].items()]
display(mr.table(member_rows, decimals=["MRR@5", "CI95 thấp", "CI95 cao"]))
difficulty = [{"Nhóm": name, "Q test": item["entries"], "MRR@5": item["mrr_at_5"]}
              for name, item in metrics["test"]["by_difficulty"].items()]
display(mr.table(difficulty, decimals=["MRR@5"]))
```

Điểm auto bằng 1 trong tập test này là mức đồng thuận với pseudo-label trên
bốn paper được chọn, không phải precision toàn auto pool. Nhóm `hard` nhỏ và
có điểm thấp hơn; `unspecified` là manual chưa gán mức độ khó, không được coi
là easy. Khoảng tin cậy chạm 1 không bảo đảm mọi publication ngoài split đều
được đối sánh đúng.

## 6.4. Ablation theo nhóm feature

Ablation dùng Logistic Regression, giữ `C` đã chọn của mô hình đủ feature rồi
bỏ lần lượt một nhóm. Các nhóm gồm title base, title fuzzy, title relative,
author, year, ID và other. Đây là phép thử theo nhóm trong cùng pipeline,
không phải điểm đóng góp độc lập của từng feature.

```{code-cell} python
:tags: [remove-input]
full = experiments["logistic_regression"]["test"]["mrr_at_5"]
ablation = []
for name, item in experiments["ablation"]["runs"].items():
    ablation.append({"Nhóm bị bỏ": item["dropped_group"], "Số cột bị bỏ": len(item["dropped_columns"]),
        "C giữ cố định": item["hyperparameters"]["C"], "Test MRR@5": item["test"]["mrr_at_5"],
        "Delta so với LR đủ feature": item["test"]["mrr_at_5"] - full})
display(mr.table(ablation, decimals=["Test MRR@5", "Delta so với LR đủ feature"]))
fig = go.Figure(go.Bar(x=[r["Delta so với LR đủ feature"] for r in ablation],
    y=[r["Nhóm bị bỏ"] for r in ablation], orientation="h",
    hovertemplate="Bỏ %{y}<br>Delta MRR@5 %{x:+.6f}<extra></extra>"))
fig.add_vline(x=0, line_color="#555555")
fig.update_layout(template="plotly_white", title="Ablation: thay đổi test MRR so với LR đủ feature",
                  xaxis_title="MRR sau khi bỏ nhóm − MRR đủ feature", yaxis_title="Nhóm feature")
fig.show()
```

Bỏ nhóm tác giả làm điểm giảm trong thử nghiệm này; các phép bỏ nhóm khác có
thể tăng nhẹ điểm test. Kết quả không ủng hộ kết luận mọi nhóm đều cần thiết
hoặc thêm feature luôn tốt hơn. Các biến tương quan có thể thay thế nhau và
holdout nhỏ làm chênh lệch vài thứ hạng thay đổi MRR quan sát được.

## 6.5. Masking tín hiệu ID

Thí nghiệm che `arxiv_id_match` theo entry ở các mức 0%, 25%, 50% và 100%,
dùng cùng seed 2026. Mỗi mức được train và chọn siêu tham số lại bằng CV;
split, GT và tập candidate giữ theo contract đầu vào. Như vậy số đo bao gồm
cả thay đổi feature lẫn lựa chọn cấu hình ở mức che tương ứng. Các cột
`auto_*` vẫn bị loại khỏi model.

```{code-cell} python
:tags: [remove-input]
mask_rows = []
for level, item in sorted(experiments["mask"]["levels"].items(), key=lambda kv:float(kv[0])):
    for name in experiments["mask"]["models"]:
        model = item[name]
        mask_rows.append({"Mức che": float(level), "Model": mr.MODELS[name],
            "CV manual macro": model["selection"]["cv_mrr_at_5"],
            "Test MRR@5": model["test"]["mrr_at_5"], "Test manual": model["test"]["manual"]["mrr_at_5"],
            "Pair test còn ID khác null": item["id_feature_nonnull_rate"]["test"]["rate"],
            "Feature bị bỏ do toàn null": ", ".join(model["features_dropped_all_null"])})
display(mr.table(mask_rows, decimals=["Mức che", "CV manual macro", "Test MRR@5", "Test manual", "Pair test còn ID khác null"]))
fig = go.Figure()
for label in [mr.MODELS[name] for name in experiments["mask"]["models"]]:
    rows = [r for r in mask_rows if r["Model"] == label]
    fig.add_scatter(x=[100*r["Mức che"] for r in rows], y=[r["Test MRR@5"] for r in rows],
                    mode="lines+markers", name=label, hovertemplate="Che %{x:.0f}%<br>MRR@5 %{y:.6f}<extra>%{fullData.name}</extra>")
fig.update_layout(template="plotly_white", title="MRR@5 test theo mức che feature ID",
                  xaxis_title="% entry được chọn che theo hash", yaxis_title="MRR@5", yaxis_range=[0.98,1.001])
fig.show()
```

Ở mức 100%, feature ID toàn null được loại khi fit. Trong holdout này, test
MRR không giảm khi che ID; điều đó chưa chứng minh ID không hữu ích ở mọi
tập dữ liệu. Tỷ lệ pair còn ID khác null dùng mẫu số là toàn bộ pair của các
paper test, khác tỷ lệ entry được chọn che và khác Q có GT.

## 6.6. Candidate pool và các entry chưa đứng đầu

```{code-cell} python
:tags: [remove-input]
candidate = experiments["candidate_distribution"]
display(mr.table([{"Paper test": candidate["papers"], "Candidate/paper nhỏ nhất": candidate["min"],
    "Trung vị": candidate["median"], "Lớn nhất": candidate["max"],
    "Entry test có tín hiệu ID": candidate["entries_with_extracted_arxiv_id_rate"]["numerator"],
    "Q test": candidate["entries_with_extracted_arxiv_id_rate"]["denominator"]}], decimals=["Trung vị"]))
test = data["test_entries"]
rank_counts = test["rank"].fillna(0).value_counts().sort_index()
fig = go.Figure(go.Bar(x=["Ngoài top-5" if int(v)==0 else f"Rank {int(v)}" for v in rank_counts.index],
                      y=rank_counts.values, hovertemplate="%{x}: %{y:,} entry<extra></extra>"))
fig.update_layout(template="plotly_white", title="Vị trí GT trong predictions test", yaxis_title="Số entry có GT")
fig.show()
failures = test[test["rank"].isna() | test["rank"].ne(1)]
display(mr.table(failures[["member_id","arxiv_id","citation_key","groundtruth_arxiv_id","cand_1","rank"]]
    .rename(columns={"member_id":"Range","arxiv_id":"Publication","citation_key":"Citation key",
                     "groundtruth_arxiv_id":"GT","cand_1":"Top-1","rank":"Rank GT"})))
```

Các entry không đứng đầu của model được chọn tập trung trong một paper manual
của `24120058`; GT vẫn nằm trong top-3. Phân tích này mô tả thứ hạng trên GT
của snapshot, chưa xác minh lại mọi metadata của các candidate về học thuật.

## 6.7. Chi phí chạy và khả năng đối chiếu

```{code-cell} python
:tags: [remove-input]
timing = data["timing"]
environment = timing["environment"]
display(mr.table([{"Hệ điều hành": environment["platform"],
    "CPU": environment["cpu_model"], "CPU logic": environment["cpu_count"],
    "RAM môi trường (GiB)": environment["total_ram_bytes"]/2**30}],
    decimals=["RAM môi trường (GiB)"]))
display(mr.table([{"Thư viện": name, "Phiên bản": version}
                  for name, version in metrics["versions"].items()]))
display(mr.table([{"Wall toàn gói (s)": timing["wall_seconds"],
    "Wall toàn gói (phút)": timing["wall_seconds"]/60,
    "Peak RSS getrusage (GiB)": timing["peak_rss_bytes_getrusage"]/2**30,
    "Mẫu RSS": timing["rss_sampled"]["n"]}],
    decimals=["Wall toàn gói (s)", "Wall toàn gói (phút)", "Peak RSS getrusage (GiB)"]))
groups = {name: seconds for name, seconds in timing["group_wall_seconds"].items()
          if name != "run_experiments (tổng các thí nghiệm)"}
stages = [{"Công đoạn": name, "Wall (s)": seconds} for name, seconds in groups.items()]
unassigned = timing["wall_seconds"] - sum(groups.values())
def timing_row(name, seconds):
    return {"Công đoạn": name, "Wall (s)": f"{seconds:,.1f}", "Wall (phút)": f"{seconds/60:,.2f}",
            "% wall toàn gói": f"{100*seconds/timing['wall_seconds']:.2f}%"}
display(mr.table([timing_row(r["Công đoạn"], r["Wall (s)"]) for r in stages]
                 + [timing_row("Phần wall chưa gán cho công đoạn nào ở trên", unassigned)]))
mask_seconds = groups["mask (thí nghiệm che)"]
print(f"Bỏ thí nghiệm che: {timing['wall_seconds']:,.1f} - {mask_seconds:,.1f} = "
      f"{timing['wall_seconds']-mask_seconds:,.1f} s, khoảng {(timing['wall_seconds']-mask_seconds)/60:.1f} phút.")
fig = go.Figure(go.Bar(x=[r["Wall (s)"] for r in stages], y=[r["Công đoạn"] for r in stages],
                      orientation="h", hovertemplate="%{y}<br>%{x:.3f} s<extra></extra>"))
fig.update_layout(template="plotly_white", height=480, title="Thời gian theo công đoạn của gói thí nghiệm", xaxis_title="Giây")
fig.show()
```

Wall toàn gói gồm CV theo lưới, ablation, masking, refit, predict và evaluate.
`run_experiments` là công đoạn cha đã chứa các thí nghiệm con nên không được
cộng thêm vào tổng các con. Mẫu số của cột phần trăm là wall toàn gói; dòng cuối
là phần wall không thuộc công đoạn nào được đo riêng ở trên (gồm cả phần chi phí
của `run_experiments` ngoài các thí nghiệm con). Thí nghiệm che chiếm phần lớn
thời gian, nên nếu bỏ nó thì phần còn lại khoảng 13 phút. Con số này chỉ là phép
trừ từ báo cáo, không phải một lần chạy lại không có thí nghiệm che. Report ghi môi trường Linux trên WSL2; RAM trong
bảng là dung lượng hệ điều hành của môi trường chạy nhìn thấy. Số đo này có
phạm vi riêng với benchmark thu thập M1 và benchmark parser M2. Chưa có đối
chứng tốc độ giữa các model trong cùng điều kiện đo.

Gói nguồn là `model_r2_20261203.zip` tại
[Drive chia sẻ](https://drive.google.com/drive/folders/1iZz2TpGrALcVPCsjpc8daHgOM8hyzrf4).
`provenance.json` lưu checksum gói và các report; outputs, MRR và CI theo paper
được tính lại từ predictions để đối chiếu. Input pairs/labels/masked pairs và
dataset xuất cuối chưa có byte nguồn trong gói này để kiểm tra lại toàn bộ.
Các con số ở chương này gắn với snapshot nhãn, split và candidate pool đã ghi,
không phải phép đo precision toàn corpus hoặc kiểm định sáu bảng công bố.


---
title: 4. Feature Engineering & Analysis
short_title: 04. Features
label: m3-04-features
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

# 4. Feature Engineering & Analysis

## 4.1. Biểu diễn bài toán và thiết kế đặc trưng

Bài toán reference matching được tổ chức theo hướng xếp hạng ứng viên (ranking). Mỗi mục BibTeX là một truy vấn; mỗi reference của cùng publication là một ứng viên. Nhóm chuyển đổi mỗi cặp entry–reference thành một vector đặc trưng số và Boolean, để mô hình có thể học cách phân biệt ứng viên đúng với các ứng viên còn lại.

Với entry $e_i$, reference $r_j$ và tập ứng viên $R_p$ của publication $p$, vector đặc trưng được biểu diễn như sau:

$$
\mathbf{x}_{ij} = \phi(e_i,r_j,R_p).
$$

Việc đưa $R_p$ vào hàm biểu diễn cho phép xây dựng các đặc trưng tương đối, chẳng hạn như thứ hạng độ tương đồng tiêu đề của một ứng viên so với những ứng viên khác của cùng entry. Quy trình tiền xử lý metadata và sinh ứng viên được mô tả tại [chương 2](#m3-02-preprocessing).

Nhóm xây dựng **23 đặc trưng** cho model, bao gồm 4 đặc trưng cơ sở và 19 đặc trưng bổ sung. Chúng được phân thành sáu nhóm theo nguồn tín hiệu:

```{code-cell} python
:tags: [remove-input]
import matplotlib.pyplot as plt

names = ['Title', 'Author', 'Year', 'Identifier', 'Title relative', 'Candidate count']
counts = [9, 5, 2, 1, 5, 1]
fig, ax = plt.subplots(figsize=(7, 3.3))
bars = ax.barh(names[::-1], counts[::-1])
ax.bar_label(bars, padding=4)
ax.set(xlim=(0, 11), xlabel='Số đặc trưng', title='23 đặc trưng đầu vào model theo nhóm tín hiệu')
ax.spines[['top','right']].set_visible(False)
fig.tight_layout()
plt.show()
plt.close(fig)
```

*Hình 4.1. Phân bố số feature theo nhóm, được xác định từ danh sách `FEATURE_NAMES` trong mã nguồn, không phải kết quả đo trên corpus.*

Các đặc trưng được lựa chọn dựa trên những vấn đề thường gặp khi đối sánh metadata: tiêu đề khác cách định dạng hoặc bị rút gọn, tên tác giả viết tắt, khác biệt năm giữa preprint và bản xuất bản, thiếu định danh trực tiếp, và độ khó khác nhau giữa các tập ứng viên.

Nhóm sử dụng các phép đo chuỗi cổ điển, không sử dụng embeddings hoặc mô hình ngôn ngữ pretrained trong bước feature engineering hiện tại. Các đặc trưng cũng không sử dụng nội dung cây hierarchy của M2. Điều này giúp từng tín hiệu có thể được giải thích trực tiếp và giảm phụ thuộc vào tài nguyên bên ngoài.

## 4.2. Title-based Features

Tiêu đề là một trong những trường metadata có khả năng phân biệt công trình, nhưng phép so sánh bằng nhau tuyệt đối không đủ để xử lý khác biệt giữa BibTeX và Semantic Scholar. Do đó, nhóm sử dụng nhiều phép đo bổ sung cho nhau, từ so sánh toàn chuỗi đến so sánh tập từ và các chuỗi ký tự con.

Gọi $a$ và $b$ là hai tiêu đề sau `normalize_title()`. Tất cả phép đo similarity chỉ được tính khi cả hai tiêu đề đều có nội dung sử dụng được.

### So sánh toàn chuỗi và từng phần

`title_similarity` sử dụng `rapidfuzz.fuzz.ratio(a, b) / 100`. Đây là normalized Indel similarity, không phải phép tính khoảng cách Levenshtein thông thường. Với hai chuỗi không rỗng, có thể diễn giải điểm này qua độ dài dãy con chung dài nhất (LCS):

$$
s_{\mathrm{ratio}}(a,b)=\frac{2\,\mathrm{LCS}(a,b)}{|a|+|b|}.
$$

Điểm càng gần 1 thì mức độ giống nhau của toàn chuỗi càng cao. Ví dụ `ab` và `ac` có điểm 0,5. Tuy nhiên, khi tiêu đề bị rút ngắn hoặc các từ đổi vị trí, điểm toàn chuỗi có thể giảm dù hai bản ghi mô tả cùng công trình.

Để bổ sung cho phép đo này:

- `title_token_set_similarity` dùng `fuzz.token_set_ratio() / 100`, so sánh dựa trên tập từ, chịu được đảo thứ tự, lặp từ và trường hợp tập từ của một tiêu đề nằm trong tiêu đề kia.
- `title_partial_similarity` dùng `fuzz.partial_ratio() / 100`, tìm sự tương đồng của chuỗi ngắn với một vùng phù hợp trong chuỗi dài hơn.
- `title_compact_similarity` dùng `fuzz.ratio() / 100` sau khi bỏ mọi khoảng trắng, nhằm khắc phục lỗi tách từ như `h 0` và `h0`.
- `title_exact_match` kiểm tra hai tiêu đề chuẩn hóa có bằng nhau hay không. Đây là tín hiệu khớp mạnh nhưng không đủ để tự xác nhận hai công trình là một.

Các phép đo partial và token set có thể cho điểm 1 ngay cả khi hai tiêu đề khác nhau đáng kể về độ dài hoặc nội dung bổ sung. Vì vậy, nhóm kết hợp chúng với các tín hiệu kiểm tra độ phủ và độ dài.

### So sánh tập từ và trigram ký tự

`title_token_jaccard` sử dụng Jaccard similarity trên hai tập từ $A$ và $B$:

$$
J(A,B)=\frac{|A\cap B|}{|A\cup B|}.
$$

Ví dụ `red star` và `red sun` có một từ chung trên ba từ phân biệt, do đó điểm Jaccard bằng $1/3$. Phép đo này phản ánh độ phủ từ, đồng thời không phụ thuộc thứ tự xuất hiện.

`title_char_ngram_similarity` dùng cùng công thức Jaccard nhưng trên tập trigram ký tự. Một trigram là một chuỗi gồm ba ký tự liên tiếp, bao gồm cả khoảng trắng nếu xuất hiện trong tiêu đề chuẩn hóa. Chuỗi không rỗng ngắn hơn ba ký tự được giữ nguyên như một gram.

Ví dụ `abcd` tạo tập `{abc, bcd}`, còn `abce` tạo tập `{abc, bce}`; hai tập có một phần tử chung trên ba phần tử hợp, nên điểm là $1/3$. Trigram giúp nhận diện các vùng ký tự giống nhau ngay cả khi từ bị viết sai hoặc thay đổi nhẹ.

### Độ dài và metadata thiếu

`title_length_ratio` đo tỷ lệ độ dài giữa hai tiêu đề:

$$
s_{\mathrm{len}}(a,b)=\frac{\min(|a|,|b|)}{\max(|a|,|b|)}.
$$

Tỷ lệ gần 1 chỉ cho thấy độ dài tương đương, không khẳng định nội dung giống nhau. Tín hiệu này hữu ích khi partial similarity cao nhưng một tiêu đề bị cắt ngắn. `title_missing` là cờ Boolean cho biết ít nhất một tiêu đề rỗng sau chuẩn hóa; các đặc trưng similarity tương ứng nhận `null` thay vì 0.

```{code-cell} python
:tags: [remove-input]
import pandas as pd
from IPython.display import display

rows = [
 ('title_similarity', 'Indel ratio', 'ab / ac', '0,5'),
 ('title_token_set_similarity', 'Token set ratio', 'red star / star red', '1'),
 ('title_partial_similarity', 'Partial ratio', 'star / red star', '1'),
 ('title_compact_similarity', 'Ratio sau bỏ khoảng trắng', 'h 0 / h0', '1'),
 ('title_exact_match', 'So sánh bằng nhau', 'Planck! / planck', 'True'),
 ('title_token_jaccard', 'Jaccard tập từ', 'red star / red sun', '1/3'),
 ('title_char_ngram_similarity', 'Jaccard trigram ký tự', 'abcd / abce', '1/3'),
 ('title_length_ratio', 'Độ dài ngắn / dài', 'ab / abcd', '0,5'),
 ('title_missing', 'Kiểm tra title thiếu', 'placeholder / title thật', 'True'),
]
display(pd.DataFrame(rows, columns=['Feature','Phép đo','Ví dụ','Kết quả kỳ vọng'])
        .style.hide(axis='index').set_properties(**{'text-align':'left'}))
```

*Bảng 4.1. Chín đặc trưng tiêu đề và ví dụ minh họa công thức, không phải số liệu thực nghiệm.*

## 4.3. Author-based Features

Các công trình có thể có tiêu đề tương tự, đặc biệt trong cùng lĩnh vực hoặc cùng nhóm nghiên cứu. Danh sách tác giả cung cấp một nguồn tín hiệu bổ sung. Tuy nhiên, tên tác giả có thể được viết đầy đủ trong Semantic Scholar nhưng viết tắt trong BibTeX, hoặc thay đổi thứ tự, cách viết họ và dấu Unicode.

Nhóm sử dụng họ của tác giả sau chuẩn hóa như mô tả ở chương 2. Với hai danh sách tác giả, hệ thống tính các đặc trưng sau:

```{code-cell} python
:tags: [remove-input]
import pandas as pd
from IPython.display import display

rows = [
 ('first_author_match', 'So họ tác giả đầu tiên', 'J. Smith / Smith, John', 'True'),
 ('last_author_match', 'So họ tác giả cuối cùng', '[Smith, Li] / [Wu, Li]', 'True'),
 ('author_overlap', 'Jaccard hai tập họ', '[Li, Wu] / [Li]', '0,5'),
 ('author_count_diff', 'Hiệu tuyệt đối số tác giả', '3 tác giả / 1 tác giả', '2'),
 ('author_missing', 'Một phía không có họ dùng được', '[] / [Li]', 'True'),
]
display(pd.DataFrame(rows, columns=['Feature','Ý nghĩa','Ví dụ','Kết quả kỳ vọng'])
        .style.hide(axis='index').set_properties(**{'text-align':'left'}))
```

*Bảng 4.2. Năm đặc trưng dựa trên tác giả.*

`author_overlap` được tính như Jaccard giữa hai tập họ đã chuẩn hóa, không phải tỷ lệ tác giả được xác minh cùng danh tính. `first_author_match` và `last_author_match` bổ sung thông tin vị trí tác giả, trong khi Jaccard chỉ quan tâm tập hợp. `author_count_diff` chỉ có giá trị khi cả hai phía có danh sách và xác định được họ của tất cả phần tử; nếu danh sách bị rút gọn bằng `et al.` hoặc thiếu tên hợp lệ thì feature này có thể là `null`.

Cách tiếp cận theo họ đơn giản và dễ tái lập, nhưng tồn tại hạn chế đối với các tên đa thành phần, đồng tác giả cùng họ và cách sắp xếp tên theo văn hóa. Do đó, nhóm không coi việc khớp họ là điều kiện đủ để kết luận match.

## 4.4. Year-based và Identifier-based Features

### Năm xuất bản

`year_diff` là hiệu tuyệt đối giữa năm của entry và năm trích từ `ref_submission_date` của reference:

$$
d_{\mathrm{year}}=|y_e-y_r|.
$$

Điểm 0 biểu thị cùng năm; điểm lớn hơn biểu thị chênh lệch thời gian. Ví dụ, entry năm 2024 và reference năm 2023 cho `year_diff = 1`. Nếu một phía thiếu năm hợp lệ, giá trị nhận `null` và `year_missing = True`.

Một công trình có thể xuất hiện trên arXiv trước khi được xuất bản chính thức, nên năm trong BibTeX và năm từ Semantic Scholar có thể khác nhau. Mô hình học cách sử dụng chênh lệch năm cùng các feature khác thay vì áp đặt điều kiện hai năm phải bằng nhau.

### Định danh arXiv

Gọi $I_e$ là tập ID của tài liệu được trích dẫn trích xuất từ các trường metadata của entry. `arxiv_id_match` kiểm tra liệu ID của reference có thuộc tập này hay không:

$$
s_{\mathrm{id}}(e,r)=\begin{cases}
1 & I_e\ne\varnothing,\ r\in I_e,\\
0 & I_e\ne\varnothing,\ r\notin I_e,\\
\text{null} & I_e=\varnothing.
\end{cases}
$$

Ở đây $r$ biểu thị ID của ứng viên. Đây là bằng chứng trực tiếp khi metadata cung cấp định danh rõ ràng. Ví dụ, entry có URL arXiv chứa ID `1706.03762`, thì ứng viên cùng ID nhận `True`, các ứng viên ID khác nhận `False`. Nếu không tìm được định danh hợp lệ, tất cả ứng viên của entry có giá trị `null` ở feature này.

ID được cung cấp trong chính metadata BibTeX nên đây là feature đầu vào hợp lệ của thí nghiệm chính, không phải ground truth được đưa trực tiếp vào model. Tuy nhiên, nhãn auto cũng có thể được tạo dựa trên tín hiệu ID; vì thế kết quả trên nhãn auto không phải phép xác minh độc lập hoàn toàn. Nhóm tách riêng các cột dùng cho luật gán nhãn khỏi các cột model và xem xét thêm thí nghiệm che ID ở mục 4.7.

## 4.5. Relative Features: khai thác ngữ cảnh tập ứng viên

Điểm tương đồng tuyệt đối không phải lúc nào cũng thể hiện mức độ chắc chắn của một ứng viên. Chẳng hạn, ứng viên có `title_similarity = 0,85` có thể nổi bật nếu mọi ứng viên khác đều dưới 0,4, nhưng ít thuyết phục nếu ứng viên tiếp theo có điểm 0,84.

Nhóm bổ sung năm đặc trưng tương đối, tính riêng cho mỗi entry trên tập ứng viên của cùng publication. Gọi $s_j$ là `title_similarity` của ứng viên $j$, $S$ là tập điểm hợp lệ (tính cả các lần xuất hiện của điểm trùng nhau), và $s_{(1)},s_{(2)}$ là hai điểm cao nhất theo thứ tự giảm dần.

### Rank và khoảng cách đến ứng viên tốt nhất

`title_similarity_rank` sử dụng competition ranking: thứ hạng bằng 1 cộng số ứng viên có điểm lớn hơn, nên các điểm bằng nhau có cùng hạng.

$$
\mathrm{rank}_j=1+\sum_{k\in S}\mathbf{1}[s_k>s_j].
$$

`title_similarity_gap_best` đo mức chênh giữa điểm cao nhất và điểm hiện tại:

$$
g_j=\max(S)-s_j.
$$

Cùng ý tưởng đó, `title_compact_gap_best` tính khoảng cách dựa trên `title_compact_similarity`, nhằm giữ tín hiệu khi tiêu đề có lỗi khoảng trắng.

### Margin của ứng viên đứng đầu

`title_similarity_margin` chỉ gán độ chênh giữa hai điểm cao nhất cho ứng viên đứng đầu; các ứng viên còn lại nhận 0:

$$
m_j=\begin{cases}
s_{(1)}-s_{(2)} & s_j=s_{(1)},\\
0 & s_j<s_{(1)}.
\end{cases}
$$

Khi hai ứng viên cùng đứng đầu, margin bằng 0. Nếu không có ít nhất hai điểm hợp lệ, margin nhận `null`. Đặc trưng này bổ sung thông tin về sự nổi bật của ứng viên đứng đầu mà gap tới điểm tốt nhất không thể hiện được.

### Chuẩn hóa tương đối bằng z-score

`title_similarity_z` đo mức độ một ứng viên lệch khỏi trung bình của toàn bộ điểm hợp lệ trong truy vấn:

$$
\mu=\frac{1}{|S|}\sum_{s\in S}s,\qquad
\sigma=\sqrt{\frac{1}{|S|}\sum_{s\in S}(s-\mu)^2},\qquad
z_j=\frac{s_j-\mu}{\sigma}.
$$

Đây là độ lệch chuẩn tổng thể của tập ứng viên, không phải thống kê chuẩn hóa toàn corpus. Khi chỉ có một điểm hợp lệ hoặc mọi điểm bằng nhau, $\sigma=0$ và z-score được lưu là `null`.

```{code-cell} python
:tags: [remove-input]
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

# Ví dụ tổng hợp, không phải dữ liệu của publication thật.
scores = np.array([0.85, 0.55, 0.55, 0.15])
compact = np.array([0.90, 0.60, 0.75, 0.20])
rank = [1 + int((scores > s).sum()) for s in scores]
margin = np.where(scores == scores.max(), scores.max()-np.sort(scores)[-2], 0)
frame = pd.DataFrame({'Ứng viên':['r1','r2','r3','r4'], 'Similarity':scores,
                      'Rank':rank, 'Gap best':scores.max()-scores, 'Margin':margin,
                      'Z-score':(scores-scores.mean())/scores.std(),
                      'Compact gap':compact.max()-compact})
display(frame.style.hide(axis='index').format(precision=3))
fig, ax = plt.subplots(figsize=(6.7, 3.2))
bars = ax.bar(frame['Ứng viên'], scores)
ax.bar_label(bars, fmt='%.2f', padding=3)
ax.set(ylim=(0,1.05), ylabel='Title similarity', title='So sánh ứng viên trong một entry minh họa')
ax.spines[['top','right']].set_visible(False)
fig.tight_layout()
plt.show()
plt.close(fig)
```

*Bảng và hình 4.3. Minh họa rank, gap, margin và z-score từ bốn điểm giả lập. Hai ứng viên r2 và r3 có cùng hạng 2.*

### Kích thước tập ứng viên

`candidate_count` là số reference ứng viên sau khử trùng ID của publication. Feature này không thay đổi giữa các ứng viên của cùng entry, nên không tự tạo ra sự phân biệt nội bộ bằng điểm trực tiếp; với model phi tuyến, nó có thể tương tác với các feature khác và giúp model điều chỉnh theo kích thước tập xếp hạng. Giá trị này không phải số lượng BibTeX entry hay số reference toàn bộ trên Semantic Scholar.

## 4.6. Giá trị thiếu và ranh giới giữa đặc trưng model và luật gán nhãn

### Không đồng nhất thiếu dữ liệu với không khớp

Trong dữ liệu khoa học thực tế, một entry có thể thiếu tiêu đề, tác giả, năm hoặc ID. Một điểm similarity bằng 0 mang ý nghĩa rằng hai giá trị quan sát được không khớp; `null` mang ý nghĩa rằng không đủ thông tin để tính toán. Nhóm giữ sự phân biệt này trong schema Parquet, không tự động thay mọi `null` bằng 0 ở bước tạo feature.

Các cờ `title_missing`, `author_missing` và `year_missing` giúp model nhận biết nhóm tín hiệu đang bị thiếu. Tuy nhiên, `author_missing = False` chỉ có nghĩa hai phía đều có ít nhất một họ dùng được; vẫn có khả năng `first_author_match`, `last_author_match` hoặc `author_count_diff` là `null` nếu thông tin cụ thể bị thiếu. Tương tự, feature tương đối có thể thiếu dù tiêu đề hiện diện nếu không có đối thủ hoặc độ phân tán không xác định được.

### Tách tín hiệu dành cho automatic labelling

Bảng `pairs.parquet` chứa ba cột khóa, 23 cột thuộc `FEATURE_NAMES` và các cột chẩn đoán có tiền tố `auto_`. Những cột chẩn đoán phục vụ luật gán nhãn, chẳng hạn:

- `auto_id_match`, `auto_id_conflict`, `auto_multiple_ids`: tín hiệu ID trích từ entry chưa che.
- `auto_title_exact_match`, `auto_author_signal`, `auto_author_pair_count`, `auto_first_author_compatible`: tín hiệu metadata phục vụ kiểm tra luật.
- `auto_id_metadata_conflict`, `auto_id_full_author_conflict`: phát hiện mâu thuẫn metadata dù ID có vẻ khớp.
- `auto_year_diff`, `auto_ref_year_from_id`, `auto_entry_year_missing`: kiểm tra năm dùng trong luật.

Trong luật gán nhãn tự động, năm từ arXiv ID chỉ được dùng dự phòng khi ngày reference thiếu hoặc không đọc được. Ngày hợp lệ từ Semantic Scholar được giữ nguyên, kể cả khi khác năm arXiv. Quy tắc dự phòng này chỉ áp dụng cho luật gán nhãn, không thay đổi định nghĩa `year_diff` của model.

Ranker loại toàn bộ cột tiền tố `auto_`, vì chúng có thể chứa tín hiệu trực tiếp mà luật sử dụng để tạo nhãn, kể cả ID trước khi che. Việc tách cột này giúp tránh đưa chẩn đoán riêng của luật vào feature model, nhưng không loại bỏ hoàn toàn thiên lệch do nhãn auto được tạo từ các tín hiệu metadata tương tự. Chi tiết luật và cách tạo ground truth được trình bày tại [chương 3](#m3-03-labelling).

Mã nguồn: [features.py](https://github.com/qaztyhn/intro2DS/blob/main/m3/src/features.py), [model.py](https://github.com/qaztyhn/intro2DS/blob/main/m3/src/model.py), [FEATURES.md](https://github.com/qaztyhn/intro2DS/blob/main/m3/docs/FEATURES.md).

## 4.7. Thí nghiệm che tín hiệu ID và phân nhóm ablation

Vì `arxiv_id_match` có thể cung cấp bằng chứng rất mạnh, kết quả tốt trên dữ liệu có nhiều ID chưa chắc phản ánh khả năng đối sánh khi entry thiếu định danh. Nhóm triển khai thí nghiệm phụ ID masking để khảo sát độ phụ thuộc vào tín hiệu này.

`MaskConfig` lựa chọn entry cần che bằng SHA-256 của bộ `(arxiv_id, citation_key, seed)`. Nhóm dùng seed mặc định 2026 và có thể chuẩn bị các mức tỷ lệ 0, 0,25, 0,5 và 1. Do cùng entry sử dụng cùng giá trị băm ở mọi mức, tập được che ở mức thấp nằm trong tập được che ở mức cao. Đây là tỷ lệ lựa chọn theo hash, không bảo đảm số entry thực tế chính xác bằng tỷ lệ nhân kích thước tập.

Với các entry được chọn, `arxiv_id_match` chuyển thành `null` cho toàn bộ ứng viên của entry. Dữ liệu nguồn, ground truth, split và tập khóa cặp không thay đổi; các feature khác, bao gồm các cột `auto_*` chẩn đoán, phải giữ nguyên. Cơ chế kiểm tra masking xác minh điều này theo khóa cặp thay vì thứ tự dòng. Model không được dùng các cột `auto_*` nên không thể lấy lại trực tiếp tín hiệu ID chưa che từ chúng.

Thí nghiệm mask được áp dụng nhất quán trên các partition sử dụng cùng bộ khóa. Thí nghiệm chính vẫn dùng cặp không mask theo Q&A M3 được nhóm đối chiếu. Ablation bỏ từng nhóm feature, trong đó năm đặc trưng tương đối về tiêu đề thuộc nhóm `title_relative`. Phép đo này đánh giá đóng góp của một nhóm trong bối cảnh mô hình, khác với phân tích AUC riêng lẻ ở mục sau. Kết quả MRR của ablation và masking được đọc từ report model tại [chương 6](#m3-06-evaluation).

Mã nguồn: [masking.py](https://github.com/qaztyhn/intro2DS/blob/main/m3/src/masking.py), [EXPERIMENTS.md](https://github.com/qaztyhn/intro2DS/blob/main/m3/docs/EXPERIMENTS.md).

## 4.8. Phân tích đặc trưng trên dữ liệu có nhãn

### Phương pháp phân tích

Để kiểm tra các giả thuyết thiết kế, nhóm triển khai `m3.src.tools.feature_analysis`. Công cụ chỉ sử dụng các publication thuộc **train** và chỉ xét những entry có ground truth. Với mỗi entry đã gán nhãn, cặp có `ref_arxiv_id` bằng `groundtruth_arxiv_id` là cặp dương; mọi ứng viên khác của chính entry đó là cặp âm. Các entry chưa có nhãn không được coi là tập cặp âm.

Việc tính thống kê trên train tránh sử dụng test để lựa chọn feature. Công cụ kiểm tra schema, khóa nhãn và sự tồn tại của ground truth trong tập ứng viên trước khi thực hiện phân tích. Kết quả cho mỗi feature gồm:

- `null_rate`: tỷ lệ cặp thiếu giá trị trên toàn bộ cặp thuộc entry train đã gán nhãn.
- Mean và median: tính riêng cho cặp dương và cặp âm, bỏ qua giá trị thiếu.
- ROC-AUC: khả năng phân biệt cặp dương và âm bằng giá trị feature gốc, chỉ xét giá trị hữu hạn; nếu không có đủ hai lớp thì AUC nhận `null`.

ROC-AUC có thể được hiểu là xác suất điểm của một cặp dương cao hơn điểm của một cặp âm, cộng một nửa xác suất hòa điểm. Công cụ luôn xem giá trị feature lớn hơn là tín hiệu dương; vì thế những feature như `year_diff`, `title_similarity_rank` hoặc gap có thể cho AUC dưới 0,5 dù hữu ích (giá trị nhỏ hơn mới thuận lợi). Không thể kết luận feature vô ích chỉ vì AUC nhỏ hơn 0,5. AUC cũng không tương đương MRR@5: AUC so sánh cặp trên toàn bộ tập phân tích, còn MRR đánh giá thứ hạng ứng viên theo từng truy vấn.

Lệnh tạo báo cáo từ đúng snapshot model input đã xác minh:

```bash
python -m m3.src.tools.feature_analysis \
  --pairs /data/model-input/pairs.parquet \
  --labels /data/model-input/labels.parquet \
  --splits /data/model-input/splits.parquet \
  > feature_analysis.json
```

Công cụ không tự xác minh toàn bộ chuỗi manifest, vì vậy cần dùng ba bảng của cùng lượt chuẩn bị model input đã được kiểm tra và lưu commit, run ID, checksum kèm kết quả. File JSON là dữ liệu tóm tắt có thể đưa vào repo sách; không cần công bố corpus hoặc bảng pairs dung lượng lớn.

### Kết quả thống kê và phân bố giá trị thiếu

Phân tích chẩn đoán dùng pairs của input local `24120046`; chỉ lấy các
publication thuộc train theo predictions của gói model. Ground truth là
trường GT có sẵn trong output, không lấy candidate model dự đoán làm nhãn.
Khóa query được đối chiếu khớp và GT đều thuộc candidate pool của pairs.
Chưa có byte pairs gốc của lần train toàn nhóm để xác minh hai input giống
nhau, nên các số dưới không được coi là thống kê feature của toàn nhóm.

```{code-cell} python
:tags: [remove-input]
import hashlib
import json
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from IPython.display import display
pio.renderers.default="plotly_mimetype"
root=next(base/"data/m3" for base in [Path.cwd(),*Path.cwd().parents]
          if (base/"data/m3/feature_analysis.json").is_file())
scope=json.loads((root/"feature_analysis.provenance.json").read_text(encoding="utf-8"))
for name,key in [("feature_analysis.json","feature_analysis_sha256"),("feature_analysis_manual.json","manual_analysis_sha256")]:
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==scope[key]
reports={"Train có GT (manual + auto)":json.loads((root/"feature_analysis.json").read_text(encoding="utf-8")),
         "Chỉ manual train":json.loads((root/"feature_analysis_manual.json").read_text(encoding="utf-8"))}
overview={"Range":scope["member"],"Paper train":scope["train_publications"],
    "Paper train có GT":scope["train_publications_with_gt"],"Entry có GT":scope["train_labeled_entries"],
    "Entry manual":scope["train_manual_entries"],"Entry auto":scope["train_auto_entries"],
    "Cặp dương":scope["positive_pairs"],"Cặp âm":scope["negative_pairs"]}
display(pd.DataFrame([overview]).style.hide(axis="index").format({k:"{:,.0f}" for k in overview if k!="Range"},escape="html"))
for label,report in reports.items():
    rows=[{"Pool":label,"Feature":name,"Mean (+)":v["positive"]["mean"],"Mean (-)":v["negative"]["mean"],
        "Median (+)":v["positive"]["median"],"Median (-)":v["negative"]["median"],
        "Null rate":v["null_rate"],"ROC-AUC":v["auc"]} for name,v in report.items()]
    display(pd.DataFrame(rows).style.hide(axis="index").format({k:"{:.4f}" for k in rows[0] if k not in ["Pool","Feature"]},na_rep="Không tính được",escape="html"))
```

```{code-cell} python
:tags: [remove-input]
for metric,title,axis in [("auc","ROC-AUC theo giá trị feature gốc","ROC-AUC"),
                          ("null_rate","Tỷ lệ cặp thiếu feature","Tỷ lệ thiếu")]:
    fig=go.Figure()
    for position,(label,report) in enumerate(reports.items()):
        values=sorted([(key,value[metric]) for key,value in report.items() if value[metric] is not None],key=lambda x:x[1])
        fig.add_bar(x=[v for _,v in values],y=[k for k,_ in values],orientation="h",name=label,
            visible=position==1,hovertemplate="%{y}<br>%{x:.4f}<extra>%{fullData.name}</extra>")
    if metric=="auc":fig.add_vline(x=.5,line_dash="dash",line_color="gray")
    buttons=[dict(label=label,method="update",args=[{"visible":[i==j for i in range(len(reports))]},
             {"title":title+" — "+label}]) for j,label in enumerate(reports)]
    fig.update_layout(template="plotly_white",height=780,title=title+" — Chỉ manual train",
        xaxis=dict(title=axis,range=[0,1],tickformat=".0%" if metric=="null_rate" else ".2f"),
        showlegend=False,yaxis=dict(automargin=True),updatemenus=[dict(buttons=buttons,x=1,xanchor="right",y=1.12)])
    fig.show()
```

Hai pool dùng cùng train split và feature input. Phần auto chiếm đa số nhãn
và được tạo từ các tín hiệu metadata tương tự feature, nên AUC trên pool gộp
có thể phản ánh độ khớp với pseudo-label. Pool manual nhỏ giúp đối chiếu riêng,
chưa đại diện cho toàn bộ manual của nhóm. AUC được tính trên cặp có giá trị
hữu hạn; null rate dùng mọi cặp có nhãn trong phạm vi tương ứng.

Các giả thuyết thiết kế được đối chiếu bằng các nhóm số đo sau:

- Với nhóm similarity, kỳ vọng các cặp dương có điểm cao hơn các cặp âm; so sánh cả mean, median và AUC để xem phép đo nào phân biệt tốt hơn.
- Với `year_diff`, rank và gap, kỳ vọng cặp dương có giá trị thấp hơn; cần đọc AUC theo chiều của feature thay vì tự động loại các feature có AUC dưới 0,5.
- Với `arxiv_id_match`, cần đọc AUC cùng tỷ lệ thiếu; AUC cao trên các cặp có ID chưa chứng minh feature hoạt động tốt trên entry không có ID.
- Với nhóm tác giả, so sánh lợi ích của thông tin vị trí (first/last author) và độ phủ tập họ; một tín hiệu có thể hữu ích khi kết hợp với tiêu đề dù AUC riêng lẻ không cao.
- Với `candidate_count`, thống kê theo cặp có thể phản ánh kích thước và thành phần các truy vấn chứ không trực tiếp chứng minh khả năng phân biệt ứng viên trong một truy vấn.

Các phân tích trên là giả thuyết thiết kế, không phải kết luận thực nghiệm đã được xác nhận. Thống kê từng cặp cũng có thể chịu ảnh hưởng của các publication có nhiều ứng viên, và nhãn auto không độc lập với luật dựa trên metadata. Vì vậy cần kết hợp kết quả ablation, masking và MRR trên tập manual để đánh giá đóng góp của các feature một cách thận trọng.

:::{note}
Phân tích mean/median, ROC-AUC và tỷ lệ thiếu dùng artifact train local
`24120046` tại `book/data/m3/feature_analysis*.json`, kèm checksum và phạm vi.
Đây là phân tích chẩn đoán trên input có sẵn. Gói report model được
đối chiếu trong Book cung cấp ablation theo nhóm và masking tại
[chương 6](06_evaluation.md); các phép đo đó không thay thế ROC-AUC từng
feature. Các ví dụ công thức ở trên là minh họa hành vi, không phải thống kê
corpus khi không có artifact phân tích tương ứng.
:::

Mã nguồn phân tích: [feature_analysis.py](https://github.com/qaztyhn/intro2DS/blob/main/m3/src/tools/feature_analysis.py).

## 4.9. Tổng kết

Bộ đặc trưng kết hợp tín hiệu tiêu đề, tác giả, năm, định danh và ngữ cảnh tập ứng viên, đồng thời phân biệt dữ liệu thiếu với dữ liệu không khớp. Các cột chẩn đoán luật được tách khỏi feature model. Đối chứng ablation và masking ở chương 6 giới hạn nhận định về từng nhóm theo split đã đo; việc có một feature chưa chứng minh nó làm tăng MRR. Vector đặc trưng theo từng cặp là đầu vào cho quá trình huấn luyện và xếp hạng ở [chương 5](#m3-05-modeling).

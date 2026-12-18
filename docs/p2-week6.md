# P2 tuần 6 — Phát hiện template mới và bùng phát template hiếm

## Detector và hợp đồng đầu vào

Hai rule tầng 1 phát hiện bất thường trong cửa sổ 5 phút từ Feature Set B.

- `RuleNewTemplateDetector` đọc `f_n_new_tpl_lines` và phát `NEW_TEMPLATE` khi count `>= 1`. Mỗi dòng có `template_id == -1` là một dòng template mới.
- `RuleRareTemplateDetector` đọc `f_n_rare_tpl_lines` và phát `RARE_TEMPLATE_BURST` khi count `>= 10`. Theo quy ước Drain3, template hiếm là cụm đã học (`template_id >= 1`) có số dòng trên Train `< 10`. H5 tổng hợp số dòng thuộc các cụm đó trong mỗi cửa sổ.
- Hai rule có thể cùng phát cảnh báo. Score của mỗi rule bằng count đầu vào, kể cả dưới ngưỡng.

Cả hai kế thừa `BaseDetector` qua `TemplateCountRuleDetector` trong [runner.py](../src/evaluation/runner.py). `fit(train_df)` trả về `self` vì luật có ngưỡng cố định. `predict(test_df)` trả về hai mảng 1 chiều theo thứ tự hàng. `y_pred` chứa số nguyên 0 hoặc 1, `scores` có dtype `float64`. Các rule chỉ đọc cột count tương ứng. `y`, `gt_alert_lines` và `gt_alert_types` chỉ phục vụ đánh giá ở cấp cửa sổ.

P2 dùng chung validation count với P1. Cột thiếu gây `KeyError`. Cột trùng tên và count âm, thiếu, vô hạn, lẻ, boolean, số phức, chuỗi hoặc số nguyên bị làm tròn khi đổi sang `float64` gây `ValueError`. DataFrame 0 hàng có cột đúng trả hai mảng rỗng theo hợp đồng P1.

`RuleNewTemplateDetector.from_yaml()` và `RuleRareTemplateDetector.from_yaml()` đọc lần lượt `rule.new_template_min_lines` và `rule.rare_template_burst_min` từ [detection.yaml](../config/detection.yaml). Loader báo rõ khi thiếu mục `rule` hoặc khóa ngưỡng và từ chối khóa YAML trùng tên. Constructor nhận ngưỡng tùy chỉnh là số nguyên dương biểu diễn chính xác được bằng `float64`. `rule.rare_template_train_max` đặt ở bước H5 (`rare_max`), khi đã có số lần xuất hiện trên Train.

[Alert Factory](../src/alert/alert_factory.py) nhận `y_pred`, `scores`, `alert_type` và `threshold` để tạo cảnh báo chuẩn K3 và gắn [PB-003](playbooks/PB-003_new_rare_template.md). [Severity config](../config/severity_rules.yaml) xếp NEW dưới 5 dòng là LOW, từ 5 đến 50 là MEDIUM và từ 51 là HIGH. RARE bắt đầu ở MEDIUM, lên HIGH tại 50 và CRITICAL tại 500. Đây là mức cơ sở trước khi áp dụng quy tắc leo thang.

## Feature Set B theo fold

1. Tạo cửa sổ Feature Set A và chia theo [experiment.yaml](../config/experiment.yaml). Lấy dòng log theo khóa đầu cửa sổ thuộc chính xác Train và Test mà splitter trả về. Loại toàn bộ dòng thuộc cửa sổ Train có `y = 1` và bỏ các cửa sổ trong buffer gap 60 phút.
2. Gọi [`build_fold_features()`](../src/features/window_features.py) với dòng log của từng fold và `rare_max` từ YAML. [`LogTemplateExtractor.fit_transform()`](../src/templates/log_template_extractor.py) reset từ điển và cache, học từ Train rồi bật `inference_only=True`. `transform()` chỉ so khớp Test. Template ID và tần suất chỉ có nghĩa trong fold đó.
3. Chạy hai rule trên cửa sổ Test rồi đối chiếu dự đoán với `y`. Nếu giữ cửa sổ trống để chấm điểm, chỉ đặt count bằng 0 cho cửa sổ đã xác minh có `f_n_logs == 0`.

Runner mặc định đăng ký `Rule_FATAL`, `Baseline_ZScore` và `Isolation_Forest` trên `data/features/bgl_windows_A.parquet`. P2 có API opt-in và kiểm thử tích hợp H5, Drain3, Alert Factory. Đường chạy đánh giá mặc định chưa gọi P2. Tái sử dụng Feature Set B tính trước trên toàn dataset sẽ làm lệch tập template và tần suất của từng fold.

### Phát hiện H5 khi ID không đại diện cho cụm đã học

`template_id = 0` đánh dấu message rỗng. Trong `template_features()`, biểu thức `(~is_new) & (n_train < rare_max)` vẫn tính dòng này vào `f_n_rare_tpl_lines` nếu Train có dưới 10 message rỗng hoặc chưa gặp ID 0. Kiểm tra giả lập riêng tái hiện một cửa sổ Test có 9 dòng thuộc template hiếm và 1 message rỗng. H5 trả count 10 và P2 phát `RARE_TEMPLATE_BURST`, trong khi count của template đã học là 9.

ID dương vắng mặt trong `train_counts` cũng bị tính là hiếm do `map(...).fillna(0)`. Thử với 9 dòng thuộc ID 1 đã học và 1 dòng thuộc ID 2 vắng mặt trên Train cho cùng count 10. Trường hợp này có thể xảy ra khi truyền ID và bảng tần suất từ các fold khác nhau vào `template_features()`. Fold BGL đã kiểm tra có 0 message rỗng và mọi ID Test dương đều có trong từ điển Train.

Đề xuất Huy dùng mask `tid.ge(1) & n_train.gt(0) & n_train.lt(rare_max)`. Test hồi quy nên xác nhận count vẫn là 9 khi dòng thứ 10 có ID 0 vắng mặt hoặc xuất hiện dưới ngưỡng trên Train, ID dương vắng mặt, hoặc ID `-1`. Thêm ca dương với template đã học có count Train 9 và ca biên với count Train 10. `window_features.py` thuộc phạm vi H5.

## Kết quả kiểm thử

- Kiểm thử cuối trong `.venv` Python 3.12.0 với dependency từ `requirements-api.txt`: `python -m pip check` đạt. `python -m pytest -q -rs` đạt **344 passed, 0 failed, 0 skipped** (33,60 giây).
- Chạy riêng năm module API từng bị skip đạt **53 passed** (3,00 giây). Cả hai lượt chạy ghi nhận một cảnh báo deprecation của Starlette về việc dùng `httpx` với `TestClient` (FastAPI 0.166.0, Starlette 1.10.0, httpx 0.29.0). Chạy lại base `1e3ce77` trong cùng `.venv` đạt **232 passed** và ghi nhận cùng cảnh báo.

- Vòng review: `python -m pytest tests/test_rule_template.py -v` — 112 passed (7,00 giây).
- Vòng review: `python -m pytest -q -rs` — 291 passed, 5 skipped (23,15 giây). Năm module API dừng ở `pytest.importorskip("fastapi")` vì môi trường thiếu FastAPI. Dependency được khai báo trong [requirements-api.txt](../requirements-api.txt).
- Vòng triển khai đạt 49 passed ở bộ regression P1/P3/P4 và 276 passed, 5 skipped ở suite chung. Suite trên commit `1e3ce77` trong cùng môi trường cho 179 passed, 5 skipped. Vòng review thêm 15 ca pass về YAML và so sánh số nguyên lớn. Pytest cache được tắt khi chạy do quyền ghi của worktree.

Fixture P2 là dữ liệu giả lập. Các ca kiểm tra biên NEW tại 0/1/2 và RARE tại 0/9/10/11/50/500, hai rule cùng kích hoạt và cả hai cùng im lặng, dtype/shape, ngưỡng tùy chỉnh và YAML, toàn bộ validation count, không sửa DataFrame, độc lập nhãn và kết quả lặp lại. Test tích hợp kiểm tra Drain3 khóa từ điển, từ điển reset giữa hai fold và mốc 9/10 dòng trên Train. Một test riêng xác nhận Alert Factory gắn PB-003 và các mức LOW, MEDIUM, HIGH, CRITICAL tương ứng.

## Bài chạy BGL cục bộ

Nguồn là 100.000 dòng đầu (`line_no` 0–99.999) của `data/processed/bgl_first20.csv` trong worktree demo cục bộ. Khoảng log từ 2005-06-03 22:42:50 đến 2005-06-05 16:38:26 UTC. Mẫu có 2.609 dòng mang nhãn alert và 504 cửa sổ 5 phút, trong đó 112 cửa sổ có log. Giới hạn 100.000 dòng có thể cắt một phần cửa sổ cuối.

Đã chạy `holdout_80_20`, fold 0, với mốc cắt Train 2005-06-05 08:12 UTC và bắt đầu Test từ 09:12 UTC. Train sạch gồm 395 cửa sổ và 15.458 dòng sau khi bỏ 8 cửa sổ bất thường chứa 14.337 dòng. Gap gồm 12 cửa sổ và 4.275 dòng. Test gồm 89 cửa sổ và 65.930 dòng, với 33 cửa sổ có log, 12 cửa sổ `y = 1` và 313 dòng mang nhãn alert. Drain3 học 15 cụm từ Train.

- **NEW_TEMPLATE** — TP 12, FP 1, FN 0, TN 76. Precision 0,9231, Recall 1,0000, F1 0,9600, Accuracy 0,9888, MCC 0,9545.
- **RARE_TEMPLATE_BURST** — TP 0, FP 0, FN 12, TN 77. Precision 0,0000, Recall 0,0000, F1 0,0000, Accuracy 0,8652, MCC 0,0000. Rule không phát cảnh báo trong fold này.

Nhãn `y` đo mọi cửa sổ có BGL alert, nên các chỉ số đo mức khớp với nhãn BGL tổng quát. Test có 56 cửa sổ không có log và tất cả đều góp vào TN. Kết quả giới hạn ở một holdout trên mẫu cục bộ. Tệp CSV đầy đủ có sẵn cục bộ (~673 MB). Đánh giá toàn bộ tập và các kịch bản còn lại chưa chạy vì nằm ngoài phạm vi bài chạy giới hạn tài nguyên.

### Kiểm tra độc lập và phân tích count

Tập cửa sổ Train, Gap và Test đôi một rời nhau theo `ts_epoch`. Dòng log đôi một rời nhau theo `line_no`. Train có 0 dòng alert. Khi instrument `fit_transform()` và `transform()`, đầu vào học khớp đúng các message Train, đầu vào so khớp khớp đúng Test và fingerprint từ điển giữ nguyên sau Test. Khoảng cách giữa dòng Train cuối và dòng Test đầu là 12.045 giây. Tính độc lập confusion matrix và metrics từ nhãn nhị phân cho kết quả khớp với Runner.

- `f_n_new_tpl_lines` trên 89 cửa sổ Test: 76 cửa sổ có count 0. Các count 5, 29, 35, 38, 45, 69, 128, 185, 216, 266 và 2.045 xuất hiện một lần mỗi giá trị. Count 342 xuất hiện hai lần. Tổng cộng có 3.745 dòng template mới.
- `f_n_rare_tpl_lines`: 88 cửa sổ có count 0 và một cửa sổ có count 1. Train học 5 cụm hiếm trên tổng số 15 cụm, với tần suất Train lần lượt 3, 2, 1, 1, 1. Count Test lớn nhất là 1, cũng là cửa sổ duy nhất trong dải 1–9. Cả 12 cửa sổ dương tính có rare count 0. Ngưỡng 10 giữ theo cấu hình.

Khi chỉ chấm 33 cửa sổ Test có log (12 dương và 21 âm):

- **NEW_TEMPLATE** — TP 12, FP 1, FN 0, TN 20. Precision 0,9231, Recall 1,0000, F1 0,9600, Accuracy 0,9697, MCC 0,9376.
- **RARE_TEMPLATE_BURST** — TP 0, FP 0, FN 12, TN 21. Precision 0,0000, Recall 0,0000, F1 0,0000, Accuracy 0,6364, MCC 0,0000.

### Tái lập bài chạy

Chạy đoạn Python sau từ thư mục gốc dự án và gán `csv_path` trỏ tới bản BGL đã parse có các cột nhãn. Bài chạy dùng Python 3.12.0, Drain3 0.9.11, pandas 3.1.1, NumPy 2.5.5 và scikit-learn 1.9.1.

```python
import pandas as pd
import yaml

from src.evaluation.runner import EvaluationRunner, RuleNewTemplateDetector, RuleRareTemplateDetector
from src.features.window_features import add_window_column, build_fold_features, build_set_a
from src.templates.log_template_extractor import LogTemplateExtractor

csv_path = r"C:\detect-anomaly-network-log-demo\data\processed\bgl_first20.csv"
lines = pd.read_csv(csv_path, nrows=100_000, keep_default_na=False)
assert lines["source"].eq("bgl").all() and lines["line_no"].tolist() == list(range(100_000))
lines = add_window_column(lines.sort_values(["ts_epoch", "line_no"]))
windows = build_set_a(lines, components=[])
runner = EvaluationRunner()
scenario = "holdout_80_20"
fold, = runner.splitter.split_by_scenario(windows, scenario, runner.cfg["scenarios"][scenario])
assert fold.clean_train_applied and fold.buffer_gap_seconds == 3600
assert fold.test_start_ts - fold.train_end_ts == 3600
assert fold.train_df["y"].eq(0).all()

groups = (fold.train_df, fold.gap_df, fold.test_df)
train_keys, gap_keys, test_keys = (set(group["ts_epoch"]) for group in groups)
assert not (train_keys & gap_keys or train_keys & test_keys or gap_keys & test_keys)
train = lines.loc[lines["win"].isin(train_keys)]
test = lines.loc[lines["win"].isin(test_keys)]
assert len(train) == fold.train_df["f_n_logs"].sum() and train["gt_is_alert"].eq(0).all()
assert len(test) == fold.test_df["f_n_logs"].sum()
with open("config/detection.yaml", encoding="utf-8") as config_file:
    rare_max = yaml.safe_load(config_file)["rule"]["rare_template_train_max"]
train_b, test_b = build_fold_features(
    train, test, LogTemplateExtractor(), rare_max=rare_max, fill_empty=False
)

test_fold = fold.test_df.set_index("ts_epoch")
test_b = test_b.set_index("ts_epoch")
observed = test_fold["f_n_logs"].gt(0)
assert set(test_fold.index[observed]) == set(test_b.index)
pd.testing.assert_series_equal(test_b["f_n_logs"], test_fold.loc[test_b.index, "f_n_logs"])
pd.testing.assert_series_equal(test_b["y"], test_fold.loc[test_b.index, "y"])
for rule_class in (RuleNewTemplateDetector, RuleRareTemplateDetector):
    rule = rule_class.from_yaml().fit(train_b)
    test_fold[rule.feature_col] = test_b[rule.feature_col].reindex(test_fold.index, fill_value=0)
    predictions, _ = rule.predict(test_fold)
    y_true = test_fold["y"].to_numpy()
    present = observed.to_numpy()
    print(rule.alert_type, "all", runner._calc_metrics(y_true, predictions))
    print(rule.alert_type, "nonempty", runner._calc_metrics(y_true[present], predictions[present]))
```

## Tích hợp tiếp theo

- Thống nhất với Huy việc xử lý ID 0 và ID dương vắng mặt trong `train_counts`, kèm test hồi quy H5.
- Thống nhất với Kiệt điểm vào opt-in chính thức cho BGL có dòng log đã parse. Với mỗi scenario/fold, lấy membership từ splitter, dựng Feature Set B trên các dòng đúng fold, giữ nguyên tập cửa sổ Test để chấm điểm rồi gửi dự đoán dương tính sang Alert Factory.
- Chạy đủ các kịch bản với BGL đầy đủ khi có ngân sách tài nguyên cho các lần fit Drain3. Ghi riêng phạm vi log, cửa sổ và số fold thực chạy trong báo cáo.

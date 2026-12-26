# T7 - Báo cáo đánh giá độc lập trên tập Test BGL

## 1. Thông tin chung

| Hạng mục | Nội dung |
|---|---|
| Đề tài | N3.10 - Phát hiện bất thường trong log và dữ liệu vận hành mạng |
| Đơn vị | UTH - VNPT NET |
| Công việc | T7 / Issue #55 |
| Người thực hiện | Lý Duy Khang |
| Vai trò | Independent Tester |
| Ngày thực hiện | 26/12/2026 |
| Freeze tag | `bgl-freeze-v1.0` |
| Freeze commit | `ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6` |
| Branch | `feat/t7-bgl-frozen-evaluation` |
| Trạng thái | TECHNICAL PASS - Chờ reviewer nghiệm thu |

## 2. Mục tiêu và phạm vi

Đánh giá độc lập toàn bộ BGL bằng Evaluation Framework chính thức với Rule_FATAL,
Baseline_ZScore và Isolation_Forest.

Không sử dụng hướng MVP tại PR #127. Không sửa detector, threshold hoặc cấu hình
đã đóng băng. Không sử dụng Test để lựa chọn siêu tham số.

## 3. Môi trường thực thi

| Thành phần | Phiên bản |
|---|---|
| Python | 3.11.9 |
| pandas | 2.2.3 |
| numpy | 2.4.6 |
| pyarrow | 27.0.0 |
| scikit-learn | 1.9.1 |
| PyYAML | 6.0.3 |

Hệ điều hành: Windows. Shell: PowerShell.
Pip check: không phát hiện dependency bị lỗi.

## 4. Dữ liệu đầu vào

| Chỉ tiêu | Giá trị |
|---|---:|
| Tổng số cửa sổ BGL | 61.841 |
| Độ dài cửa sổ | 300 giây |
| Tổng số cột | 26 |
| Đặc trưng Bộ A | 20 |
| Normal windows | 60.787 |
| Anomaly windows | 1.054 |
| Episodes | 730 |
| Tổng số dòng log bất thường | 348.460 |
| Timestamp trùng lặp | 0 |
| Data Contract | 15/15 PASS |

### 4.1. SHA-256 cấu hình và dữ liệu

| Tệp | SHA-256 |
|---|---|
| config/detection.yaml | 09737c1d351f35aa0c400c394f82a0d6722ce7df71977f87b88928b990fa7047 |
| config/experiment.yaml | 629030e5989df85d22185dd9a9b70e4c12ad7d0d2d220013a8cb716e070902af |
| config/severity_rules.yaml | b4f24c12088ba3ed945a82d5566111c90cadfd39153cfbf992f0670a795036b9 |
| config/drain3.ini | d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964 |
| data/features/bgl_windows_A.parquet | 07a281ae0e9c0957cc79cb9c18e7dca735a3a554e99fc43bd4545f4af8d7af56 |
| data/processed/bgl_episodes.csv | 102eb527582b38d824128b059cc529f874d5139e94e12bacb3c3918e42f399c9 |

Bốn mã hash cấu hình khớp Freeze Manifest K17. Hai mã hash dữ liệu được xác minh
không thay đổi trước và sau khi đánh giá.

## 5. Giao thức Zero Data Leakage

- Chia dữ liệu theo thời gian.
- Train chỉ chứa cửa sổ bình thường.
- Khoảng đệm tối thiểu 60 phút theo biên thời gian của splitter.
- Không giao nhau giữa Train và Test trong từng fold.
- Khởi tạo detector mới cho mỗi fold.
- Isolation Forest giữ nguyên q=0.99 và seed=42.
- Đánh giá 7 kịch bản với tổng cộng 13 folds.

### 5.1. Kết quả kiểm định phân chia dữ liệu

| Scenario | Fold | Train | Gap | Test | Train alerts | Test alerts | Observed gap (s) | Overlap | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| holdout_80_20 | 0 | 48574 | 11 | 12357 | 0 | 155 | 3600 | 0 | PASS |
| holdout_75_25 | 0 | 45545 | 11 | 15449 | 0 | 218 | 3600 | 0 | PASS |
| holdout_70_30 | 0 | 42479 | 11 | 18541 | 0 | 244 | 3600 | 0 | PASS |
| holdout_60_40 | 0 | 36368 | 11 | 24725 | 0 | 315 | 3600 | 0 | PASS |
| holdout_episodes_70_30 | 0 | 38132 | 133 | 22814 | 0 | 292 | 40500 | 0 | PASS |
| expanding_cv | 0 | 24288 | 11 | 9265 | 0 | 248 | 3600 | 0 | PASS |
| expanding_cv | 1 | 33316 | 11 | 9265 | 0 | 113 | 3600 | 0 | PASS |
| expanding_cv | 2 | 42479 | 11 | 9265 | 0 | 151 | 3600 | 0 | PASS |
| expanding_cv | 3 | 51604 | 11 | 9265 | 0 | 93 | 3600 | 0 | PASS |
| rolling_cv | 0 | 24288 | 11 | 9277 | 0 | 248 | 3600 | 0 | PASS |
| rolling_cv | 1 | 24225 | 11 | 9277 | 0 | 113 | 3600 | 0 | PASS |
| rolling_cv | 2 | 24210 | 11 | 9277 | 0 | 151 | 3600 | 0 | PASS |
| rolling_cv | 3 | 24363 | 11 | 9265 | 0 | 93 | 3600 | 0 | PASS |

**Lưu ý về gap:** bảng dùng khoảng cách giữa timestamp Test đầu tiên và timestamp Train sạch cuối cùng. Riêng episode, biên khai báo là 40.200 giây (1129546500 - 1129506300), còn khoảng cách quan sát là 40.500 giây (1129546500 - 1129506000); cả hai đều đạt yêu cầu tối thiểu 3.600 giây.

## 6. Thực thi đánh giá

Lệnh thực thi:

    python -X utf8 -u src/evaluation/runner.py --config config/experiment.yaml

Runner exit code: 0.

Lần chạy đầu tiên gặp UnicodeEncodeError do stdout sử dụng cp1252.
Khắc phục bằng UTF-8 trên PowerShell, không thay đổi mã nguồn và cấu hình.

## 7. Kết quả Mean ± Std

Độ lệch chuẩn tổng hợp sử dụng ddof=0.
Kịch bản Holdout có một fold nên Std bằng 0.

| Scenario | Detector | Folds | Precision | Recall | F1 | Accuracy | MCC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| expanding_cv | Baseline_ZScore | 4 | 0.1529 ± 0.1101 | 0.0902 ± 0.0979 | 0.0991 ± 0.0969 | 0.9801 ± 0.0077 | 0.1006 ± 0.0944 |
| expanding_cv | Isolation_Forest | 4 | 0.5673 ± 0.1746 | 0.1079 ± 0.0733 | 0.1768 ± 0.1132 | 0.9842 ± 0.0071 | 0.2363 ± 0.1235 |
| expanding_cv | Rule_FATAL | 4 | 0.6061 ± 0.0836 | 0.9821 ± 0.0246 | 0.7463 ± 0.0670 | 0.9894 ± 0.0033 | 0.7655 ± 0.0572 |
| holdout_60_40 | Baseline_ZScore | 1 | 0.0577 ± 0.0000 | 0.0190 ± 0.0000 | 0.0286 ± 0.0000 | 0.9835 ± 0.0000 | 0.0261 ± 0.0000 |
| holdout_60_40 | Isolation_Forest | 1 | 0.7705 ± 0.0000 | 0.1492 ± 0.0000 | 0.2500 ± 0.0000 | 0.9886 ± 0.0000 | 0.3360 ± 0.0000 |
| holdout_60_40 | Rule_FATAL | 1 | 0.5543 ± 0.0000 | 0.9714 ± 0.0000 | 0.7059 ± 0.0000 | 0.9897 ± 0.0000 | 0.7298 ± 0.0000 |
| holdout_70_30 | Baseline_ZScore | 1 | 0.2196 ± 0.0000 | 0.1926 ± 0.0000 | 0.2052 ± 0.0000 | 0.9804 ± 0.0000 | 0.1958 ± 0.0000 |
| holdout_70_30 | Isolation_Forest | 1 | 0.7931 ± 0.0000 | 0.1885 ± 0.0000 | 0.3046 ± 0.0000 | 0.9887 ± 0.0000 | 0.3834 ± 0.0000 |
| holdout_70_30 | Rule_FATAL | 1 | 0.5995 ± 0.0000 | 0.9631 ± 0.0000 | 0.7390 ± 0.0000 | 0.9910 ± 0.0000 | 0.7561 ± 0.0000 |
| holdout_75_25 | Baseline_ZScore | 1 | 0.3583 ± 0.0000 | 0.1972 ± 0.0000 | 0.2544 ± 0.0000 | 0.9837 ± 0.0000 | 0.2582 ± 0.0000 |
| holdout_75_25 | Isolation_Forest | 1 | 0.8545 ± 0.0000 | 0.2156 ± 0.0000 | 0.3443 ± 0.0000 | 0.9884 ± 0.0000 | 0.4259 ± 0.0000 |
| holdout_75_25 | Rule_FATAL | 1 | 0.7026 ± 0.0000 | 0.9862 ± 0.0000 | 0.8206 ± 0.0000 | 0.9939 ± 0.0000 | 0.8298 ± 0.0000 |
| holdout_80_20 | Baseline_ZScore | 1 | 0.3750 ± 0.0000 | 0.1935 ± 0.0000 | 0.2553 ± 0.0000 | 0.9858 ± 0.0000 | 0.2629 ± 0.0000 |
| holdout_80_20 | Isolation_Forest | 1 | 0.8261 ± 0.0000 | 0.2452 ± 0.0000 | 0.3781 ± 0.0000 | 0.9899 ± 0.0000 | 0.4468 ± 0.0000 |
| holdout_80_20 | Rule_FATAL | 1 | 0.7078 ± 0.0000 | 1.0000 ± 0.0000 | 0.8289 ± 0.0000 | 0.9948 ± 0.0000 | 0.8391 ± 0.0000 |
| holdout_episodes_70_30 | Baseline_ZScore | 1 | 0.2033 ± 0.0000 | 0.1678 ± 0.0000 | 0.1839 ± 0.0000 | 0.9809 ± 0.0000 | 0.1751 ± 0.0000 |
| holdout_episodes_70_30 | Isolation_Forest | 1 | 0.7843 ± 0.0000 | 0.1370 ± 0.0000 | 0.2332 ± 0.0000 | 0.9885 ± 0.0000 | 0.3249 ± 0.0000 |
| holdout_episodes_70_30 | Rule_FATAL | 1 | 0.5593 ± 0.0000 | 0.9692 ± 0.0000 | 0.7093 ± 0.0000 | 0.9898 ± 0.0000 | 0.7322 ± 0.0000 |
| rolling_cv | Baseline_ZScore | 4 | 0.2133 ± 0.1090 | 0.1724 ± 0.1454 | 0.1768 ± 0.1416 | 0.9791 ± 0.0068 | 0.1737 ± 0.1362 |
| rolling_cv | Isolation_Forest | 4 | 0.5465 ± 0.1990 | 0.1274 ± 0.1170 | 0.1963 ± 0.1667 | 0.9845 ± 0.0071 | 0.2459 ± 0.1694 |
| rolling_cv | Rule_FATAL | 4 | 0.6061 ± 0.0836 | 0.9821 ± 0.0246 | 0.7463 ± 0.0670 | 0.9895 ± 0.0033 | 0.7655 ± 0.0572 |

## 8. Confusion Matrix - Holdout 80/20

| Detector | TP | FP | FN | TN | F1 | MCC |
| --- | --- | --- | --- | --- | --- | --- |
| Rule_FATAL | 155 | 64 | 0 | 12138 | 0.8289 | 0.8391 |
| Baseline_ZScore | 30 | 50 | 125 | 12152 | 0.2553 | 0.2629 |
| Isolation_Forest | 38 | 8 | 117 | 12194 | 0.3781 | 0.4468 |

## 9. Phân tích kết quả

### 9.1. Rule_FATAL

Đạt F1 cao nhất trong cả 7 kịch bản. Holdout 80/20 phát hiện đủ
155 cửa sổ bất thường, với Recall bằng 1.0000.

Kết quả cần được giải thích theo đặc thù nhãn BGL có liên hệ chặt chẽ
với severity FATAL/FAILURE. Không suy rộng hiệu quả tương đương cho mọi nguồn log.

### 9.2. Isolation Forest

Precision cao ở các kịch bản Holdout nhưng Recall thấp.
Holdout 80/20 có 8 FP và 117 FN.

Kết quả phản ánh sự đánh đổi giữa hạn chế báo nhầm và khả năng phát hiện
bất thường với q=0.99. Không điều chỉnh ngưỡng dựa trên kết quả Test.

### 9.3. Baseline_ZScore

F1 thấp nhất trong cả 7 kịch bản. Đặc trưng số lượng log không nhận diện
đầy đủ các bất thường liên quan đến ngữ nghĩa và severity trong đánh giá này.

### 9.4. Cross Validation

Expanding CV và Rolling CV cho phép quan sát sự thay đổi hiệu quả theo
phạm vi Train của từng fold.

Rule_FATAL có F1 giống nhau ở hai giao thức vì sử dụng luật cố định và
có cùng TP, FP, FN tương ứng với các fold trong bộ kết quả này; các detector
học từ Train có thể thay đổi dự đoán theo phạm vi dữ liệu huấn luyện.

## 10. Đối chiếu với H7 và lịch sử sử dụng Test

Trước thời điểm freeze 25/12/2026, H7 đã đánh giá cả 7 kịch bản trên
Test BGL. Việc lựa chọn siêu tham số của H7 thực hiện trên validation tách từ Train.

Cấu hình q=0.99 được giữ theo quyết định ngày 15/12/2026, tương ứng IF_default
của H7.

Kết quả T7 nhìn chung nhất quán với xu hướng H7. Theo đối chiếu trực tiếp với `reports/h7/if_eval_folds.csv`,
36/39 detector-fold khớp Train, Test và TP/FP/FN/TN. Ba dòng khác biệt duy nhất
thuộc `holdout_episodes_70_30/0`: Train sạch 38.132 cửa sổ không đổi;
Test tăng từ 22.813 (H7) lên 22.814 (T7), số nhãn dương tăng từ 291 lên 292.

Splitter frozen căn đầu episode xuống biên cửa sổ 300 giây và lấy Test theo
điều kiện `ts_epoch >= test_start_ts`. B03 tái dựng split và xác nhận mốc
Test đầu tiên là `1129546500` (2005-10-17T10:55:00+00:00), cửa sổ này
nằm trong Test và có `y_true=1`. Prediction gốc T7 tại đây:
Rule_FATAL=1, Baseline_ZScore=0, Isolation_Forest=0.

| Detector | Δ Test | Δ TP | Δ FP | Δ FN | Δ TN |
|---|---:|---:|---:|---:|---:|
| Rule_FATAL | +1 | +1 | 0 | 0 | 0 |
| Baseline_ZScore | +1 | 0 | 0 | +1 | 0 |
| Isolation_Forest | +1 | 0 | 0 | +1 | 0 |

Các delta H7–T7 khớp chính xác đóng góp của cửa sổ tại biên này. Episode 510 bắt đầu tại epoch 1129546582, kết thúc 1129546589,
được căn xuống 1129546500. Nếu chỉ lọc các cửa sổ có timestamp từ mốc
raw start 1129546582, dữ liệu frozen cho 22.813 cửa sổ Test và 291 nhãn
dương, đúng kích thước H7. Đây là đối chiếu membership theo biên,
không phải chạy lại detector. Không có artifact prediction theo từng timestamp của H7 trong phạm vi
kiểm tra nên không khẳng định tái dựng chính xác membership lịch sử hay
root cause ở phiên bản H7 cũ. Không chạy lại T7 hoặc chỉnh cấu hình.

Hai CSV cũ tại freeze tag chứa kết quả trên quy mô Test nhỏ hơn. Holdout 80/20
trước đó có 1.227 cửa sổ Test, trong khi T7 sử dụng 12.357 cửa sổ Test.

T7 là kiểm chứng tái lập độc lập trên cấu hình đóng băng, không phải lần đầu
tập Test BGL được sử dụng.

## 11. Kiểm định độc lập kết quả

| Nội dung | Kết quả |
|---|---|
| Scenarios | 7/7 PASS |
| Frozen folds | 13/13 PASS |
| Detector-fold results | 39/39 PASS |
| Prediction rows | 504.126/504.126 PASS |
| Unique prediction keys | PASS |
| Binary labels | PASS |
| Finite scores | PASS |
| Test timestamp alignment | PASS |
| Ground truth alignment | PASS |
| Confusion matrices | PASS |
| Precision, Recall, F1, Accuracy, MCC | PASS |
| Mean and Std | 21/21 PASS |
| Audit exit code | 0 |

Các metrics được đối soát lại trực tiếp từ predictions và ground truth,
không gọi hàm tính metrics của Runner.

### 11.1. Bằng chứng bổ sung B03 (review PR #133)

Manifest [t7_zero_leakage_manifest.json](t7_zero_leakage_manifest.json)
ghi nhận freeze SHA, Git blob, hash sáu đầu vào, hash cả ba artifact,
các biên epoch Train/Gap/Test, min/max timestamp thực tế, số cửa sổ và nhãn dương
từng phần, overlap giữa tất cả cặp phân vùng, và kết quả so khớp toàn bộ
prediction cùng confusion matrix theo 39 detector-fold. Hai khái niệm gap được
ghi riêng: khoảng cách biên chính thức của splitter và khoảng cách timestamp
quan sát giữa Test đầu tiên và Train sạch cuối cùng.

Bằng chứng reset/fit: kiểm tra tĩnh đúng mã nguồn frozen trong `runner.py`.
`run_all` gọi `run_scenario` ở chế độ detector mặc định; trong mỗi fold,
`get_registered_detectors` tạo mới ba detector, sau đó `fit(train_df)`
trước `predict(test_df)`. Không có trace runtime riêng ghi lại object identity
từ lần chạy lịch sử; không gán cho kiểm tra tĩnh ý nghĩa như trace runtime.
Script bổ sung chỉ tái dựng splitter và đối soát kết quả có sẵn,
không gọi Runner, không huấn luyện và không tạo prediction mới.

## 12. Tính toàn vẹn sau đánh giá

- HEAD tại thời điểm đánh giá khớp freeze commit.
- Không có thay đổi nội dung src/ và config/.
- Post-evaluation SHA-256 integrity: 6/6 PASS.
- Không thay đổi threshold hoặc siêu tham số.

## 13. Bằng chứng đầu ra

SHA-256 và kích thước trong bảng là của byte gốc lần chạy T7 trên Windows.
Hai CSV kết quả đã được xác minh: bản CRLF có đúng SHA-256 bên dưới, còn
bản LF trong Git có hash khác dù nội dung dữ liệu giống nhau. File predictions
phải khớp nguyên byte gốc, không mở rồi lưu lại qua Excel hoặc chuẩn hóa newline.

| Tệp | Line ending bản kiểm định | SHA-256 bản kiểm định |
|---|---|---|
| evaluation_folds_raw.csv | CRLF | `b6dc9b009b20bbf32b1fa6efd6c909834ef28989ec87b6520417a824d7003355` |
| evaluation_mean_std_summary.csv | CRLF | `654a381fe2f704d9164e92a459f3ed6be560de1418ab0125083c5b65dbaf1b61` |
| baseline_predictions.csv | CRLF | `0aaf0e05dca1ea487dc564eb73f801189ca3d3755edd74f65caaf22bd4ed9258` |

Hash LF của hai CSV trên Git lần lượt:

- `evaluation_folds_raw.csv`: `3074c045ecb869c7512262eabb9b3104f910fe6a0f90578554d42767cff890bb` (5972 bytes).
- `evaluation_mean_std_summary.csv`: `dba03378c1ed9f718bc536be3078d4b89ae0a86ba9413f5e3eaed4d51ccc6ada` (5559 bytes).

| Tệp | Bytes | SHA-256 |
|---|---:|---|
| evaluation_folds_raw.csv | 6012 | b6dc9b009b20bbf32b1fa6efd6c909834ef28989ec87b6520417a824d7003355 |
| evaluation_mean_std_summary.csv | 5581 | 654a381fe2f704d9164e92a459f3ed6be560de1418ab0125083c5b65dbaf1b61 |
| baseline_predictions.csv | 26580902 | 0aaf0e05dca1ea487dc564eb73f801189ca3d3755edd74f65caaf22bd4ed9258 |

File baseline_predictions.csv được lưu local theo quy định .gitignore của
repository; cần bàn giao nguyên gốc qua kênh nội bộ để reviewer kiểm chứng.

## 14. Giới hạn nghiên cứu

- BGL có mất cân bằng lớp nghiêm trọng.
- Nhãn BGL có tương quan mạnh với severity.
- Các tập Test có thể trùng nhau giữa các kịch bản.
- 504.126 prediction rows không phải số cửa sổ độc lập.
- Chưa thể khẳng định hiệu quả tương đương trên log VNPT NET.
- Kiểm chứng Frozen Model Bundle thuộc T8.
- Phân tích các ví dụ FP/FN điển hình thuộc T9.

## 15. Kết luận

T7 đã hoàn thành đánh giá offline theo Evaluation Framework chính thức trên
toàn bộ BGL và cấu hình đóng băng.

Toàn bộ kiểm định kỹ thuật và kiểm tra liêm chính đã thực hiện đều PASS.
Kết quả được giữ nguyên để phục vụ nghiệm thu, không tối ưu mô hình dựa trên Test.

Trạng thái: **TECHNICAL PASS - Chờ reviewer nghiệm thu.**

## 16. Tài liệu tham chiếu

- [Issue #55](https://github.com/anhkiet7879/detect-anomaly-network-log/issues/55)
- [Test Plan](../../docs/test_plan.md)
- [Evaluation Framework](../../docs/evaluation_framework.md)
- [BGL Freeze Manifest](../../docs/bgl_freeze_manifest.md)
- [H7 Summary](../h7/h7_summary.md)
- [Chi tiết kết quả 39 detector-fold](evaluation_folds_raw.csv)
- [Bảng tổng hợp 21 kết quả](evaluation_mean_std_summary.csv)

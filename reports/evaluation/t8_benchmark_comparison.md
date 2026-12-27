# T8 — Báo cáo kết quả thực nghiệm khách quan

## 1. Thông tin chung

| Hạng mục | Nội dung |
|---|---|
| Đề tài | N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng |
| Đơn vị | UTH – VNPT NET |
| Công việc | T8 – Baseline vs Isolation Forest |
| Người thực hiện | Lý Duy Khang |
| Vai trò | Independent Tester |
| Ngày thực hiện | 28/12/2026 |
| Nhánh | `feat/t8-frozen-benchmark` |
| Git tag | `bgl-freeze-v1.0` |
| Freeze commit | `ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6` |
| Frozen Bundle | `v_20261225T152524Z_1f4e093651a4` |
| Nguồn kết quả T7 | PR #133, merge commit `f32180f` |
| Kết quả kỹ thuật | PASS – Chờ reviewer nghiệm thu |

## 2. Mục tiêu và phạm vi

T8 tổng hợp và so sánh khách quan Rule_FATAL, Baseline_ZScore
và Isolation_Forest dựa trên kết quả thực nghiệm T7 đã merge.

Đồng thời kiểm chứng Frozen Model Bundle bằng pipeline suy luận
trên tập Test Holdout 80/20 đã khóa.

Không huấn luyện lại mô hình, không điều chỉnh threshold,
không chạy lại Official Evaluation Runner và không thay đổi
mã nguồn hoặc cấu hình đã đóng băng.

## 3. Giao thức đóng băng và kiểm chứng

- Cấu hình đóng băng: 4/4 SHA-256 PASS.
- Frozen Model Bundle: 6/6 SHA-256 PASS.
- Isolation Forest: score_quantile = 0.99, random seed = 42.
- Kích thước cửa sổ: 300 giây.
- Train sạch và buffer gap tối thiểu 3.600 giây.
- Reset State và fit riêng từng fold trong giao thức T7.
- Git diff giữa freeze tag và src/config/scripts/tests: rỗng.
- T8 sử dụng bundle đã huấn luyện; không thực hiện fit trên Test.

### 3.1. Tập Test đã khóa

| Chỉ tiêu | Giá trị |
|---|---:|
| Tổng số dòng BGL ban đầu | 4.747.953 |
| Số dòng Test | 481.379 |
| Test cutoff epoch | 1132683600 |
| Train maximum raw epoch | 1132679173 |
| Test minimum raw epoch | 1132683823 |
| Khoảng cách raw Train/Test quan sát được (giây) | 4.650 |
| Test maximum raw epoch | 1136390405 |
| Số cửa sổ Test | 12.357 |

T8 chạy offline với strict-config và no-overlap-check.
Không ghi PostgreSQL và không đẩy dữ liệu vào Loki.
Biên thời gian được đối chiếu trực tiếp với tập Test đã khóa,
không diễn giải no-overlap-check thành kiểm tra overlap runtime.

## 4. Kết quả thực nghiệm Mean ± Std

Bảng sử dụng đầy đủ 7 kịch bản, 13 folds và 39 kết quả
detector-fold đã được nghiệm thu trong T7.

Độ lệch chuẩn được tính theo ddof=0.
Các kịch bản holdout chỉ có một fold nên Std bằng 0.
Không gộp các fold hoặc kịch bản thành một tập Test độc lập mới.

| Scenario | Detector | Folds | Precision | Recall | F1 | Accuracy | MCC | FPR (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| holdout_80_20 | Rule_FATAL | 1 | 0.7078 ± 0.0000 | 1.0000 ± 0.0000 | 0.8289 ± 0.0000 | 0.9948 ± 0.0000 | 0.8391 ± 0.0000 | 0.5245 ± 0.0000 |
| holdout_80_20 | Baseline_ZScore | 1 | 0.3750 ± 0.0000 | 0.1935 ± 0.0000 | 0.2553 ± 0.0000 | 0.9858 ± 0.0000 | 0.2629 ± 0.0000 | 0.4098 ± 0.0000 |
| holdout_80_20 | Isolation_Forest | 1 | 0.8261 ± 0.0000 | 0.2452 ± 0.0000 | 0.3781 ± 0.0000 | 0.9899 ± 0.0000 | 0.4468 ± 0.0000 | 0.0656 ± 0.0000 |
| holdout_75_25 | Rule_FATAL | 1 | 0.7026 ± 0.0000 | 0.9862 ± 0.0000 | 0.8206 ± 0.0000 | 0.9939 ± 0.0000 | 0.8298 ± 0.0000 | 0.5975 ± 0.0000 |
| holdout_75_25 | Baseline_ZScore | 1 | 0.3583 ± 0.0000 | 0.1972 ± 0.0000 | 0.2544 ± 0.0000 | 0.9837 ± 0.0000 | 0.2582 ± 0.0000 | 0.5055 ± 0.0000 |
| holdout_75_25 | Isolation_Forest | 1 | 0.8545 ± 0.0000 | 0.2156 ± 0.0000 | 0.3443 ± 0.0000 | 0.9884 ± 0.0000 | 0.4259 ± 0.0000 | 0.0525 ± 0.0000 |
| holdout_70_30 | Rule_FATAL | 1 | 0.5995 ± 0.0000 | 0.9631 ± 0.0000 | 0.7390 ± 0.0000 | 0.9910 ± 0.0000 | 0.7561 ± 0.0000 | 0.8581 ± 0.0000 |
| holdout_70_30 | Baseline_ZScore | 1 | 0.2196 ± 0.0000 | 0.1926 ± 0.0000 | 0.2052 ± 0.0000 | 0.9804 ± 0.0000 | 0.1958 ± 0.0000 | 0.9127 ± 0.0000 |
| holdout_70_30 | Isolation_Forest | 1 | 0.7931 ± 0.0000 | 0.1885 ± 0.0000 | 0.3046 ± 0.0000 | 0.9887 ± 0.0000 | 0.3834 ± 0.0000 | 0.0656 ± 0.0000 |
| holdout_60_40 | Rule_FATAL | 1 | 0.5543 ± 0.0000 | 0.9714 ± 0.0000 | 0.7059 ± 0.0000 | 0.9897 ± 0.0000 | 0.7298 ± 0.0000 | 1.0078 ± 0.0000 |
| holdout_60_40 | Baseline_ZScore | 1 | 0.0577 ± 0.0000 | 0.0190 ± 0.0000 | 0.0286 ± 0.0000 | 0.9835 ± 0.0000 | 0.0261 ± 0.0000 | 0.4015 ± 0.0000 |
| holdout_60_40 | Isolation_Forest | 1 | 0.7705 ± 0.0000 | 0.1492 ± 0.0000 | 0.2500 ± 0.0000 | 0.9886 ± 0.0000 | 0.3360 ± 0.0000 | 0.0574 ± 0.0000 |
| holdout_episodes_70_30 | Rule_FATAL | 1 | 0.5593 ± 0.0000 | 0.9692 ± 0.0000 | 0.7093 ± 0.0000 | 0.9898 ± 0.0000 | 0.7322 ± 0.0000 | 0.9901 ± 0.0000 |
| holdout_episodes_70_30 | Baseline_ZScore | 1 | 0.2033 ± 0.0000 | 0.1678 ± 0.0000 | 0.1839 ± 0.0000 | 0.9809 ± 0.0000 | 0.1751 ± 0.0000 | 0.8525 ± 0.0000 |
| holdout_episodes_70_30 | Isolation_Forest | 1 | 0.7843 ± 0.0000 | 0.1370 ± 0.0000 | 0.2332 ± 0.0000 | 0.9885 ± 0.0000 | 0.3249 ± 0.0000 | 0.0488 ± 0.0000 |
| expanding_cv | Rule_FATAL | 4 | 0.6061 ± 0.0836 | 0.9821 ± 0.0246 | 0.7463 ± 0.0670 | 0.9894 ± 0.0033 | 0.7655 ± 0.0572 | 1.0406 ± 0.3192 |
| expanding_cv | Baseline_ZScore | 4 | 0.1529 ± 0.1101 | 0.0902 ± 0.0979 | 0.0991 ± 0.0969 | 0.9801 ± 0.0077 | 0.1006 ± 0.0944 | 0.4935 ± 0.6145 |
| expanding_cv | Isolation_Forest | 4 | 0.5673 ± 0.1746 | 0.1079 ± 0.0733 | 0.1768 ± 0.1132 | 0.9842 ± 0.0071 | 0.2363 ± 0.1235 | 0.1046 ± 0.0582 |
| rolling_cv | Rule_FATAL | 4 | 0.6061 ± 0.0836 | 0.9821 ± 0.0246 | 0.7463 ± 0.0670 | 0.9895 ± 0.0033 | 0.7655 ± 0.0572 | 1.0394 ± 0.3185 |
| rolling_cv | Baseline_ZScore | 4 | 0.2133 ± 0.1090 | 0.1724 ± 0.1454 | 0.1768 ± 0.1416 | 0.9791 ± 0.0068 | 0.1737 ± 0.1362 | 0.6838 ± 0.5325 |
| rolling_cv | Isolation_Forest | 4 | 0.5465 ± 0.1990 | 0.1274 ± 0.1170 | 0.1963 ± 0.1667 | 0.9845 ± 0.0071 | 0.2459 ± 0.1694 | 0.1126 ± 0.0633 |

FPR được tính bằng FP / (FP + TN), biểu diễn theo phần trăm,
sau đó tổng hợp Mean ± Std theo từng nhóm fold.

### 4.1. Confusion matrix — Holdout 80/20

| Detector | TP | FP | FN | TN | FPR |
| --- | --- | --- | --- | --- | --- |
| Rule_FATAL | 155 | 64 | 0 | 12138 | 0.5245% |
| Baseline_ZScore | 30 | 50 | 125 | 12152 | 0.4098% |
| Isolation_Forest | 38 | 8 | 117 | 12194 | 0.0656% |

## 5. Kiểm chứng Frozen Pipeline

### 5.1. Kết quả thực thi

| Chỉ tiêu | Giá trị |
| --- | --- |
| Dòng log đã đọc | 481379 |
| Dòng log parse thành công | 481379 |
| Dòng quarantine | 0 |
| Cửa sổ Test | 12357 |
| Cảnh báo trước deduplication | 827 |
| Cảnh báo sau deduplication | 530 |
| Tỷ lệ giảm cảnh báo | 35.91% |
| Alert Schema | 530/530 PASS |
| Evidence Schema | 530/530 PASS |
| Thời gian thực thi (giây) | 53.06 |
| Ghi PostgreSQL | 0 |
| Đẩy Loki | 0 |

### 5.2. Số cảnh báo theo detector

| Detector | Trước dedup | Sau dedup |
| --- | --- | --- |
| Rule_FATAL | 219 | 142 |
| Rule_NewTemplate | 469 | 281 |
| Rule_RareTemplate | 13 | 11 |
| Baseline_ZScore | 80 | 52 |
| Isolation_Forest | 46 | 44 |

### 5.3. Đối chiếu tập dự đoán bất thường T7 và T8

| Detector | T7 | T8 | T7-only | T8-only | Kết quả |
| --- | --- | --- | --- | --- | --- |
| Rule_FATAL | 219 | 219 | 0 | 0 | PASS |
| Baseline_ZScore | 80 | 80 | 0 | 0 | PASS |
| Isolation_Forest | 46 | 46 | 0 | 0 | PASS |

Ba detector có tập timestamp dự đoán bất thường trùng khớp
hoàn toàn với T7 Holdout 80/20.

Đây là bằng chứng tái lập dự đoán nhị phân, không phải bằng chứng
điểm anomaly score giống nhau tuyệt đối.

Rule_NewTemplate và Rule_RareTemplate thuộc pipeline vận hành,
không nằm trong phép so sánh ba detector của T7.
Không diễn giải tổng số cảnh báo sau deduplication thành số TP.

## 6. Nhận định chuyên môn

### 6.1. Hiệu quả phát hiện

- Isolation Forest vượt Baseline_ZScore về F1 trong
  7/7 kịch bản.
- Rule_FATAL đạt F1 cao nhất trong 7/7 kịch bản.
- Isolation Forest đạt Precision cao nhưng Recall còn thấp,
  thể hiện sự đánh đổi giữa cảnh báo giả và bỏ sót bất thường.
- Đặc thù nhãn BGL gắn chặt với các log FATAL/FAILURE
  giải thích lợi thế của detector dựa trên luật.
- Isolation Forest đóng vai trò tín hiệu bổ trợ, không thay thế
  trực tiếp Rule_FATAL.
- Chưa có đủ bằng chứng từ T8 để kết luận Isolation Forest phát
  hiện thêm bất thường không có FATAL; nội dung này cần được
  đối chiếu trong phân tích lỗi T9.

### 6.2. Hạn chế và tính minh bạch

BGL có phân bố nhãn mất cân bằng mạnh. Vì vậy Accuracy chỉ
đóng vai trò tham khảo; Precision, Recall, F1, MCC và FPR
được ưu tiên khi so sánh detector.

Episode Recall cần được đánh giá theo giao thức episode riêng,
không suy ra trực tiếp từ số cửa sổ dự đoán bất thường.

Lưu ý minh bạch: H7 trước đóng băng đã quan sát tập Test khi
chốt q = 0.99; lượt chạy T7–T8 trên bgl-freeze-v1.0 đóng vai
trò kiểm chứng tái lập độc lập không chỉnh ngưỡng.

Kết quả T8 không được diễn giải là đánh giá trên một tập Test
hoàn toàn chưa từng được quan sát.

## 7. Tính toàn vẹn và bàn giao artifact

Checksum của hai bảng CSV T7 dưới đây được tính trên bản
working copy CRLF của máy Windows tại thời điểm đánh giá.

| Tệp | SHA-256 | Kết quả |
| --- | --- | --- |
| `evaluation_folds_raw.csv` | `b6dc9b009b20bbf32b1fa6efd6c909834ef28989ec87b6520417a824d7003355` | PASS |
| `evaluation_mean_std_summary.csv` | `654a381fe2f704d9164e92a459f3ed6be560de1418ab0125083c5b65dbaf1b61` | PASS |
| `t8_independent_audit.json` | `5962b9c3e357298e873c95864daf911bddc3536485850e5a61f71f97c5d636dc` | PASS |
| `t8_bundle_run_summary.json` | `43169a018d584b95c13ae07168808d2f820f272db41724b25a783daba8d7762c` | PASS |
| `t8_bundle_alerts.json` | `a67a2edd072d11a23d4722f674269ecd1198f0b26d6513b2497f80324ebc3945` | PASS |
| `baseline_predictions.csv` | `0aaf0e05dca1ea487dc564eb73f801189ca3d3755edd74f65caaf22bd4ed9258` | PASS |
| `bgl_test_locked.csv` | `a539074320e670b703bda379d3e79f2bb9e7e17d82c10d6d5be268518466296a` | PASS |

Artifact dự đoán T7 và dữ liệu Test đã khóa được bảo quản
ngoài Git và bàn giao cho nhóm khi cần đối soát.

### 7.1. Checksum working copy và Git staged blob

Các checksum artifact phản ánh byte gốc tại máy đánh giá.
Git có thể chuẩn hóa CRLF thành LF khi staging.

| Tệp | SHA-256 working copy | SHA-256 Git staged blob |
|---|---|---|
| `t8_bundle_run_summary.json` | `43169a018d584b95c13ae07168808d2f820f272db41724b25a783daba8d7762c` | `4cb4435b9a4186470514d7eb3e0486824efcd3ed3545dd0772058b2bb31659ed` |
| `t8_independent_audit.json` | `5962b9c3e357298e873c95864daf911bddc3536485850e5a61f71f97c5d636dc` | `abbbccf3b6a841a873ff818dab719340129034590fe85c4afc26c722e335bd2c` |

### 7.2. Bàn giao artifact ngoài Git

Tệp `t8_bundle_alerts.json` chứa 530 cảnh báo sau deduplication
được giữ nguyên byte gốc và bàn giao nội bộ cho reviewer.

SHA-256:

`a67a2edd072d11a23d4722f674269ecd1198f0b26d6513b2497f80324ebc3945`

Tệp `t8_bundle_run.log` được lưu làm nhật ký thực thi cục bộ.

## 8. Kết luận

T8 đạt yêu cầu kiểm chứng kỹ thuật trên Frozen Model Bundle.

- 21/21 nhóm kết quả Mean ± Std.
- 210/210 giá trị tổng hợp được kiểm tra lại.
- 530/530 Alert Schema và Evidence Schema hợp lệ.
- 3/3 detector có tập dự đoán bất thường khớp với T7.
- Không điều chỉnh cấu hình, threshold hoặc mô hình.
- Không phát sinh ghi dữ liệu vào PostgreSQL hoặc Loki.

Trạng thái: PASS về kỹ thuật, chờ reviewer nghiệm thu.

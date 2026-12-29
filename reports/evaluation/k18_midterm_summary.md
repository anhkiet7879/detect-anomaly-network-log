# K18 — BÁO CÁO TỔNG HỢP NGHIỆM THU & SO SÁNH THỰC NGHIỆM GIỮA KỲ (CORE BGL)

## 1. Thông tin chung & Chuỗi truy vết đóng băng

| Hạng mục | Nội dung đã xác minh |
|---|---|
| **Mã Task** | **K18 (P0)** — Tổng hợp bảng so sánh & phân tích FP/FN phục vụ báo cáo giữa kỳ |
| **Đề tài** | N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng (HKDN UTH – VNPT NET) |
| **Người tổng hợp** | Anh Kiệt (Leader & System Architect) |
| **Nguồn đánh giá độc lập** | Lý Duy Khang (Independent Tester) — T6, T7, T8, T9 |
| **Ngày chốt tổng hợp** | 30/12/2026 (phục vụ bảo vệ giữa kỳ ngày **31/12/2026**) |
| **Mốc đóng băng (K17)** | Git tag `bgl-freeze-v1.0` tại commit `ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6` (PR `#132`) |
| **Trạng thái nhánh `main`** | Commit `ab927d7` (đã merge PR `#133` T7, PR `#135` T8, PR `#136` T9, PR `#137` Docs) |
| **Frozen Model Bundle** | `v_20261225T152524Z_1f4e093651a4` (`models/bgl/CURRENT`) |
| **Kiểm tra liêm chính** | `git diff bgl-freeze-v1.0 -- src/ config/` **rỗng hoàn toàn** (`PASS`) |
| **PR giữ sau giữa kỳ** | PR `#101` (`OpenSSH`) và PR `#128` (`TelecomTS / VNPT`) — giữ chưa merge tới Tuần 10–11 |

---

## 2. Kết quả Nghiệm thu Tiêu chí "BGL Done" & Đầu ra `T6` – `T9`

### 2.1. Đối chiếu 4 tiêu chí "BGL Done" (Mục 6.1)

| # | Tiêu chí "BGL Done" | Bằng chứng xác minh | Trạng thái |
|---|---|---|---|
| 1 | **E2E Pipeline CLI/API → PostgreSQL/Loki → Grafana** | Nghiệm thu stack sạch (`-p k15-accept --profile api`): CLI + `POST /ingest` chạy đầu–cuối, `GET /health` OK, overlap protection chặn ghi đè, Grafana P6/P7/P8 provisioning + role chỉ đọc `p7_grafana`, tổng RAM 4 container `362,10 MiB` | **PASS** |
| 2 | **Evidence & Playbook đầy đủ** | `PB-001`/`PB-002`/`PB-003` nạp qua `GET /alerts/{id}`; T8 xác minh `530/530` Alert Schema & `530/530` Evidence Schema hợp lệ trên lát cắt Test khóa | **PASS** |
| 3 | **Bảng so sánh đa kịch bản `Mean ± Std` (Rule + Z-score vs Isolation Forest)** | T7 + T8 hoàn tất đủ 7 kịch bản, 13 folds, 39 nhóm detector-fold trên 61.841 cửa sổ BGL (PR `#133`, `#135`) | **PASS** |
| 4 | **Hướng dẫn cài đặt sạch (`README.md`) & Tài liệu đồng bộ** | Đã đồng bộ `README.md`, `docs/srs.md`, `docs/system_analysis_and_design.md`, `docs/test_plan.md`, `docs/bgl_freeze_manifest.md` (PR `#132`, `#137`) | **PASS** |

### 2.2. Đối chiếu 6 tiêu chí nghiệm thu `T7` – `T9` (`docs/test_plan.md`)

| # | Tiêu chí bắt buộc | Bằng chứng thực tế trên `main` (`ab927d7`) | Trạng thái |
|---|---|---|---|
| 1 | `evaluation_folds_raw.csv` đủ 15 cột chuẩn | 39 dòng detector-fold (7 kịch bản, 13 folds), SHA-256 CRLF khớp T7 | **PASS** |
| 2 | `evaluation_mean_std_summary.csv` đủ 3 detector × 7 kịch bản (`ddof=0`) | 21 nhóm tổng hợp, 210/210 giá trị đã tái kiểm định ở T8 | **PASS** |
| 3 | `baseline_predictions.csv` đủ 3 detector | `504.126` dòng dự đoán (lưu ngoài Git theo `.gitignore`), SHA-256 `0aaf0e05...` khớp T7/T8/T9 | **PASS** |
| 4 | Phân tích tối đa 5 FP & tối đa 5 FN theo từng detector (`T9`) | **30/30 ca** (đúng 5 FP + 5 FN × 3 detector trên 25 cửa sổ duy nhất), 0 sai lệch với `baseline_predictions.csv` | **PASS** |
| 5 | Tổng hợp Synthetic Fault Injection (`T6`) | `python -m pytest -v tests/test_synthetic_fault_injection.py` → **`13 passed in 1.91s`** (xem §6) | **PASS** |
| 6 | Liêm chính sau mở Test (`git diff bgl-freeze-v1.0 -- src/ config/`) | Rỗng hoàn toàn; 4/4 SHA-256 cấu hình và 6/6 SHA-256 bundle khớp Freeze Manifest | **PASS** |

---

## 3. Bảng So sánh Hiệu năng Chính thức `Mean ± Std` (7 Kịch bản BGL)

- **Dữ liệu:** `data/features/bgl_windows_A.parquet` (**61.841** cửa sổ 5 phút, **60.787** bình thường / **1.054** bất thường, 20 đặc trưng Bộ A) và `data/processed/bgl_episodes.csv` (**730** đợt sự cố, gap 900s).
- **Giao thức Zero Data Leakage:** Chia theo trục thời gian, `clean_train_only = true`, `buffer_gap_mins = 60` (`≥ 3.600s`), `reset_state = true`, `Isolation_Forest` cố định `score_quantile = 0.99`, `random_seed = 42`.
- **Quy ước tính:** `Mean ± Std` tính với `ddof = 0`; các kịch bản Holdout có 1 fold nên `Std = 0.0000`. `FPR (%) = FP / (FP + TN) × 100`.

### 3.1. Bảng tổng hợp 7 kịch bản (21 nhóm)

| Kịch bản | Detector | Folds | Precision | Recall | F1 | Accuracy | MCC | FPR (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `holdout_80_20` | `Rule_FATAL` | 1 | `0.7078 ± 0.0000` | `1.0000 ± 0.0000` | **`0.8289 ± 0.0000`** | `0.9948 ± 0.0000` | **`0.8391 ± 0.0000`** | `0.5245 ± 0.0000` |
| `holdout_80_20` | `Baseline_ZScore` | 1 | `0.3750 ± 0.0000` | `0.1935 ± 0.0000` | `0.2553 ± 0.0000` | `0.9858 ± 0.0000` | `0.2629 ± 0.0000` | `0.4098 ± 0.0000` |
| `holdout_80_20` | `Isolation_Forest` | 1 | **`0.8261 ± 0.0000`** | `0.2452 ± 0.0000` | `0.3781 ± 0.0000` | `0.9899 ± 0.0000` | `0.4468 ± 0.0000` | **`0.0656 ± 0.0000`** |
| `holdout_75_25` | `Rule_FATAL` | 1 | `0.7026 ± 0.0000` | `0.9862 ± 0.0000` | **`0.8206 ± 0.0000`** | `0.9939 ± 0.0000` | **`0.8298 ± 0.0000`** | `0.5975 ± 0.0000` |
| `holdout_75_25` | `Baseline_ZScore` | 1 | `0.3583 ± 0.0000` | `0.1972 ± 0.0000` | `0.2544 ± 0.0000` | `0.9837 ± 0.0000` | `0.2582 ± 0.0000` | `0.5055 ± 0.0000` |
| `holdout_75_25` | `Isolation_Forest` | 1 | **`0.8545 ± 0.0000`** | `0.2156 ± 0.0000` | `0.3443 ± 0.0000` | `0.9884 ± 0.0000` | `0.4259 ± 0.0000` | **`0.0525 ± 0.0000`** |
| `holdout_70_30` | `Rule_FATAL` | 1 | `0.5995 ± 0.0000` | `0.9631 ± 0.0000` | **`0.7390 ± 0.0000`** | `0.9910 ± 0.0000` | **`0.7561 ± 0.0000`** | `0.8581 ± 0.0000` |
| `holdout_70_30` | `Baseline_ZScore` | 1 | `0.2196 ± 0.0000` | `0.1926 ± 0.0000` | `0.2052 ± 0.0000` | `0.9804 ± 0.0000` | `0.1958 ± 0.0000` | `0.9127 ± 0.0000` |
| `holdout_70_30` | `Isolation_Forest` | 1 | **`0.7931 ± 0.0000`** | `0.1885 ± 0.0000` | `0.3046 ± 0.0000` | `0.9887 ± 0.0000` | `0.3834 ± 0.0000` | **`0.0656 ± 0.0000`** |
| `holdout_60_40` | `Rule_FATAL` | 1 | `0.5543 ± 0.0000` | `0.9714 ± 0.0000` | **`0.7059 ± 0.0000`** | `0.9897 ± 0.0000` | **`0.7298 ± 0.0000`** | `1.0078 ± 0.0000` |
| `holdout_60_40` | `Baseline_ZScore` | 1 | `0.0577 ± 0.0000` | `0.0190 ± 0.0000` | `0.0286 ± 0.0000` | `0.9835 ± 0.0000` | `0.0261 ± 0.0000` | `0.4015 ± 0.0000` |
| `holdout_60_40` | `Isolation_Forest` | 1 | **`0.7705 ± 0.0000`** | `0.1492 ± 0.0000` | `0.2500 ± 0.0000` | `0.9886 ± 0.0000` | `0.3360 ± 0.0000` | **`0.0574 ± 0.0000`** |
| `holdout_episodes_70_30` | `Rule_FATAL` | 1 | `0.5593 ± 0.0000` | `0.9692 ± 0.0000` | **`0.7093 ± 0.0000`** | `0.9898 ± 0.0000` | **`0.7322 ± 0.0000`** | `0.9901 ± 0.0000` |
| `holdout_episodes_70_30` | `Baseline_ZScore` | 1 | `0.2033 ± 0.0000` | `0.1678 ± 0.0000` | `0.1839 ± 0.0000` | `0.9809 ± 0.0000` | `0.1751 ± 0.0000` | `0.8525 ± 0.0000` |
| `holdout_episodes_70_30` | `Isolation_Forest` | 1 | **`0.7843 ± 0.0000`** | `0.1370 ± 0.0000` | `0.2332 ± 0.0000` | `0.9885 ± 0.0000` | `0.3249 ± 0.0000` | **`0.0488 ± 0.0000`** |
| `expanding_cv` | `Rule_FATAL` | 4 | **`0.6061 ± 0.0836`** | `0.9821 ± 0.0246` | **`0.7463 ± 0.0670`** | `0.9894 ± 0.0033` | **`0.7655 ± 0.0572`** | `1.0406 ± 0.3192` |
| `expanding_cv` | `Baseline_ZScore` | 4 | `0.1529 ± 0.1101` | `0.0902 ± 0.0979` | `0.0991 ± 0.0969` | `0.9801 ± 0.0077` | `0.1006 ± 0.0944` | `0.4935 ± 0.6145` |
| `expanding_cv` | `Isolation_Forest` | 4 | `0.5673 ± 0.1746` | `0.1079 ± 0.0733` | `0.1768 ± 0.1132` | `0.9842 ± 0.0071` | `0.2363 ± 0.1235` | **`0.1046 ± 0.0582`** |
| `rolling_cv` | `Rule_FATAL` | 4 | **`0.6061 ± 0.0836`** | `0.9821 ± 0.0246` | **`0.7463 ± 0.0670`** | `0.9895 ± 0.0033` | **`0.7655 ± 0.0572`** | `1.0394 ± 0.3185` |
| `rolling_cv` | `Baseline_ZScore` | 4 | `0.2133 ± 0.1090` | `0.1724 ± 0.1454` | `0.1768 ± 0.1416` | `0.9791 ± 0.0068` | `0.1737 ± 0.1362` | `0.6838 ± 0.5325` |
| `rolling_cv` | `Isolation_Forest` | 4 | `0.5465 ± 0.1990` | `0.1274 ± 0.1170` | `0.1963 ± 0.1667` | `0.9845 ± 0.0071` | `0.2459 ± 0.1694` | **`0.1126 ± 0.0633`** |

### 3.2. Ma trận nhầm lẫn chuẩn trên Holdout 80/20 (`12.357` cửa sổ Test, `155` bất thường)

| Detector | TP | FP | FN | TN | Precision | Recall | F1 | MCC | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Rule_FATAL` | 155 | 64 | 0 | 12.138 | 0.7078 | 1.0000 | 0.8289 | 0.8391 | 0.5245% |
| `Baseline_ZScore` | 30 | 50 | 125 | 12.152 | 0.3750 | 0.1935 | 0.2553 | 0.2629 | 0.4098% |
| `Isolation_Forest` | 38 | 8 | 117 | 12.194 | 0.8261 | 0.2452 | 0.3781 | 0.4468 | 0.0656% |

### 3.3. Nhận định tổng hợp về hiệu năng
1. **`Rule_FATAL` dẫn đầu về F1 & MCC trên 7/7 kịch bản** (`F1 = 0.7059–0.8289`, `MCC = 0.7298–0.8391`, `Recall = 0.9631–1.0000`). Kết quả này phản ánh đặc thù nhãn BGL gắn chặt với log mức `FATAL`/`FAILURE`; không suy rộng hiệu quả tương đương cho log sản xuất không gắn nhãn severity rõ ràng.
2. **`Isolation_Forest` vượt `Baseline_ZScore` trên 7/7 kịch bản về F1 và MCC**, đồng thời đạt **FPR thấp nhất trên 7/7 kịch bản** (`0.0488%–0.1126%`) và **Precision cao nhất ở cả 5 kịch bản Holdout** (`0.7705–0.8545`). Với ngưỡng bảo thủ `q = 0.99`, IF đánh đổi Recall thấp (`0.1079–0.2452`) để giữ cảnh báo giả ở mức rất thấp — phù hợp vai trò **tín hiệu bổ trợ độ tin cậy cao**, không thay thế trực tiếp tầng luật.
3. **`Baseline_ZScore` có F1 thấp nhất trên 7/7 kịch bản** (`0.0286–0.2553`), cho thấy chỉ theo dõi đột biến tổng lưu lượng `log1p(f_n_logs)` là chưa đủ khi bất thường nằm ở ngữ nghĩa/mức độ nghiêm trọng hoặc lưu lượng nhỏ.

---

## 4. Kiểm chứng Frozen Model Bundle trên Pipeline Vận hành (T8)

- **Lát cắt Test khóa:** `ts_epoch >= 1132683600` (`481.379` dòng log, `12.357` cửa sổ, khoảng cách thực tế với dòng Train sạch cuối `1132679173` là `4.650s ≥ 3.600s`).
- **Kết quả chạy `--strict-config` (offline, không ghi PG/Loki):**
  - Đọc & parse thành công `481.379 / 481.379` dòng (`0` quarantine), thời gian chạy **`53,06 giây`**.
  - Deduplication (`dedup_window_minutes = 15`): **`827` cảnh báo thô → `530` cảnh báo sau gộp** (giảm **`35,91%`**).
  - Kiểm định hợp đồng: **`530/530` Alert Schema PASS** và **`530/530` Evidence Schema PASS**.
- **Phân bố cảnh báo theo 5 detector trong pipeline & Đối chiếu Parity với T7 Holdout 80/20:**

| Detector | Cảnh báo trước dedup (T8) | Cảnh báo sau dedup (T8) | Đối chiếu số cửa sổ dương T7 vs T8 | Kết quả Parity |
|---|---:|---:|---:|---|
| `Rule_FATAL` | 219 | 142 | `219` vs `219` (`0` lệch) | **PASS** |
| `Baseline_ZScore` | 80 | 52 | `80` vs `80` (`0` lệch) | **PASS** |
| `Isolation_Forest` | 46 | 44 | `46` vs `46` (`0` lệch) | **PASS** |
| `Rule_NewTemplate` *(tầng vận hành)* | 469 | 281 | *(không nằm trong bộ 3 detector T7)* | N/A |
| `Rule_RareTemplate` *(tầng vận hành)* | 13 | 11 | *(không nằm trong bộ 3 detector T7)* | N/A |
| **Tổng cộng** | **827** | **530** | — | **3/3 PASS** |

---

## 5. Tổng hợp Phân tích Lỗi FP / FN Điển hình (T9)

Từ `504.126` lượt dự đoán T7, T9 trích xuất có chủ đích **30 trường hợp điển hình** (**5 FP + 5 FN** cho mỗi detector, trên **25 cửa sổ duy nhất**, truy vết `15.794` dòng log gốc đã parse và tái tính đủ 20 đặc trưng Bộ A — `30/30 PASS`):

### 5.1. Thống kê không gian lỗi & Nguyên nhân gốc rễ

| Detector | Tổng lượt FP (cửa sổ duy nhất) | Tổng lượt FN (cửa sổ duy nhất) | Mẫu chọn | Nguyên nhân FP điển hình | Nguyên nhân FN điển hình |
|---|---:|---:|---:|---|---|
| `Rule_FATAL` | 1.539 (379) | 54 (12) | 5 FP + 5 FN | Cửa sổ chứa log `FATAL` (ví dụ `ciod: Error loading ... Permission denied` ở component `APP`) nhưng ground truth BGL gắn nhãn `0` (khác biệt giữa severity luật và nhãn BGL). | Cửa sổ chỉ có log `FAILURE` (`MASABNORM`, `MONPOW`, `MONILL`, `MONNULL`, `MASNORM`) mà không có dòng `FATAL` nào nên luật `f_sev_FATAL > 0` không kích hoạt. |
| `Baseline_ZScore` | 1.014 (250) | 2.131 (598) | 5 FP + 5 FN | Đột biến lưu lượng log bình thường (`f_n_logs` từ `847` tới `5.120` dòng, phần lớn là `INFO` hoặc `FATAL` không gắn nhãn alert) vượt ngưỡng `score > 3`. | Sự cố thực (`KERNMC`, `KERNRTSP`, `KERNMNTF`, `APPSEV`, `MONPOW`) xảy ra với lưu lượng nhỏ/trung bình (`41`–`238` dòng) nên `score` chỉ đạt `1.19–2.26 ≤ 3`. |
| `Isolation_Forest` | 132 (47) | 2.086 (568) | 5 FP + 5 FN | Tổ hợp đặc trưng Bộ A hiếm gặp (ví dụ bùng phát `WARNING`/`SEVERE`/`ERROR` ở `DISCOVERY`/`HARDWARE` hoặc `FATAL` không gắn nhãn alert) khiến `score > threshold` dù `y_true = 0`. | `q = 0.99` bảo thủ; các cửa sổ có `1`–`175` dòng bất thường (`MONPOW`, `KERNMC`, `KERNMNTF`, `APPSEV`) vẫn cho `score` (`0.463–0.617`) thấp hơn ngưỡng fold (`~0.652–0.659`) và không vượt biên `q01–q99` từng đặc trưng đơn lẻ. |

### 5.2. Trường hợp điển hình cả 3 detector cùng bỏ sót (Shared FN)
- **Cửa sổ:** `epoch 1131402900` (`2005-11-07T22:35:00Z`), Episode `565`, kịch bản `holdout_episodes_70_30` fold 0 (`RF-FN-04`, `ZS-FN-01`, `IF-FN-01`).
- **Diễn biến:** `41` dòng log (`1` dòng `SEVERE`, `27` dòng `ERROR`, `13` dòng `FAILURE`, trong đó `1` dòng mang nhãn `MONPOW`, **0 dòng `FATAL`**).
- **Lý do cả 3 tầng cùng bỏ sót:**
  - `Rule_FATAL`: không có dòng `FATAL` (`f_sev_FATAL = 0`).
  - `Baseline_ZScore`: lưu lượng thấp (`41` dòng) → `score ≈ 1.1947 ≤ 3`.
  - `Isolation_Forest`: `score ≈ 0.6165` thấp hơn ngưỡng `q = 0.99` của fold.
- **Ý nghĩa kiến trúc:** Minh họa rõ giới hạn trên từng cửa sổ đơn lẻ của cả 3 phương pháp hiện tại và gợi mở hướng cải tiến cho giai đoạn sau giữa kỳ (bổ sung quy tắc/ngữ nghĩa `FAILURE`, baseline đa đặc trưng, và giải thích mức feature cho IF — **không** áp dụng ngược vào cấu hình đã đóng băng của T7–T9).

---

## 6. Tổng hợp Kiểm thử Độ bền Synthetic Fault Injection (T6)

- **Nguồn thực thi:** `scripts/generate_synthetic_faults.py` & `tests/test_synthetic_fault_injection.py` (dữ liệu tổng hợp 120 dòng, `seed = 42`, khớp hoàn toàn 12 cột chuẩn `LogRecord` và bảng `SEVERITY_MAP` của `src/parser/bgl_parse_v2.py`).
- **Kết quả tái chạy xác minh trên `main` (`ab927d7`):** **`13 passed in 1.91s`** (`EXIT_CODE = 0`).

| Nhóm kiểm thử (T6) | Số test | Nội dung đã xác minh | Kết quả |
|---|---:|---|---|
| **Khởi tạo & Khả năng tái lập** | 3 | Đúng 12 cột schema, `line_no` duy nhất, tái lập tuyệt đối với `seed = 42`, cả 4 kịch bản (`baseline`, `missing_logs`, `duplicate_logs`, `timestamp_shift`) giữ nguyên schema | **3/3 PASS** |
| **Tiêm lỗi `missing_logs`** | 2 | Xóa đúng 10 dòng trong khoảng 5 phút `[start, start+300)`, giữ nguyên các dòng ngoài khoảng, phản ánh chính xác khi gom cửa sổ 5 phút (`add_window_column`) | **2/2 PASS** |
| **Tiêm lỗi `duplicate_logs`** | 1 | Nhân bản chính xác 3 dòng chọn lọc (`+3` dòng trùng khớp đủ 12 cột) | **1/1 PASS** |
| **Tiêm lỗi `timestamp_shift`** | 1 | Dịch thời gian `+600s` đúng 3 dòng chọn lọc, cập nhật lại `ts_utc` chuẩn ISO-8601 `Z`, giữ nguyên các dòng còn lại | **1/1 PASS** |
| **Bắt lỗi tham số đầu vào (Negative tests)** | 3 | Phát `ValueError` khi khoảng missing ngược (`200 > 100`), `line_no` duplicate không tồn tại (`9999`), hoặc độ lệch thời gian `shift = 0` | **3/3 PASS** |
| **Đồng bộ ánh xạ `severity_norm` & CLI độc lập** | 3 | `SEVERITY_MAP` đồng nhất đối tượng với `bgl_parse_v2.SEVERITY_MAP` (`FAILURE=1`, `SEVERE/FATAL=2`, `ERROR=3`, `WARNING=4`, `INFO=6`); chạy CLI độc lập sinh file CSV thành công | **3/3 PASS** |

---

## 7. Minh bạch Phương pháp, Giới hạn Nghiên cứu & Lưu ý Q&A Giữa kỳ

1. **Lịch sử quan sát tập Test (H7 vs T7–T8):** Trước ngày đóng băng `25/12/2026`, tác vụ `H7` đã đánh giá cả 7 kịch bản trên tập Test khi quyết định giữ `score_quantile = 0.99`. Do đó, `T7`–`T8` trên tag `bgl-freeze-v1.0` đóng vai trò **kiểm chứng tái lập độc lập không chỉnh ngưỡng**, không diễn giải là lần đầu tiên tập Test BGL được quan sát.
2. **Mất cân bằng lớp & Đặc thù nhãn BGL:** BGL có tỷ lệ cửa sổ bất thường chỉ `1,70%` (`1.054 / 61.841`), vì vậy `Accuracy` chỉ mang tính tham khảo — ưu tiên `Precision`, `Recall`, `F1`, `MCC` và `FPR`. Nhãn BGL tương quan mạnh với `FATAL`/`FAILURE`, nên ưu thế của `Rule_FATAL` trên BGL không đồng nghĩa sẽ tương đương trên log VNPT NET thực tế.
3. **Tính độc lập giữa các kịch bản & Mẫu T9:** Các tập Test giữa 7 kịch bản có phần cửa sổ giao nhau (`504.126` dòng dự đoán không phải số cửa sổ độc lập). 30 ca ở T9 được lấy mẫu phân tầng có chủ đích để phân tích nguyên nhân gốc rễ, không phải mẫu ngẫu nhiên đại diện toàn bộ BGL.
4. **Ranh giới giai đoạn (Tuần 10–11 sau 31/12/2026):** Mở rộng đa nguồn **OpenSSH** (PR `#101`) và **TelecomTS / VNPT** (PR `#128`), hoàn thiện hiển thị Playbook Markdown trực tiếp trên Grafana P7, đóng gói Clean Install (`T10`), quay video demo (`T11`) và hoàn thiện báo cáo cuối kỳ (`T12`).

---

## 8. Danh mục Tài liệu & Bằng chứng Tham chiếu

- Hồ sơ đóng băng K17: [docs/bgl_freeze_manifest.md](../../docs/bgl_freeze_manifest.md)
- Kế hoạch kiểm thử K16: [docs/test_plan.md](../../docs/test_plan.md)
- Khung đánh giá Zero Data Leakage: [docs/evaluation_framework.md](../../docs/evaluation_framework.md)
- Báo cáo T7 (đánh giá độc lập 7 kịch bản): [t7_independent_evaluation.md](t7_independent_evaluation.md) • [t7_zero_leakage_manifest.json](t7_zero_leakage_manifest.json)
- Báo cáo T8 (so sánh & kiểm chứng Frozen Bundle): [t8_benchmark_comparison.md](t8_benchmark_comparison.md) • [t8_bundle_run_summary.json](t8_bundle_run_summary.json) • [t8_independent_audit.json](t8_independent_audit.json)
- Báo cáo T9 (phân tích 30 ca FP/FN): [t9_fp_fn_analysis.md](t9_fp_fn_analysis.md) • [t9_selected_cases.csv](t9_selected_cases.csv) • [t9_selection_manifest.json](t9_selection_manifest.json)
- Bảng số liệu chuẩn CSV: [evaluation_mean_std_summary.csv](evaluation_mean_std_summary.csv) • [evaluation_folds_raw.csv](evaluation_folds_raw.csv)
- Bộ kiểm thử T6: [tests/test_synthetic_fault_injection.py](../../tests/test_synthetic_fault_injection.py)

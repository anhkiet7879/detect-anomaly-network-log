# KẾ HOẠCH KIỂM THỬ & GIAO THỨC ĐÁNH GIÁ ĐỘC LẬP BGL (TEST PLAN)

**Mã Task:** K16 (P0) — Duyệt Test Plan cùng Duy Khang  
**Đề tài:** N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng (HKDN UTH – VNPT NET)  
**Người phụ trách:** Anh Kiệt (Leader & Architect) & Duy Khang (Independent Tester)  
**Phiên bản:** v1.0 (25/12/2026)  
**Trạng thái:** ✅ CHỐT cho mốc đóng băng `bgl-freeze-v1.0`

---

## 1. Mục tiêu & Nguyên tắc Kiểm thử Độc lập (Zero Data Leakage)

Tài liệu khóa phạm vi, phương pháp và tiêu chí nghiệm thu kiểm thử cho giai đoạn **Core BGL** trước buổi bảo vệ giữa kỳ (**31/12/2026**). Bốn bất biến bắt buộc cho mọi phép đánh giá:

1. **Bảo toàn trục thời gian:** Tuyệt đối không xáo trộn ngẫu nhiên (`shuffle=False`); Train luôn diễn ra trước Test.
2. **Khoảng đệm an toàn:** `buffer_gap_mins = 60` (tối thiểu 3.600 giây) giữa Train và Test để tránh cắt ngang cửa sổ 5 phút hoặc đợt sự cố.
3. **Train sạch & Reset State:** `clean_train_only = true`, `reset_state = true`, `random_seed = 42` theo [config/experiment.yaml](../config/experiment.yaml); Drain3 và mô hình được khởi tạo lại từ đầu ở mỗi fold và khóa từ điển khi chạy Test.
4. **Kỷ luật đóng băng:** Sau khi gắn Git tag `bgl-freeze-v1.0` và Duy Khang mở tập Test (`T7`), **cấm** mọi thành viên chỉnh ngưỡng hoặc tham số trong `config/*.yaml`, `config/drain3.ini` hay logic detector trong `src/`.

---

## 2. Phạm vi & Ma trận Các Lớp Kiểm thử

| Lớp | Mục tiêu | Công cụ / Bộ test | Điều kiện chạy |
|---|---|---|---|
| **1. Unit, Contract & Zero-Leakage** | Kiểm tra parser, Drain3, cửa sổ 5 phút, splitter, detector, Alert Engine, PlaybookLoader, bundle, pipeline, PG/Loki client, API (`40` file test) | `python -m pytest -q` | Máy cục bộ Python 3.11+ đã cài `requirements.txt` |
| **2. Integration Stack** | Kiểm tra API ↔ PostgreSQL, Python/SQL parity `alert_loki_bounds`, Grafana P6/P7/P8 provisioning & role chỉ đọc `p7_grafana` | `scripts/ci_smoke_test.py`, `tests/test_alert_links_sql_parity.py`, `tests/test_grafana_provisioning.py`, `tests/test_grafana_dedup.py`, `tests/test_p6_alert_overview.py` | CI GitHub Actions + stack Compose cô lập (`N310_TEST_PG_DSN`, `P6_OVERVIEW_TEST=1`, `P7_COMPOSE_TEST=1`, `P12_COMPOSE_TEST=1`) |
| **3. Synthetic Fault Injection (`T6`)** | Kiểm tra độ bền với dữ liệu bẩn: missing segment, duplicate logs, timestamp shift | `scripts/generate_synthetic_faults.py`, `tests/test_synthetic_fault_injection.py` | Python cục bộ (mặc định 120 dòng, `seed=42`) |
| **4. Đánh giá độc lập BGL (`T7`–`T9`)** | Đo khách quan `Rule_FATAL` vs `Baseline_ZScore` vs `Isolation_Forest` (`Mean ± Std`) trên toàn bộ BGL và kiểm chứng bundle đóng băng | `src/evaluation/runner.py`, `scripts/run_pipeline.py run --strict-config` | Chỉ Duy Khang chạy sau khi gắn tag `bgl-freeze-v1.0` |

---

## 3. Giao thức Bắt buộc cho `T7` – `T9` (Sau Tag `bgl-freeze-v1.0`)

### 3.1. Loại bỏ hướng MVP cũ
- Ba script MVP ban đầu ở thư mục gốc (`demo_train_visual.py`, `mvp_step2_windows.py`, `mvp_step3_models.py`) đã bị xóa khỏi nhánh chính (`TASK-DEBT-02`).
- **Không** sử dụng Draft **PR `#127`** (tập con cũ 6.191 cửa sổ, các mô hình có giám sát Logistic Regression / Random Forest) làm số liệu báo cáo giữa kỳ.
- Duy Khang đóng/hủy hướng MVP ở PR `#127` và tạo nhánh mới từ tag đóng băng `bgl-freeze-v1.0`.

### 3.2. Quy trình chạy `T7` (Đánh giá đa kịch bản trên 61.841 cửa sổ BGL)

> **Lịch sử sử dụng Test:** Trước ngày đóng băng 25/12/2026, H7 ([`reports/h7/`](../reports/h7/h7_summary.md)) đã đánh giá cả 7 kịch bản BGL này trên Test. H7 chỉ dùng tập validation tách từ cuối Train của từng fold để chọn siêu tham số. Theo quyết định ngày 15/12/2026, cấu hình đóng băng giữ `score_quantile=0.99`. `T7`–`T9` kiểm chứng độc lập khả năng tái lập kết quả của cả 3 detector (`Rule_FATAL`, `Baseline_ZScore`, `Isolation_Forest`) trên cấu hình đóng băng và phải nêu rõ việc H7 đã đánh giá trên Test trong báo cáo đánh giá cuối cùng.

Dữ liệu đầu vào chuẩn:
- `data/features/bgl_windows_A.parquet` (61.841 cửa sổ 5 phút, 20 cột đặc trưng Bộ A)
- `data/processed/bgl_episodes.csv` (730 đợt sự cố, gap 900 giây — **không** dùng `reports/bgl_episodes.csv` 300 giây)
- `config/experiment.yaml` (7 kịch bản: `holdout_80_20`, `holdout_75_25`, `holdout_70_30`, `holdout_60_40`, `holdout_episodes_70_30`, `expanding_cv`, `rolling_cv`)

Lệnh thực thi:
```powershell
git fetch --tags
git checkout -b feat/t7-bgl-frozen-evaluation bgl-freeze-v1.0
```

Trước khi chạy `runner.py`, nếu bạn đã clone dự án trên Windows trước khi `.gitattributes` quy định `eol=lf`, hãy chạy hai lệnh sau từ thư mục gốc để lấy lại 4 tệp cấu hình với ký tự xuống dòng LF. **Sao lưu mọi thay đổi cục bộ trước khi chạy** vì các lệnh này sẽ ghi đè chúng.

```powershell
Remove-Item config/detection.yaml, config/experiment.yaml, config/severity_rules.yaml, config/drain3.ini
git restore --source=bgl-freeze-v1.0 --worktree -- config/detection.yaml config/experiment.yaml config/severity_rules.yaml config/drain3.ini
```

Từ thư mục gốc của dự án, đối chiếu mã SHA-256 của cả 4 tệp cấu hình với [§1 của hồ sơ đóng băng](bgl_freeze_manifest.md). **Chỉ mở Official Test (`runner.py`) khi cả 4 mã đều khớp.**

```powershell
Get-FileHash -Algorithm SHA256 -Path config/detection.yaml, config/experiment.yaml, config/severity_rules.yaml, config/drain3.ini | Format-List Path, Hash
```

Sau khi xác minh đủ 4 mã SHA-256, chạy đánh giá đa kịch bản:

```powershell
python src/evaluation/runner.py --config config/experiment.yaml
```

### 3.3. Kiểm chứng bổ sung trên Frozen Model Bundle (`--strict-config`)

- `src/evaluation/runner.py` (§3.2) là **luồng đánh giá offline chính** của `T7`–`T9`. Luồng này chạy đủ 7 kịch bản Zero-Leakage trên `bgl_windows_A.parquet` và `bgl_episodes.csv`, huấn luyện lại từ đầu trên tập Train sạch của từng fold và xuất các bảng metric chuẩn (`TP/FP/FN/TN`, `Precision/Recall/F1/Accuracy/MCC`) cùng `baseline_predictions.csv`.
- `scripts/run_pipeline.py run` (§3.3) là **luồng suy luận vận hành đầu–cuối bổ sung** trên bundle đóng băng `models/bgl`, không huấn luyện lại mô hình. Trên lát cắt Test `ts_epoch >= 1132683600`, luồng này kiểm chứng bước preflight `--strict-config`, Drain3 ở trạng thái khóa, cả 3 tầng detector (gồm `Rule_NewTemplate` và `Rule_RareTemplate`), Alert Factory và Deduplication. Kết quả JSON dùng để đối chiếu cách các thành phần phối hợp trong thực tế và **không** thay thế bảng metric 7 kịch bản của `runner.py`.

`--strict-config` kiểm tra SHA-256 của **`config/detection.yaml`** và đối chiếu cấu hình với metadata của bundle (`rule_thresholds`, `dedup_window_minutes`, `window_duration_sec` tương ứng với `window_sec` trong bundle, `versions`). Cờ này không kiểm tra `config/experiment.yaml`, `config/severity_rules.yaml` hay `config/drain3.ini` (cả 4 tệp cấu hình phải được đối chiếu SHA-256 trước tại §3.2).

Đối chiếu luồng suy luận thực tế trên bundle đóng băng **`v_20261225T152524Z_1f4e093651a4`** (xem [bgl_freeze_manifest.md](bgl_freeze_manifest.md)):
- Khi chia `bgl_parsed.csv` theo thời gian với tỷ lệ 80/20, mốc chia là `1132680038`. Phạm vi `train_range_epoch = [1117838570, 1132679173]` phản ánh 3.753.146 dòng Train sạch, trong đó `1132679173` là thời điểm của dòng sạch cuối cùng.
- Sau khoảng đệm 60 phút, ngưỡng Test theo dòng là `1132680038 + 3600 = 1132683638`. Để lấy trọn cửa sổ Test 5 phút đầu tiên của `runner.py` (`holdout_80_20`), dùng **`ts_epoch >= 1132683600`**. Ngưỡng theo dòng sẽ bỏ mất 38 giây đầu cửa sổ này.

Từ thư mục gốc của dự án, tạo lát cắt Test đã khóa bằng cách đọc từng dòng CSV để giới hạn bộ nhớ trên máy có 8–16 GB RAM.

```powershell
@'
import csv
from pathlib import Path

data = Path("data/processed")
with (data / "bgl_parsed.csv").open(encoding="utf-8-sig", newline="") as src, \
     (data / "bgl_test_locked.csv").open("w", encoding="utf-8", newline="") as dst:
    rows = csv.reader(src)
    header = next(rows)
    ts = header.index("ts_epoch")
    out = csv.writer(dst)
    out.writerow(header)
    out.writerows(row for row in rows if int(row[ts]) >= 1132683600)
'@ | python -
```

`scripts/run_pipeline.py run` không có cờ `--dry-run`. Sau khi tạo lát cắt Test, chạy lệnh dưới đây với `--strict-config`. Khi bỏ cả `--write-pg` và `--push-loki`, pipeline chạy suy luận trong bộ nhớ và không ghi vào PostgreSQL hay Loki. Lệnh vẫn xuất tệp JSON qua `--out-alerts-json`. Ghi nhận số cảnh báo trước và sau khi gộp cùng số liệu theo detector (`n_raw_alerts`, `n_deduped_alerts`, `counts_by_detector`).

```powershell
python scripts/run_pipeline.py run --csv data/processed/bgl_test_locked.csv --bundle-dir models/bgl --strict-config --no-overlap-check --out-alerts-json reports/evaluation/t7_bundle_alerts.json
```

---

## 4. Đầu ra Bắt buộc & Tiêu chí Nghiệm thu `T7` – `T9`

1. **`reports/evaluation/evaluation_folds_raw.csv`**: đầy đủ cột `scenario, fold, detector, train_size, test_size, gap_size, TP, FP, FN, TN, Precision, Recall, F1, Accuracy, MCC`.
2. **`reports/evaluation/evaluation_mean_std_summary.csv`**: bảng tổng hợp `Mean ± Std` (`ddof=0`) cho cả 3 detector (`Rule_FATAL`, `Baseline_ZScore`, `Isolation_Forest`) qua đủ 7 kịch bản.
3. **`reports/evaluation/baseline_predictions.csv`**: xuất đủ dự đoán cho cả 3 detector (`Rule_FATAL`, `Baseline_ZScore`, `Isolation_Forest`) theo cấu hình `output.prediction_detectors` trong `config/experiment.yaml`.
4. **Phân tích lỗi FP/FN (`T9`):** trích xuất **tối đa 5 ví dụ FP** và **tối đa 5 ví dụ FN** điển hình theo từng nhóm detector (nếu số lỗi thực tế ít hơn 5 thì báo cáo toàn bộ số lỗi hiện có; tuyệt đối không điều chỉnh ngưỡng hoặc tạo thêm ví dụ để đủ 5). Khi diễn giải kết quả IF `q = 0.99`, nêu rõ đặc thù nhãn BGL gắn chặt với log FATAL/FAILURE.
5. **Báo cáo Synthetic Fault Injection (`T6`):** tổng hợp kết quả kiểm thử độ bền từ `tests/test_synthetic_fault_injection.py` (missing segment, duplicate logs, timestamp shift).
6. **Kiểm tra liêm chính sau đánh giá (bắt buộc):**
   ```powershell
   git diff bgl-freeze-v1.0 -- src/ config/
   ```
   Kết quả phải **rỗng hoàn toàn** (xác nhận không ai sửa code hay ngưỡng sau khi mở Test).

---

## 5. Phân công Phối hợp & Xác nhận Chốt K16

| Thành viên | Trách nhiệm trong K16 / T7–T9 | Trạng thái xác nhận |
|---|---|---|
| **Anh Kiệt** (Leader) | Duyệt Test Plan K16, gắn tag `bgl-freeze-v1.0` (K17), review liêm chính & tổng hợp bảng K18 | ☐ Đã xác nhận |
| **Duy Khang** (Tester) | Đóng hướng MVP ở PR `#127`, người duy nhất chạy T7–T8 trên tag đóng băng, xuất bảng & ví dụ FP/FN | ☐ Đã xác nhận |
| **Huy** (ML/Pipeline) | Phân tích tối đa 5 FP và tối đa 5 FN của Isolation Forest (T9) — **không** chỉnh `drain3.ini` / `score_quantile` | ☐ Đã xác nhận |
| **Phước** (Rule/DB/UI) | Phân tích tối đa 5 FP và tối đa 5 FN của Rule & Z-score (T9) — **không** chỉnh ngưỡng `rule` / `zscore` | ☐ Đã xác nhận |

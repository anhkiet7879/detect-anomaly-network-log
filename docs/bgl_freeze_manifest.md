# HỒ SƠ ĐÓNG BĂNG CẤU HÌNH BGL (BGL FREEZE MANIFEST)

**Mã Task:** K17 (P0) — Đóng băng cấu hình BGL trước khi mở tập Test độc lập  
**Đề tài:** N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng (HKDN UTH – VNPT NET)  
**Tag mục tiêu:** `bgl-freeze-v1.0`  
**Ngày đóng băng:** 25/12/2026  
**Nhánh nền:** `main` (nền `9a86386` + PR tiền đóng băng `chore/k15-k17-pre-freeze-docs-and-cleanup`; Commit SHA chính thức sẽ cố định ngay sau khi merge PR và gắn tag)

---

## 1. Mã băm SHA-256 của 4 Tệp Cấu hình Đóng băng

Mọi lần chạy đánh giá độc lập (`T7`–`T9`) và kiểm chứng pipeline (`run --strict-config`) phải khớp tuyệt đối 4 mã băm SHA-256 sau:

| Tệp cấu hình | Vai trò | SHA-256 |
|---|---|---|
| `config/detection.yaml` | Phiên bản detector, ngưỡng Rule/Z-score, Isolation Forest (`q=0.99`, `seed=42`), `window_duration_sec=300`, `dedup_window_minutes=15` | `09737c1d351f35aa0c400c394f82a0d6722ce7df71977f87b88928b990fa7047` |
| `config/experiment.yaml` | 7 kịch bản chia dữ liệu Zero-Leakage, `buffer_gap_mins=60`, `clean_train_only=true`, `reset_state=true`, `prediction_detectors` đủ 3 tầng | `629030e5989df85d22185dd9a9b70e4c12ad7d0d2d220013a8cb716e070902af` |
| `config/severity_rules.yaml` | Bảng ánh xạ mức độ nghiêm trọng LOW..CRITICAL và quy tắc leo thang | `b4f24c12088ba3ed945a82d5566111c90cadfd39153cfbf992f0670a795036b9` |
| `config/drain3.ini` | Tham số cây phân cụm Drain3 và 5 mẫu regex masking | `d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964` |

> **Lưu ý:** SHA-256 được tính trên byte gốc của tệp. `.gitattributes` cố định ký tự xuống dòng LF cho `config/*.yaml` và `config/drain3.ini` để cùng một nội dung có mã SHA-256 giống nhau khi checkout trên Windows, Linux và CI. Khi bật `--strict-config`, pipeline đối chiếu SHA-256 của `config/detection.yaml` với `detection_config_sha256` trong `bundle_manifest.json`.

---

## 2. Thông số Frozen Model Bundle (`v_20261225T152524Z_1f4e093651a4`)

Do `models/bgl/` được gitignore để tránh đưa file nhị phân lên Git, hồ sơ này lưu lại toàn bộ metadata và mã băm xác minh của bản bundle đóng băng đang được trỏ bởi `models/bgl/CURRENT`:

### 2.1. Metadata từ `bundle_manifest.json` & `manifest.json`

| Trường | Giá trị đã xác minh |
|---|---|
| `version_id` (`models/bgl/CURRENT`) | `v_20261225T152524Z_1f4e093651a4` |
| `bundle_version` | `bgl_bundle_v1.0` |
| `source` | `bgl` |
| `created_at` | `2026-12-25T15:25:24Z` |
| `window_sec` | `300` |
| `rare_max` | `10` |
| `dedup_window_minutes` | `15` |
| `rule_thresholds` | `fatal_min_count=1`, `new_template_min_lines=1`, `rare_template_burst_min=10`, `rare_template_train_max=10` |
| `detection_config_sha256` | `09737c1d351f35aa0c400c394f82a0d6722ce7df71977f87b88928b990fa7047` |
| `train_range_epoch` | `[1117838570, 1132679173]` (dòng) / `[1117838400.0, 1132679100.0]` (cửa sổ IF) |
| `n_train_lines` | `3753146` |
| `n_train_windows` | `49470` (tổng) / `11401` (không rỗng) / `38069` (rỗng bị bỏ qua khi fit IF) |
| `n_templates` | `189` (`n_empty_train=33951`, `full_search_strategy="fallback"`) |
| `versions` | `rule_v1.0`, `zscore_v1.0`, `if_bgl_v1.0`, `drain3_v1.0` |
| `IF threshold` | `0.6591664513618092` (`score_quantile=0.99`, `contamination=0.01`, `n_estimators=100`, `random_state=42`) |
| `sklearn_version` | `1.9.1` |

### 2.2. Mã băm SHA-256 của 6 tệp trong Bundle

| Tệp artifact | SHA-256 |
|---|---|
| `bundle_manifest.json` | `9eb06407e579c6ad663ca4f89d7daba69c58c64a679ca09f234307b6f0c6afc8` |
| `drain3.ini` | `d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964` |
| `drain3_state.bin` | `eb08dc4a03ef1ce4bf67f29bae9cac1f29db76832b99cdd2b504cffbf125a62b` |
| `isolation_forest.joblib` | `ad555804034232dc06d52d38d1199716fb2ce4b98fedb4c14135e912ee4211c0` |
| `manifest.json` | `0495e505051ee0a3f20adab3035f0fe10a0a70037462f4e071135cc397a346a5` |
| `zscore_baseline.json` | `31cfe6f039af1bf0a122c95d1ce4bf98d82de3d68fab96a4bc650da2dfbc75e3` |

### 2.3. Lệnh tái tạo & Xác minh `--strict-config`

Lệnh kiểm tra `--strict-config` bên dưới dùng `models/bgl`, thư mục dành riêng cho bundle đóng băng chính thức `v_20261225T152524Z_1f4e093651a4`.

- **Nhận bàn giao:** nhận trực tiếp bundle `v_20261225T152524Z_1f4e093651a4` từ Leader hoặc người phụ trách ML và đối chiếu đủ 6 mã SHA-256 với §2.2, kể cả mã của `isolation_forest.joblib`.
- **Tái tạo tại máy (`models/bgl_rebuild`):** dùng `fit-bundle` để ghi bundle vào thư mục này, rồi kiểm tra:
  - Đối chiếu SHA-256 của `zscore_baseline.json` với §2.2. Nếu môi trường giống hệt môi trường đóng băng, đối chiếu thêm SHA-256 của `drain3_state.bin`.
  - Đối chiếu với §2.1 các trường `threshold` (`0.6591664513618092`) và `n_train_windows` (11.401 cửa sổ không rỗng) trong `manifest.json`, cùng `n_train_windows` (49.470 cửa sổ tổng cộng), `n_templates` và `detection_config_sha256` trong `bundle_manifest.json`.
  - Không yêu cầu SHA-256 của `isolation_forest.joblib` khớp với §2.2 khi tái tạo. Hệ điều hành, nền tảng hoặc cách thư viện tuần tự hóa mô hình có thể làm thay đổi mã băm ngay cả khi `threshold` khớp chính xác.

```powershell
# Ghi bundle tái tạo vào models/bgl_rebuild để giữ nguyên models/bgl/CURRENT
python scripts/run_pipeline.py fit-bundle --input data/processed/bgl_parsed.csv --bundle-dir models/bgl_rebuild --train-ratio 0.8 --buffer-gap-mins 60

# Xác minh preflight --strict-config cho config/detection.yaml & metadata bundle (bỏ qua --write-pg/--push-loki nên không ghi DB/Loki; CLI không có cờ --dry-run)
python scripts/run_pipeline.py run --csv data/processed/bgl_first20.csv --max-lines 5000 --bundle-dir models/bgl --strict-config --no-overlap-check
```

---

## 3. Bằng chứng Kiểm thử & Kiểm toán tại Mốc Đóng băng

Kết quả đóng băng:
EXIT_CODE: 0
collected 921 items
888 passed, 33 skipped, 3 warnings in 44.17s

- **Kiểm toán độc lập:** **`PASS`** (`BLOCKING_BUG=0`, `REGRESSION=0`, `git status --short tests/` và `git diff HEAD -- tests/` đều rỗng).
- **33 ca skipped:** chỉ gồm các ca tích hợp yêu cầu hạ tầng cô lập riêng (`N310_TEST_PG_DSN`: 1, `P7_COMPOSE_TEST`: 20, `P12_COMPOSE_TEST`: 4, `P6_OVERVIEW_TEST`: 8); toàn bộ các test API (`tests/test_api_*.py`) đã chạy và **PASS**.

---

## 4. Phạm vi Đóng băng & Quản lý Pull Request Liên quan

- **Đã khóa trong `bgl-freeze-v1.0`:**
  - Pipeline BGL đầu–cuối (`#122`, `#124`, `#125`, `#130`), validation Z-score (`#129`), `POST /ingest` nền + HTTP 409 (`#131`), Docker Compose & Grafana provisioning (`#121`, `#123`).
  - Dọn nợ `TASK-DEBT-01` (hợp nhất `requirements.txt`, thêm SQL parity vào CI) & `TASK-DEBT-02` (xóa 3 script MVP cũ ở root).
  - `TASK-K15-01` (bật `Isolation_Forest` trong `output.prediction_detectors` của `config/experiment.yaml`).
  - Tài liệu đặc tả đồng bộ (`docs/system_analysis_and_design.md`, `docs/api_design.md`, `docs/evaluation_framework.md`, `docs/test_plan.md`, `README.md`).
- **Giữ chưa merge (chờ Tuần 10–11 sau bảo vệ giữa kỳ 31/12/2026):**
  - **PR `#101`** (`feat/p10-openssh-auth-failure` — OpenSSH).
  - **PR `#128`** (`feat/p11-telecomts-vnpt-dashboard` — TelecomTS / VNPT).
- **Hủy/chuyển hướng:**
  - **Draft PR `#127`** (`feat/t7-independent-test-evaluation` trên script MVP cũ) — Duy Khang tạo nhánh mới từ tag `bgl-freeze-v1.0` theo [test_plan.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md).

---

## 5. Xác nhận Khóa Cấu hình & Lệnh Gắn Tag (K17)

| Thành viên | Phạm vi khóa tham số | Xác nhận |
|---|---|---|
| **Anh Kiệt** (Leader) | `config/experiment.yaml`, `config/severity_rules.yaml`, Alert Engine & `bgl-freeze-v1.0` | ☐ Đã xác nhận |
| **Huy** (ML/Pipeline) | `config/drain3.ini`, mục `isolation_forest` trong `config/detection.yaml`, bundle `v_20261225T152524Z_1f4e093651a4` | ☐ Đã xác nhận |
| **Phước** (Rule/DB/UI) | Mục `rule` & `zscore` trong `config/detection.yaml`, `config/grafana/`, `docker-compose.yml` | ☐ Đã xác nhận |
| **Duy Khang** (Tester) | Đã nhận tag `bgl-freeze-v1.0` & bundle; cam kết chạy độc lập T7–T9 | ☐ Đã xác nhận |

Lệnh gắn tag (thực thi trên nhánh `main` sạch sau khi merge PR tiền đóng băng và CI xanh `4/4`):
```powershell
git switch main
git pull --ff-only origin main
git status --short
git tag -a bgl-freeze-v1.0 -m "Freeze BGL configuration, pipeline, and test protocol (K17 - 2026-12-25)"
git push origin bgl-freeze-v1.0
```

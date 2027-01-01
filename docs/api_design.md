# Thiết kế API FastAPI — H10/H11 (v1.0, 25/12/2026)

**Người phụ trách:** Huy (H10–H11) · **Liên quan:** `database/init.sql` (P5), `docs/alert_schema.md` (K3), `docs/evidence_schema.md` (K8, PR #87), `docs/loki_logql.md` (H9)
**Trạng thái:** Đã có đủ 6 endpoint. `/ingest` đã nối pipeline BGL (H10 bước 2, 24/12). H11 (chi tiết alert + feedback) xong 09/12.

## 1. Vai trò của API trong PoC

- Grafana (P6–P8) đọc **trực tiếp** PostgreSQL và Loki, không đi qua API.
- API phục vụ: (1) nạp file log mới và kích hoạt pipeline (`/ingest`); (2) truy vấn cảnh báo cho test tự động (Khang T5), script demo và người dùng không dùng Grafana; (3) nhận phản hồi của kỹ sư (`/feedback`).
- API **chỉ đọc/ghi dữ liệu của PoC** (Postgres, Loki, thư mục `data/`). Không gọi tới thiết bị hay hệ thống thật nào.

## 2. Danh sách endpoint

| # | Method & Path | Task | Mô tả ngắn |
|---|---|---|---|
| 1 | `GET /health` | H10 | Kiểm tra API sống, kết nối được Postgres/Loki chưa. |
| 2 | `POST /ingest` | H10 | Nhận file log, kiểm tra định dạng, tạo job chạy pipeline. Trả `202` + `job_id`. |
| 3 | `GET /ingest/{job_id}` | H10 | Trạng thái job: `QUEUED` / `RUNNING` / `DONE` / `FAILED` + thống kê. |
| 4 | `GET /alerts` | H10 | Danh sách cảnh báo có lọc + phân trang. |
| 5 | `GET /alerts/{alert_id}` | H11 | Chi tiết 1 cảnh báo + evidence + playbook + link LogQL. |
| 6 | `PATCH /alerts/{alert_id}/feedback` | H11 | Cập nhật `status`, `operator_label`, `operator_note`; tự gán `reviewed_at = NOW()` (hợp đồng K3 mục 8). |

Tiền tố phiên bản: chưa dùng `/v1` cho PoC (ghi lại nếu nhóm muốn).

## 3. `GET /alerts`

### Tham số lọc (query string, đều tùy chọn)

| Tham số | Kiểu | Ánh xạ cột | Ghi chú |
|---|---|---|---|
| `from`, `to` | ISO 8601 UTC (`2005-06-14T16:00:00Z`) | `ts_epoch` | Lọc trên `ts_epoch` (BIGINT, có index), **không** lọc trên `ts_utc` vì cột này là VARCHAR. `from` gồm, `to` không gồm. |
| `source` | str | `source` | `bgl`, sau này `openssh`, `telecomts`. |
| `severity` | lặp được (`?severity=HIGH&severity=CRITICAL`) | `severity` | Chỉ nhận `LOW/MEDIUM/HIGH/CRITICAL` (khớp CHECK trong init.sql). |
| `min_severity_score` | int 1–4 | `severity_score` | Thay thế gọn cho lọc severity. |
| `detector` | str | `detector` | |
| `alert_type` | str | `alert_type` | VD `RULE_FATAL_LOG`, `IF_MULTIVARIATE`. |
| `status` | lặp được | `status` | `OPEN/ACK/RESOLVED`. |
| `min_score` | float | `score` | Lưu ý: score các detector khác thang đo, chỉ có ý nghĩa khi lọc kèm `detector`. |
| `sort` | `ts_desc` (mặc định) / `ts_asc` / `severity_desc` | | Chỉ cho phép danh sách cố định (tránh SQL injection qua ORDER BY). |
| `limit`, `offset` | int | | `limit` mặc định 50, tối đa 500. |

### Phản hồi `200`

```json
{
  "total": 1234,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "alert_id": "...", "ts_epoch": 1118765100, "ts_utc": "2005-06-14T16:05:00Z",
      "source": "bgl", "detector": "Isolation_Forest", "alert_type": "IF_MULTIVARIATE",
      "severity": "HIGH", "severity_score": 3, "score": 0.892, "threshold": 0.634,
      "title": "...", "playbook_id": "PB-004", "status": "OPEN", "operator_label": null
    }
  ]
}
```

Danh sách **không** trả `evidence` (khối JSON lớn) — xem ở `GET /alerts/{id}`.
Tên detector hiện dùng: `Rule_FATAL`, `Baseline_ZScore`, `Isolation_Forest`.

## 4. H11 — chi tiết alert và phản hồi của kỹ sư

### 4.1. `GET /alerts/{alert_id}`

Trả đủ 16 trường K3 + 4 cột feedback (`status`, `operator_label`, `operator_note`, `reviewed_at`) + `created_at`, thêm 2 trường do API ghép:

- `playbook`: nội dung playbook theo `playbook_id`, lấy qua bộ nạp K9 (`src/alert/playbook_loader.py`). Bỏ `file_path` khỏi phản hồi. Trả `null` nếu `playbook_id` bị thiếu/không tìm thấy hoặc tệp playbook lỗi định dạng; alert vẫn được trả bình thường.
- `loki_query`: câu LogQL `{source="<source>"}` + `start` (gồm) / `end` (không gồm), dạng ISO UTC và epoch giây. Khoảng thời gian:
  - Cùng quy tắc với hàm SQL `public.alert_loki_bounds` mà dashboard P6/P7 dùng (`tests/test_alert_links_sql_parity.py` so khớp hai bên).
  - Đầu cửa sổ: `evidence.window.ts_epoch` nếu là giây nguyên hợp lệ, nếu không dùng `alerts.ts_epoch`. Nếu cả hai đều không hợp lệ nhưng dedup hợp lệ thì dùng khoảng dedup (giống `least`/`greatest` bỏ qua NULL bên SQL); không có cả ba thì `loki_query = null`.
  - Độ dài: `evidence.window.duration_sec` nếu là giây nguyên >= 1; thiếu, sai kiểu hoặc có phần thập phân (300.5) thì dùng 300 (không cắt phần thập phân).
  - Alert đã gộp (K7, `evidence.deduplication` có `first_ts_epoch <= last_ts_epoch`, đều là giây nguyên): `[min(đầu cửa sổ, first), max(đầu cửa sổ, last) + duration)`. Dedup sai kiểu/đảo thứ tự thì dùng một cửa sổ.
  - Cả `start_epoch` và `end_epoch` phải nằm trong `[-9223372036, 9223372036]` (nanosecond int64 của Loki, khoảng 1677–2262). Ngoài khoảng (ví dụ mốc năm 9999) thì `loki_query = null`, alert vẫn trả 200.
  - `source` phải khớp `^[A-Za-z0-9_-]{1,40}$`, nếu không thì `loki_query = null` (tránh chèn điều kiện vào LogQL).

Kỹ sư dán `logql` vào Grafana Explore, đặt khoảng thời gian **ở chế độ UTC** (xem bẫy lệch 7 tiếng trong `docs/loki_logql.md`). Với cửa sổ có hàng chục nghìn dòng, thêm bộ lọc như `severity="FATAL"` hoặc `|= "..."` để Grafana không cắt ở 1.000 dòng.

Mã lỗi: `404` không có alert; `422` `alert_id` dài hơn 64 ký tự; `503` Postgres không kết nối được.

```powershell
curl.exe -s http://127.0.0.1:8000/alerts/h10-demo-001
```

### 4.2. `PATCH /alerts/{alert_id}/feedback`

Body JSON, chỉ trường nào **gửi lên** mới được cập nhật; luôn gán `reviewed_at = CURRENT_TIMESTAMP`. Phản hồi là bản ghi sau khi sửa (cùng dạng 4.1).

| Trường | Giá trị | Ghi chú |
|---|---|---|
| `status` | `OPEN` / `ACK` / `RESOLVED` | Không được `null` (cột NOT NULL). |
| `operator_label` | `TRUE_POSITIVE` / `FALSE_POSITIVE` / `BENIGN` / `null` | `null` = xóa nhãn cũ. |
| `operator_note` | chuỗi ≤ 2.000 ký tự / `null` | |

- Body rỗng, trường lạ (ví dụ `score`, `evidence`), giá trị ngoài danh sách → `422`, không ghi gì vào DB.
- Tên cột lấy từ whitelist `FEEDBACK_COLUMNS`, giá trị qua tham số SQL. Lỗi giữa chừng thì rollback.
- Chưa ràng buộc nghiệp vụ (ví dụ `RESOLVED` phải có nhãn), chờ nhóm thống nhất.

```powershell
$body = @{ status = "RESOLVED"; operator_label = "FALSE_POSITIVE"; operator_note = "Bao tri dinh ky" } | ConvertTo-Json
Invoke-RestMethod -Method Patch -Uri http://127.0.0.1:8000/alerts/h10-demo-001/feedback -ContentType "application/json" -Body $body
```

Nhãn do kỹ sư xác nhận là dữ liệu để đo tỷ lệ báo nhầm thực tế và chỉnh ngưỡng trong `config/detection.yaml` về sau. API chỉ ghi nhận đánh giá, không tự đổi ngưỡng hay can thiệp hệ thống.

## 5. `POST /ingest`

### Yêu cầu
`multipart/form-data`: `file` (bắt buộc), `source` (bắt buộc, hiện chỉ nhận `bgl`), `push_to_loki` (bool, mặc định `true`).

### Kiểm tra trước khi nhận (trả lỗi ngay, không tạo job)

| Kiểm tra | Mã lỗi |
|---|---|
| Thiếu file / source không hỗ trợ | `422` |
| File vượt giới hạn (đề xuất 200 MB, cấu hình được) | `413` |
| File nhị phân (có byte NUL) | `400` — Latin-1 giải mã được mọi byte nên kiểm tra mã hóa không có tác dụng |
| File không có dòng log không rỗng | `400` |
| Parse thử N dòng đầu (đề xuất 1.000) bằng parser H1: tỷ lệ dòng vào quarantine > ngưỡng (đề xuất 20%) | `400`, kèm vài dòng lỗi mẫu |

### Phản hồi `202`
```json
{"job_id": "ing_20261204_102030_a1b2c3", "status": "QUEUED", "file_name": "bgl_new.log", "bytes": 1048576, "sample_lines": 1000, "sample_bad_lines": 0, "message": "Đã nhận file, pipeline chạy nền. Xem kết quả ở GET /ingest/{job_id}."}
```

Đang có job `QUEUED` hoặc `RUNNING` thì trả `409`, không lưu file.

### Kết quả job (`GET /ingest/{job_id}`)

Trạng thái đi theo `QUEUED → RUNNING → DONE / FAILED`. Ngoài thông tin lúc nhận file, job có thêm `started_at`, `finished_at`, `summary` (các trường của `PipelineRunSummary`) và `error`.

| Trường hợp | `status` | `summary` | `error` |
|---|---|---|---|
| Chạy xong | `DONE` | có | `null` |
| Trùng thời gian với dữ liệu đã nạp | `FAILED` | `null` | số cửa sổ và khoảng `[min, max]` bị trùng; chưa ghi gì |
| PostgreSQL đã commit nhưng Loki lỗi | `FAILED` | **có**, cho biết đã ghi bao nhiêu | nguyên nhân + số đã ghi |
| Không kết nối được PostgreSQL | `FAILED` | `null` | thông báo chung, chi tiết chỉ nằm trong log của API |
| Chưa có model bundle, lỗi khác | `FAILED` | `null` | nguyên nhân |

Khi PostgreSQL đã commit mà Loki lỗi, gửi lại file qua `/ingest` sẽ bị báo trùng thời gian. Gửi nốt phần Loki bằng CLI `--loki-skip-pushed <n_loki_pushed>` theo mục "Vận hành pipeline BGL theo lô" trong `docs/architecture.md`.

Hai file nối tiếp phải cắt đúng mốc 5 phút. Nếu cùng chạm một cửa sổ, file sau bị báo trùng dù không có dòng log nào lặp lại.

### Các bước pipeline của job (chạy nền, batch)
1. Lưu file vào `data/incoming/<job_id>/` (được gitignore).
2. Parse và chuẩn hóa (H1). Dùng `quarantine_path` riêng theo từng job vì `iter_parse_bgl` mở file ở chế độ `"w"` và ghi đè nội dung cũ.
3. Chuẩn bị dữ liệu Loki nếu bật `push_to_loki`, sau đó kiểm tra trùng thời gian trong PostgreSQL.
4. Gom cửa sổ 5 phút (H5), chạy các detector đã đóng băng (Rule/Z-score/IF), tạo cảnh báo qua `AlertFactory` và gộp theo sự cố (K7). Kiểm tra dữ liệu cửa sổ trước khi ghi.
5. Trong cùng một transaction, upsert `log_windows` theo `UNIQUE (source, window_start_utc)` và insert `alerts` với `ON CONFLICT (alert_id) DO NOTHING`.
6. Sau khi commit, nếu bật `push_to_loki`, gửi log theo thứ tự thời gian trong từng stream rồi flush (bẫy A, D trong `docs/loki_logql.md`).
7. Ghi thống kê vào job gồm số dòng đã đọc, dòng lỗi, dòng đã gửi Loki, số cửa sổ, số cảnh báo mới và thời gian từng bước.

## 6. Quyết định & giới hạn PoC (đề xuất)

- **Chạy nền bằng `BackgroundTasks` của FastAPI**, không dùng message broker/Celery: dữ liệu demo nhỏ, 1 người dùng.
- **Trạng thái job lưu trong bộ nhớ** (dict) — mất khi restart API. Nếu nhóm cần lưu bền, thêm bảng `ingest_jobs` vào `init.sql` (cần Phước đồng ý).
- **Một job tại một thời điểm**: job mới khi có job đang chạy → `409`.
- **Không có xác thực** (chạy local `127.0.0.1:8000`). Ghi rõ là giới hạn, không dùng ngoài lab.
- `AlertDeduplicator.deduplicate()` đặt lại trạng thái ở mỗi lô. Sự cố kéo dài qua hai file ingest độc lập tạo hai cảnh báo. Việc gộp xuyên job dành cho giai đoạn sau PoC.
- Khi vận hành bằng CLI, chỉ dùng `--on-overlap allow` để chạy lại toàn bộ lô với đúng file và dải cửa sổ cũ. Pipeline từ chối replay cắt dở cửa sổ làm lệch số đếm hoặc cắt ngang sự cố đã gộp. Khi chạy nối tiếp, đặt `--start-line` tại dòng đầu của cửa sổ kế tiếp theo biên 5 phút mặc định (bội số của `window_duration_sec`).
- Giờ luôn là UTC; API không tự đổi múi giờ.

## 7. Phụ thuộc và quyết định của nhóm (Kiệt chốt khi review PR #94, 09/12/2026)

1. **Mô hình đã fit cho bước 4:** lưu trong `models/bgl/` (file nặng không đưa lên Git, chỉ giữ metadata/manifest nhỏ).
   - Drain3 state: snapshot chuẩn của Drain3 (JSON/bytes), không pickle chéo phiên bản.
   - Baseline Z-Score (median/MAD): JSON.
   - Isolation Forest (+ scaler nếu có): `*.joblib` kèm `manifest.json` ghi `feature_names`, `window_sec`, `train_range`, `threshold`, `contamination`, phiên bản scikit-learn.
   - Từ 24/12 (PR #131), H10 bước 2 chạy đủ 3 tầng phát hiện (Rule, Baseline Z-score, Isolation Forest) qua `run_bgl_pipeline()` trên model bundle `models/bgl/`.
2. **Ghi `alerts` vào Postgres:** module dùng chung `src/storage/pg_alerts.py`, insert idempotent `ON CONFLICT (alert_id) DO NOTHING` (dựa trên `alert_id` UUIDv5 tất định từ `{dedup_key}:{first_ts_epoch}` để không ghi đè 4 cột feedback kỹ sư khi nạp lại), `evidence` dạng JSONB. `alert_id` chủ đích **không** chứa `detector_version` (phiên bản mô hình lưu ở `evidence.detector_detail.detector_version`) để tránh nhân đôi sự cố và mất feedback kỹ sư khi nâng cấp mô hình; nếu cần chạy lại cùng khoảng thời gian bằng mô hình hoặc ngưỡng mới ở môi trường PoC, cần xóa các bản ghi `alerts` cũ tương ứng trước khi nạp lại (có thể giữ các bản ghi đã có `reviewed_at IS NOT NULL`). Dùng cho cả `/ingest`, EvaluationRunner và script seed của Phước.
3. **File mới trùng thời gian với dữ liệu đã nạp:** `POST /ingest` vẫn trả `202`; job nền phát hiện trùng (`TimeOverlapError`) thì chuyển `FAILED`, trường `error` ghi khoảng `[overlap_min_epoch, overlap_max_epoch]`, không ghi gì vào PostgreSQL/Loki (chốt lại 24/12). `409` chỉ dùng khi đang có job khác chạy. Cờ `replace=true` để sau.
4. **Thư viện Postgres:** `psycopg[binary]` 3 + SQL thuần, không ORM.
5. **Docker (P9):** service `api` đã được tích hợp vào `docker-compose.yml` (profile `api`, mount `./models:/app/models:ro` và đặt `MODEL_BUNDLE_DIR=/app/models/bgl`).

**Kiểm thử:** các file `tests/test_api_*.py` và `tests/test_alert_query_builder.py` dùng `pytest.importorskip`, nên máy chưa cài đủ phụ thuộc API trong `requirements.txt` vẫn chạy được bộ test chung (các test API được báo `skipped`).

## 8. Cấu trúc thư mục dự kiến

```
src/service/
  main.py          # tạo app FastAPI, đăng ký router
  config.py        # đọc .env (POSTGRES_*, LOKI_URL, giới hạn upload)
  db.py            # kết nối Postgres
  repository.py    # SQL truy vấn alert, không dùng ORM
  schemas.py       # Pydantic model request/response
  jobs.py          # JobStore trong bộ nhớ
  routers/
    health.py
    alerts.py
    ingest.py
requirements.txt
tests/test_alert_query_builder.py
tests/test_alert_links.py
tests/test_api_alert_detail.py
tests/test_api_alerts.py
tests/test_api_health.py
tests/test_api_ingest.py
tests/test_api_ingest_pipeline.py
```

## 9. Trạng thái triển khai

| Endpoint | Trạng thái |
|---|---|
| `GET /health` | Khung H10 bước 1 (04/12) |
| `GET /alerts` | Khung H10 bước 1 (04/12), đọc PostgreSQL thật |
| `POST /ingest`, `GET /ingest/{job_id}` | H10 bước 2 (24/12): kiểm tra/lưu file rồi chạy `run_bgl_pipeline()` trong nền, ghi PostgreSQL và Loki |
| `GET /alerts/{alert_id}`, `PATCH /alerts/{alert_id}/feedback` | H11 (09/12): đọc/ghi PostgreSQL thật; tự động nạp playbook qua K9 (`PlaybookLoader`) |

Trạng thái job chỉ lưu trong bộ nhớ, nên chạy uvicorn với **1 worker**; khởi động lại API là mất danh sách job.

## 10. Cách chạy

```powershell
python -m pip install -r requirements.txt
python scripts/run_pipeline.py fit-bundle --input data/processed/bgl_first20.csv --bundle-dir models/bgl --max-lines 50000
python -m uvicorn src.service.main:app --host 127.0.0.1 --port 8000
```

Lệnh thứ hai tạo model bundle nhỏ để chạy thử, chỉ cần làm một lần. Bundle đặt ở nơi khác thì khai báo `MODEL_BUNDLE_DIR`. Không dùng `--reload` khi đang ingest vì API khởi động lại sẽ mất job.

Mở `http://127.0.0.1:8000/docs` để xem OpenAPI. API đọc biến môi trường thực trước, sau đó `.env` ở thư mục gốc repo, rồi dùng mặc định. Trên máy Huy, `.env` đặt `POSTGRES_PORT=5433` vì cổng 5432 đang được dùng. Không ghi các giá trị `.env` vào repo.

# Thiết kế API FastAPI — H10 (bản nháp v0.2, 04/12/2026)

**Người phụ trách:** Huy (H10–H11) · **Liên quan:** `database/init.sql` (P5), `docs/alert_schema.md` (K3), `docs/evidence_schema.md` (K8, PR #87), `docs/loki_logql.md` (H9)
**Trạng thái:** Đang triển khai khung H10. Bước 1 chỉ có health, danh sách alert, kiểm tra/lưu file ingest và tra trạng thái job; pipeline ingest chưa được nối.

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

## 4. `GET /alerts/{alert_id}` (H11 — chốt hình dạng trước)

Trả đủ 16 trường K3 + 4 cột feedback, cộng thêm:
- `playbook`: nội dung playbook theo `playbook_id` (nguồn: bộ nạp playbook K9, PR #88).
- `loki_query`: chuỗi LogQL + khoảng thời gian để mở log thô, VD `{source="bgl"}` trong `[ts_epoch, ts_epoch + duration_sec)`. Khớp nhãn H9 (`source`, `severity`, `component`).

`404` nếu không có `alert_id`.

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
{"job_id": "ing_20261204_102030_a1b2c3", "status": "QUEUED", "file_name": "bgl_new.log", "bytes": 1048576, "sample_lines": 1000, "sample_bad_lines": 0, "message": "Đã nhận file. Pipeline chưa nối (H10 bước 2, kế hoạch 07/12)."}
```

### Các bước pipeline của job (chạy nền, batch)
1. Lưu file vào `data/incoming/<job_id>/` (được gitignore).
2. Parse + chuẩn hóa (H1) → dòng lỗi vào file quarantine.
3. Đẩy Loki (H9) nếu `push_to_loki`. Đẩy theo thứ tự thời gian trong từng stream và flush cuối (bẫy A, D trong `docs/loki_logql.md`).
4. Gom cửa sổ 5 phút (H5) → upsert `log_windows` theo `UNIQUE (source, window_start_utc)`.
5. Chạy detector đã đóng băng (Rule/Z-score/IF) → `AlertFactory` → dedup (K7) → insert `alerts` (`ON CONFLICT (alert_id) DO NOTHING`).
6. Ghi thống kê vào job: số dòng đọc/lỗi/đẩy Loki, số cửa sổ, số alert mới, thời gian từng bước.

## 6. Quyết định & giới hạn PoC (đề xuất)

- **Chạy nền bằng `BackgroundTasks` của FastAPI**, không dùng message broker/Celery: dữ liệu demo nhỏ, 1 người dùng.
- **Trạng thái job lưu trong bộ nhớ** (dict) — mất khi restart API. Nếu nhóm cần lưu bền, thêm bảng `ingest_jobs` vào `init.sql` (cần Phước đồng ý).
- **Một job tại một thời điểm**: job mới khi có job đang chạy → `409`.
- **Không có xác thực** (chạy local `127.0.0.1:8000`). Ghi rõ là giới hạn, không dùng ngoài lab.
- Giờ luôn là UTC; API không tự đổi múi giờ.

## 7. Phụ thuộc và quyết định của nhóm (Kiệt chốt khi review PR #94, 09/12/2026)

1. **Mô hình đã fit cho bước 5:** lưu trong `models/bgl/` (file nặng không đưa lên Git, chỉ giữ metadata/manifest nhỏ).
   - Drain3 state: snapshot chuẩn của Drain3 (JSON/bytes), không pickle chéo phiên bản.
   - Baseline Z-Score (mean/std): JSON.
   - Isolation Forest (+ scaler nếu có): `*.joblib` kèm `manifest.json` ghi `feature_names`, `window_sec`, `train_range`, `threshold`, `contamination`, phiên bản scikit-learn.
   - Trước mốc đóng băng 25/12, H10 bước 2 chạy bước 1–4 + `Rule_FATAL`.
2. **Ghi `alerts` vào Postgres:** module dùng chung `src/storage/pg_alerts.py`, insert idempotent `ON CONFLICT (alert_id) DO NOTHING`, `evidence` dạng JSONB. Dùng cho cả `/ingest`, EvaluationRunner và script seed của Phước.
3. **File mới trùng thời gian với dữ liệu đã nạp:** từ chối job, trả `409` kèm khoảng `[min_ts, max_ts]` bị trùng. Cờ `replace=true` để sau.
4. **Thư viện Postgres:** `psycopg[binary]` 3 + SQL thuần, không ORM.
5. **Docker (P9):** chạy `uvicorn` trên máy; thêm service `api` vào `docker-compose.yml` ở mốc 23/12.

**Kiểm thử:** các file `tests/test_api_*.py` và `tests/test_alert_query_builder.py` dùng `pytest.importorskip`, nên máy chưa cài `requirements-api.txt` vẫn chạy được bộ test chung (các test API được báo `skipped`).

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
requirements-api.txt
tests/test_alert_query_builder.py
tests/test_api_alerts.py
tests/test_api_health.py
tests/test_api_ingest.py
```

## 9. Trạng thái triển khai

| Endpoint | Trạng thái |
|---|---|
| `GET /health` | Khung H10 bước 1 (04/12) |
| `GET /alerts` | Khung H10 bước 1 (04/12), đọc PostgreSQL thật |
| `POST /ingest`, `GET /ingest/{job_id}` | Khung H10 bước 1 (04/12), kiểm tra/lưu file; pipeline dự kiến nối ở H10 bước 2 (07/12) |
| `GET /alerts/{alert_id}`, `PATCH /alerts/{alert_id}/feedback` | H11 dự kiến 22/12 |

`POST /ingest` bước 1 chưa chạy pipeline và trạng thái job chỉ lưu trong bộ nhớ.

## 10. Cách chạy

```powershell
python -m pip install -r requirements-api.txt
python -m uvicorn src.service.main:app --host 127.0.0.1 --port 8000 --reload
```

Mở `http://127.0.0.1:8000/docs` để xem OpenAPI. API đọc biến môi trường thực trước, sau đó `.env` ở thư mục gốc repo, rồi dùng mặc định. Trên máy Huy, `.env` đặt `POSTGRES_PORT=5433` vì cổng 5432 đang được dùng. Không ghi các giá trị `.env` vào repo.

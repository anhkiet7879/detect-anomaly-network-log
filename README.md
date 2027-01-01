# HỌC KỲ DOANH NGHIỆP UTH – VNPT NET
## ĐỀ TÀI N3.10: PHÁT HIỆN BẤT THƯỜNG TRONG LOG VÀ DỮ LIỆU VẬN HÀNH MẠNG
**Định hướng kỹ thuật:** AIOps, Observability, Kiến trúc Microservices (Grafana + Loki + PostgreSQL + FastAPI trên Local Docker)

---

### Thành viên nhóm
| STT | Họ và tên | Vai trò | Mã Task |
|---|---|---|---|
| 1 | **Anh Kiệt** | Leader & System Architect | K1 – K21 |
| 2 | **Huy** |  (Parser, Drain3, ML, Loki, API) | H1 – H12 |
| 3 | **Phước** | (Rule, Z-score, DB, Grafana, Docker) | P1 – P12 |
| 4 | **Duy Khang** | Testing độc lập, Dataset giả lập & Báo cáo Word | T1 – T12 |

---

### Tài liệu chính thức N3.10

- [SRS — Đặc tả yêu cầu phần mềm](docs/srs.md)
- [SAD — Phân tích và thiết kế hệ thống](docs/system_analysis_and_design.md)
- [Test Plan — Kế hoạch kiểm thử tổng thể](docs/test_plan.md)
- [Giao thức đánh giá](docs/evaluation_framework.md) và [hồ sơ đóng băng](docs/bgl_freeze_manifest.md).
- Bản kỹ thuật tại mốc `bgl-freeze-v1.0`: [SAD](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/system_analysis_and_design.md) và [giao thức K16](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md).

---

### Cấu trúc thư mục dự án
```text
N3.10/
├── config/                  # Cấu hình YAML/INI, Grafana dashboards, Loki & severity rules
│   └── grafana/             # Dashboards & provisioning (P6, P7, P8)
├── data/                    # Dữ liệu mẫu, quarantine & đặc trưng cửa sổ
│   ├── features/            # bgl_windows_A.parquet
│   └── processed/           # bgl_episodes.csv, file quarantine
├── database/                # Script khởi tạo DB (init.sql, p7-grafana-role.sh)
├── docs/                    # Tài liệu đặc tả kỹ thuật, schema, kiến trúc & playbooks
│   └── playbooks/           # Playbook điều tra sự cố (PB-001..PB-004, template.md)
├── reports/                 # Báo cáo chất lượng dữ liệu, Drain3, Loki & kết quả thực nghiệm
├── scripts/                 # Các script tiện ích (kiểm tra dữ liệu, Loki, seed alerts, ...)
├── src/                     # Toàn bộ mã nguồn chính của hệ thống
│   ├── alert/               # Alert Factory, Deduplication, Evidence, PlaybookLoader, Severity
│   ├── evaluation/          # Khung chia tập dữ liệu Zero-Leakage, Evaluation & Runner
│   ├── features/            # Trích xuất đặc trưng cửa sổ thời gian (window_features.py)
│   ├── loki/                # Client kết nối & truy vấn Loki
│   ├── parser/              # Parser chuẩn hóa log sang Common Log Schema
│   ├── service/             # FastAPI backend & routers (alerts, health, ingest)
│   └── templates/           # Bộ trích xuất log template (Drain3)
├── tests/                   # Bộ kiểm thử tự động pytest
├── docker-compose*.yml      # Cấu hình Docker Compose cho hệ thống & Grafana/Loki/DB
├── requirements.txt         # Thư viện Python cho dự án
└── README.md
```

---

### Khởi động hệ thống chung (P5/P6/P7/P8)

Dùng Docker Compose V2. Với **project mới và volume rỗng**, sao chép `.env.example`
thành `.env` nếu chưa tồn tại, sửa các mật khẩu phát triển thành mật khẩu riêng
và bảo đảm `P7_GRAFANA_DB_PASSWORD` khác `POSTGRES_PASSWORD`. Không commit `.env`.

```powershell
docker compose config --quiet
docker compose up -d --wait
docker compose ps
```

Mở [Grafana](http://127.0.0.1:3000) (hoặc `GRAFANA_PORT` đã đặt), đăng nhập
một lần và chọn P6, P7 hoặc P8. Cả ba dashboard được provision tự động;
P6/P7 dùng chung PostgreSQL với role chỉ đọc `p7_grafana`, P8 dùng Loki
cùng datasource `vnpt-loki` với P7. Không có seed hoặc nạp dataset tự động.
Dữ liệu mới cần được nạp/xử lý qua pipeline tương ứng.

Ba dashboard JSON và cấu hình datasource được quản lý trong
[`config/grafana/`](config/grafana/). Xem [hướng dẫn provisioning P12](docs/p12-grafana-provisioning.md)
để biết UID, cách cập nhật và kiểm thử dashboard khi dùng volume mới hoặc hiện hữu.

Nếu cần thêm backend API, dùng `docker compose --profile api up -d --build --wait`.
API vẫn kết nối cùng PostgreSQL bằng tài khoản ứng dụng có quyền ghi.

**Cảnh báo nâng cấp volume có sẵn:** PostgreSQL chỉ chạy init hook khi
khởi tạo volume trống. Với project hiện hữu, trước khi áp dụng cấu hình mới,
xác minh project, mount, DB, mật khẩu đang dùng và backup dữ liệu. Giữ nguyên
tên project/volume và thông số kết nối. Nếu thiếu hàm `alert_loki_bounds`
hoặc role `p7_grafana`, thực hiện migration `database/init.sql` và hook
`database/p7-grafana-role.sh` có kiểm soát theo [hướng dẫn P7](docs/p7-week5.md)
trên đúng DB, sau đó kiểm tra quyền và datasource. Không xóa volume để chạy
lại init hook và không seed lại dữ liệu demo.

- Với volume PostgreSQL có trước P11, chạy thủ công `database/p11-metric-windows.sql`
  bằng DB owner sau khi kiểm tra role `p7_grafana`. `grafana-preflight` sẽ chặn
  Grafana khởi động nếu thiếu migration. Xem các bước chạy migration và preflight
  trong [hướng dẫn P11](docs/p11-metric-windows.md).

Các overlay `docker-compose.p6.yml`, `docker-compose.p7.yml` chỉ dành cho
kiểm thử cô lập; không dùng chúng cho triển khai chung.
Dừng mà giữ dữ liệu: `docker compose stop`. Khởi động lại: `docker compose up -d`.

---

### Cài đặt sạch & Chạy Pipeline BGL đầu–cuối (Windows)

1. **Tạo môi trường Python 3.11+ và cài phụ thuộc (1 file duy nhất):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
2. **Tạo `.env` và khởi động toàn bộ stack (PostgreSQL + Loki + Grafana + FastAPI):**
   Sao chép `.env.example` thành `.env`, đổi mật khẩu phát triển riêng (`P7_GRAFANA_DB_PASSWORD` phải khác `POSTGRES_PASSWORD`), sau đó chạy:
   ```powershell
   docker compose config --quiet
   docker compose --profile api config --quiet
   docker compose --profile api up -d --build --wait
   curl.exe -s http://127.0.0.1:8000/health
   ```
   Kỳ vọng trả `status: "ok"`, `postgres: true`, `loki: true`.
3. **Tạo model bundle BGL đóng băng (nếu chưa có `models/bgl/CURRENT`):**
   ```powershell
   # Huấn luyện chuẩn trên BGL đã parse (holdout 80/20 sạch, buffer gap 60 phút)
   python scripts/run_pipeline.py fit-bundle --input data/processed/bgl_parsed.csv --bundle-dir models/bgl --train-ratio 0.8 --buffer-gap-mins 60

   # Thử nhanh trên lát cắt nhỏ với bundle riêng để giữ nguyên models/bgl/CURRENT
   python scripts/run_pipeline.py fit-bundle --input data/processed/bgl_first20.csv --bundle-dir models/bgl_quick --max-lines 50000
   ```
4. **Chạy suy luận & nạp cảnh báo + log theo 1 trong 2 cách:**
   - **Cách A — CLI (`--strict-config` kiểm tra SHA-256 `config/detection.yaml` và metadata bundle):**
     ```powershell
     $LogFile = "data/raw/bgl/BGL/BGL.log"
     # Chạy thử 5.000 dòng đầu (không ghi DB/Loki để tránh báo trùng khoảng thời gian khi nạp đầy đủ sau đó)
     python scripts/run_pipeline.py run --log $LogFile --max-lines 5000 --bundle-dir models/bgl --strict-config --no-overlap-check

     # Nạp thật vào PostgreSQL & Loki (lưu ý BGL.log có ~4,7 triệu dòng gồm cả phần Test)
     python scripts/run_pipeline.py run --log $LogFile --bundle-dir models/bgl --strict-config --write-pg --push-loki --on-overlap error
     ```
   - **Cách B — FastAPI (`POST /ingest`):**
     Theo mặc định, `POST /ingest` gọi `run_bgl_pipeline()` với `strict_config=False` và dùng các ngưỡng đã đóng băng trong bundle, còn CLI với `--strict-config` kiểm tra thêm SHA-256 của `config/detection.yaml` và metadata của bundle trước khi suy luận.

     Mở [Swagger UI](http://127.0.0.1:8000/docs), gọi `POST /ingest` với `file`, `source=bgl`, `push_to_loki=true` (nhận HTTP `202` + `job_id`), rồi theo dõi `GET /ingest/{job_id}` cho tới `status: "DONE"`. File trùng khoảng thời gian đã nạp sẽ chuyển `FAILED` kèm `[overlap_min_epoch, overlap_max_epoch]`; khi có job khác đang chạy trả HTTP `409`.
5. **Kiểm tra trực quan trên Grafana & API phản hồi:**
   - Mở [P6 Tổng quan cảnh báo](http://127.0.0.1:3000/d/p6-sample-alerts), đặt dải thời gian **UTC** của dữ liệu BGL.
   - Bấm một `alert_id` để sang **P7 Chi tiết cảnh báo** (Evidence, Top features, `playbook_id`) → bấm **Mở log trong Loki Explore**.
   - Mở **P8 Khám phá log** và truy vấn `{source="bgl", severity="FATAL"}`.
   - Kiểm tra `GET /alerts`, `GET /alerts/{alert_id}` (kèm toàn văn Markdown Playbook) và `PATCH /alerts/{alert_id}/feedback` tại [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
6. **Chạy bộ kiểm thử:**
   `requirements.txt` không bao gồm `ruff`. Nếu muốn kiểm tra mã nguồn bằng Ruff, hãy cài bằng `python -m pip install ruff` trước khi chạy lệnh kiểm tra.
   ```powershell
   # Tùy chọn, nếu đã cài Ruff
   python -m ruff check src tests scripts
   python -m pytest -q
   ```

   **Lưu ý:** `src/evaluation/runner.py` mở tập Test đã khóa và ghi đè `reports/evaluation/*.csv`. Chỉ người đánh giá độc lập (Duy Khang) chạy lệnh này sau khi gắn tag `bgl-freeze-v1.0` theo [giao thức K16 tại mốc freeze](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md).

---

### Nguyên tắc Git & Phối hợp
1. Nhánh `main` là nhánh bảo vệ, chỉ merge qua **Pull Request (PR)** có ít nhất 1 thành viên review.
2. Không commit file dữ liệu nặng (> 50MB) lên repo. Dữ liệu thô tải cục bộ vào thư mục `data/raw/`.
3. Tuân thủ quy ước đặt tên nhánh:
   - `feat/<task-id>-<tên-ngắn-gọn>` (ví dụ: `feat/k1-data-splitter`)
   - `test/<task-id>-<tên-ngắn-gọn>` (ví dụ: `test/t4-leakage-pytest`)

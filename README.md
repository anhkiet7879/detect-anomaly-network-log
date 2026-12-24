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
├── requirements-api.txt     # Thư viện Python cho FastAPI service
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

### Nguyên tắc Git & Phối hợp
1. Nhánh `main` là nhánh bảo vệ, chỉ merge qua **Pull Request (PR)** có ít nhất 1 thành viên review.
2. Không commit file dữ liệu nặng (> 50MB) lên repo. Dữ liệu thô tải cục bộ vào thư mục `data/raw/`.
3. Tuân thủ quy ước đặt tên nhánh:
   - `feat/<task-id>-<tên-ngắn-gọn>` (ví dụ: `feat/k1-data-splitter`)
   - `test/<task-id>-<tên-ngắn-gọn>` (ví dụ: `test/t4-leakage-pytest`)

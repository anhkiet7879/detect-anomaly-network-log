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
│   └── grafana/             # Dashboards & provisioning (p6, p7)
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

### Nguyên tắc Git & Phối hợp
1. Nhánh `main` là nhánh bảo vệ, chỉ merge qua **Pull Request (PR)** có ít nhất 1 thành viên review.
2. Không commit file dữ liệu nặng (> 50MB) lên repo. Dữ liệu thô tải cục bộ vào thư mục `data/raw/`.
3. Tuân thủ quy ước đặt tên nhánh:
   - `feat/<task-id>-<tên-ngắn-gọn>` (ví dụ: `feat/k1-data-splitter`)
   - `test/<task-id>-<tên-ngắn-gọn>` (ví dụ: `test/t4-leakage-pytest`)

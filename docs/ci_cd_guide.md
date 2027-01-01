# Hướng dẫn CI/CD & Docker — Dự án N3.10

Tài liệu này mô tả quy trình **CI/CD trên GitHub Actions** và cách chạy/đóng gói **FastAPI Backend** cho nhóm 4 thành viên.

---

## 1. Kiến trúc Pipeline

- **CI (`.github/workflows/ci.yml`):** Tự động chạy trên mọi `pull_request` vào nhánh `main` (và được `cd.yml` gọi lại qua `workflow_call` khi `push` lên `main` hoặc tạo tag `v*.*.*`), gồm 4 job song song:
  1. `lint-and-config`: Kiểm tra lỗi cú pháp/biến chưa khai báo bằng `ruff` (cấu hình mức cân bằng trong `pyproject.toml`), kiểm tra YAML (`config/`, `.github/`), JSON (`config/grafana/dashboards/`), kiểm tra `docker compose config --format json` (khớp `POSTGRES_DB`, `POSTGRES_USER`, cổng host và profile `api` trên cả bản gốc, `p6`, `p7`), và chặn file tracked `.env` / `.env.*` (trừ `.env.example`) hoặc > 50 MB.
  2. `unit-tests`: Cài `requirements.txt` trên Python 3.11 và chạy toàn bộ bộ test `pytest`.
  3. `integration-postgres-smoke`: Dựng `postgres:16-alpine`, nạp `database/init.sql`, sau đó chạy `scripts/ci_smoke_test.py` kiểm tra `/health`, `GET /alerts`, `GET /alerts/{alert_id}` (kèm `evidence`, `loki_query`, `playbook`) và `PATCH /alerts/{alert_id}/feedback`.
  4. `docker-build-check`: Kiểm tra `Dockerfile` build thành công (không push), chạy smoke test stack chung và overlay `P6` (`127.0.0.1:28000`), `P7` (`127.0.0.1:38000`). Stack chung kiểm tra cả ba dashboard, hai datasource, quyền chỉ đọc và chạy hợp đồng provisioning P12 để đối chiếu JSON trong Git với API Grafana (`meta.provisioned=true`). Các biến thể API xác nhận `/health` có `postgres: true` và `GET /alerts` trả HTTP 200.

- **CD (`.github/workflows/cd.yml`):** Tự động chạy khi merge vào `main`, tạo tag `v*.*.*`, hoặc chạy tay (`workflow_dispatch`):
  1. `verify`: Gọi lại toàn bộ CI workflow để đảm bảo 100% gate xanh.
  2. `build-and-publish`: Build Docker image FastAPI, chạy thử container kiểm tra `/health`, rồi đẩy lên **GitHub Container Registry (GHCR)**:
     `ghcr.io/anhkiet7879/detect-anomaly-network-log`
     Các tag được sinh tự động: `main`, `latest` (khi merge `main`), `sha-<commit_ngắn>`, và `<version>` (khi đẩy tag `vX.Y.Z`).

- **Dependabot (`.github/dependabot.yml`):** Kiểm tra cập nhật phiên bản `github-actions` hằng tháng, gom chung một nhóm, tối đa 1 PR phiên bản mở cùng lúc (đã tắt version-update cho `pip` vì `requirements.txt` dùng dải phiên bản linh hoạt cho nhóm).

---

## 2. Kiểm tra trên máy trước khi tạo Pull Request

```bash
# 1. Chạy toàn bộ unit test
python -m pytest -v

# 2. Kiểm tra ruff (cần cài: pip install ruff)
python -m ruff check src tests scripts

# 3. Kiểm tra cấu hình Docker Compose (không ảnh hưởng P6/P7)
docker compose -f docker-compose.yml config -q
docker compose -f docker-compose.yml --profile api config -q
```

Để chạy cả stack gồm PostgreSQL + Loki + Grafana + FastAPI bằng Docker Compose:
```bash
docker compose --profile api up --build
```
Các lệnh chạy stack P6/P7 cũ (`docker compose -f docker-compose.yml -f docker-compose.p6.yml up`) vẫn giữ nguyên hành vi vì service `api` dùng `profiles: ["api"]`. Nếu bật thêm API cùng stack P6/P7 bằng `--profile api`, API sẽ tự trỏ đúng database (`vnpt_log_p6` trên `127.0.0.1:28000`, `vnpt_log_p7` trên `127.0.0.1:38000`).

---

## 3. Thao tác cấu hình một lần trên GitHub UI

Sau khi mở PR CI/CD để workflow `CI` chạy thành công lần đầu và merge PR vào `main`:

1. **Bật Branch Protection cho `main`** (`Settings` → `Branches` → `Add branch protection rule`):
   - Branch name pattern: `main`
   - Bật **Require a pull request before merging** (`Required approvals`: `1`).
   - Bật **Require status checks to pass before merging** → chọn 4 check bắt buộc:
     - `lint-and-config`
     - `unit-tests`
     - `integration-postgres-smoke`
     - `docker-build-check`
   - Không bật Allow force pushes / Allow deletions.
2. **Kiểm tra quyền GitHub Packages (GHCR):**
   - Trong `Settings` → `Actions` → `General`, đảm bảo Actions được bật (`cd.yml` đã khai báo `packages: write`).
   - Sau khi CD push image lần đầu, vào tab **Packages** của repo để giữ **Private** (cho thành viên repo) hoặc chuyển **Public** nếu cần demo nhanh không cần đăng nhập.

---

## 4. Lấy Image từ GHCR & Quy trình Rollback

### Pull và chạy bản mới nhất
```bash
docker pull ghcr.io/anhkiet7879/detect-anomaly-network-log:latest
docker run -d --name n310-api -p 127.0.0.1:8000:8000 \
  -v n310_incoming:/app/data/incoming \
  -e POSTGRES_HOST=host.docker.internal \
  -e POSTGRES_PASSWORD=vnpt_local \
  ghcr.io/anhkiet7879/detect-anomaly-network-log:latest
```
*(API hiện chưa bật xác thực nên chỉ bind `127.0.0.1`; nếu cần mở truy cập từ xa hãy đặt sau reverse proxy có xác thực. Named volume `n310_incoming` giữ lại file đã upload qua `/ingest` giữa các lần recreate/rollback. Nếu package ở chế độ Private, đăng nhập trước bằng `echo $GHCR_TOKEN | docker login ghcr.io -u <github-user> --password-stdin` với token có quyền `read:packages`.)*

### Rollback khi phát hiện lỗi runtime
Mỗi lần merge lên `main` đều gắn tag bất biến `sha-<commit_ngắn>` (ví dụ `sha-a1b2c3d`) hoặc tag phát hành `1.0.0`. Để quay lui tức thì:
```bash
docker stop n310-api && docker rm n310-api
docker pull ghcr.io/anhkiet7879/detect-anomaly-network-log:sha-<commit_cũ>
docker run -d --name n310-api -p 127.0.0.1:8000:8000 \
  -v n310_incoming:/app/data/incoming \
  -e POSTGRES_HOST=host.docker.internal \
  -e POSTGRES_PASSWORD=vnpt_local \
  ghcr.io/anhkiet7879/detect-anomaly-network-log:sha-<commit_cũ>
```

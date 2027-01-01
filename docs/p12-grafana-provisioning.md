# P12 — Grafana JSON provisioning

Issue #47. Grafana 11.5.2 đọc dashboard từ JSON trong Git khi khởi động Docker
Compose chung (P9). Không cần tạo dashboard thủ công trên giao diện.

## Dashboard và datasource

| Dashboard | UID | Panel | Datasource UID | Khoảng mặc định (UTC) |
| --- | --- | ---: | --- | --- |
| Tổng quan cảnh báo (P6) | `p6-sample-alerts` | 9 | `vnpt-postgres` | 24 giờ gần nhất |
| Chi tiết cảnh báo (P7) | `p7-alert-detail` | 4 | `vnpt-postgres` | 24 giờ gần nhất |
| Tìm kiếm log (P8) | `p8-log-exploration` | 1 | `vnpt-loki` | 1 giờ gần nhất |

Ba JSON tại [config/grafana/dashboards](../config/grafana/dashboards/) dùng
`schemaVersion: 40` và UID cố định để Grafana nhận diện dashboard giữa các lần
triển khai. Giữ các UID và panel ID khi chỉnh sửa vì các liên kết điều tra và
kiểm thử phụ thuộc vào chúng. Không lưu database ID do Grafana tự cấp, thông tin
xác thực hay URL theo máy phát triển trong JSON.

[datasources.yaml](../config/grafana/datasources.yaml) cấu hình PostgreSQL
(`postgres:5432`) và Loki (`http://loki:3100`) theo tên service trong mạng
Compose. PostgreSQL dùng role chỉ đọc `p7_grafana` và mật khẩu riêng được
truyền qua biến môi trường. [File provider](../config/grafana/provisioning/dashboards/)
của P6, P7, P8 dùng `type: file` và `allowUiUpdates: false`. Compose gắn
provider, datasource và từng JSON ở chế độ read-only vào Grafana.

## Cài đặt và truy cập

Với project mới, cài Docker Compose V2, đặt cấu hình từ `.env.example` theo
[README](../README.md#khởi-động-hệ-thống-chung-p5p6p7p8), chọn mật khẩu riêng
cho PostgreSQL, role Grafana và tài khoản quản trị. Từ thư mục repo chạy:

```powershell
docker compose config --quiet
docker compose up -d --wait
docker compose ps
```

Đăng nhập Grafana bằng tài khoản được cấu hình. Với cổng mặc định 3000, mở
[P6](http://127.0.0.1:3000/d/p6-sample-alerts),
[P7](http://127.0.0.1:3000/d/p7-alert-detail) hoặc
[P8](http://127.0.0.1:3000/d/p8-log-exploration). Nếu đặt `GRAFANA_PORT`
khác, dùng cổng đó. Một stack sạch có thể hiển thị dữ liệu rỗng cho tới khi
pipeline nạp log và cảnh báo.

P7 mở trực tiếp với khoảng 24 giờ gần nhất. Khi mở qua P6, liên kết
`/d/p7-alert-detail` mang `var-alert_id` và mốc `from`, `to` của cửa sổ
cảnh báo theo UTC. Vì vậy cảnh báo BGL lịch sử vẫn dùng được với phạm vi thời
gian tương ứng. Nếu mở P7 trực tiếp, nhập Alert ID và chọn phạm vi lịch sử
cần điều tra. Xem [P7](p7-week5.md) và [P8](p8-log-exploration.md) để sử dụng
Evidence, Playbook và LogQL.

## Cập nhật dashboard và volume hiện hữu

Sửa JSON trực tiếp trong Git, giữ datasource UID và các liên kết đang dùng.
Khi xuất JSON từ một Grafana đang chạy, loại bỏ database ID, dữ liệu phiên
triển khai và cấu hình phụ thuộc máy. Chạy kiểm thử trước khi cập nhật.
Xác minh tên project, volume và các biến kết nối đang dùng, rồi sao lưu dữ
liệu. Nếu volume PostgreSQL có từ trước P9, thực hiện migration có kiểm soát
theo [hướng dẫn P7](p7-week5.md) trước P11. Với volume đã tồn tại, giữ Grafana
cũ đang chạy và thực hiện [migration cùng preflight P11](p11-metric-windows.md#migration-và-quyền)
trên đúng project. Chỉ sau khi cả hai đạt mới chạy `docker compose up -d --wait`
để Grafana provision dashboard P6 mới theo UID. Nếu preflight thất bại, giữ
Grafana cũ và kiểm tra nguyên nhân. Dừng bằng `docker compose stop` để giữ volume.

Drilldown SQL dùng đường dẫn bắt đầu từ root (`/d/...` và `/explore`). Cấu
hình hiện tại dành cho Grafana ở root URL. Triển khai dưới reverse proxy
subpath cần điều chỉnh và nghiệm thu các liên kết cùng cấu hình Grafana.

## Kiểm thử provisioning

Chạy hợp đồng tĩnh và toàn bộ pytest sau khi cài `requirements.txt`.

```powershell
python -m pytest -q tests/test_grafana_provisioning.py
python -m pytest -q
```

Để nghiệm thu runtime, kiểm tra project, cổng và volume trống trước khi tạo
stack riêng. Ví dụ sử dụng project `n310-p12-acceptance`, PostgreSQL 56432,
Grafana 56300 và Loki 56410 (chọn cổng trống khác nếu hệ điều hành đã dành
riêng cổng). Đặt `POSTGRES_DB=vnpt_log_p12`, các biến mật khẩu riêng cho
stack thử nghiệm, rồi chạy:

```powershell
$env:POSTGRES_PORT = '56432'
$env:GRAFANA_PORT = '56300'
$env:LOKI_PORT = '56410'
$env:GRAFANA_ADMIN_USER = Read-Host 'Grafana admin user của stack nghiệm thu'
# Nhập mật khẩu của stack nghiệm thu vào biến env, không lưu trong Git.
$secret = Read-Host 'Grafana admin password' -AsSecureString
$env:GRAFANA_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new('', $secret).Password
docker compose -p n310-p12-acceptance up -d --wait
$env:P12_COMPOSE_TEST = '1'
$env:P12_TEST_GRAFANA_URL = 'http://127.0.0.1:56300'
python -m pytest -q tests/test_grafana_provisioning.py
docker compose -p n310-p12-acceptance restart
```

Chờ PostgreSQL, Loki và Grafana sẵn sàng rồi chạy lại kiểm thử hợp đồng.
Test xác nhận ba dashboard và hai datasource, trạng thái provisioned,
các trường JSON do Git quản lý (bỏ qua ID/version và trường tự sinh từ
Grafana), panel, biến, truy vấn và liên kết. Dùng fixture synthetic và các
bài test [P6](p6-week5.md), [P7](p7-week5.md) để xác nhận truy vấn SQL, LogQL,
drilldown, quyền role và bảo toàn dữ liệu sau restart. Trong CI,
`docker-build-check` tự chạy hợp đồng runtime trên stack chung.

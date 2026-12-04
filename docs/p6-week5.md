# P6 tuần 5 · Bảng cảnh báo mẫu

Dashboard đọc trực tiếp `public.alerts` qua datasource `vnpt-postgres`.
Bảng dùng UTC, giữ `alert_id` để P7 tra chi tiết theo khóa chính, và sắp xếp
theo `ts_epoch DESC, alert_id DESC` trước khi lấy tối đa 200 dòng.

## Chạy trong worktree P6

Chạy từ thư mục gốc bằng PowerShell, với Docker Engine đang hoạt động và
Docker Compose 2.24.4 trở lên để hỗ trợ `!override`.

```powershell
docker compose ls -a
Get-NetTCPConnection -State Listen -LocalPort 25432,23000,23100 -ErrorAction SilentlyContinue
$p6 = @('compose','--env-file','.env.example','-p','p6-test','-f','docker-compose.yml','-f','docker-compose.p6.yml')
docker @p6 config --quiet
docker @p6 up -d --wait
docker @p6 ps
```

Xác nhận các cổng chưa có listener trước khi tạo project. Stack dùng database
`vnpt_log_p6`, network `p6-test_default` và ba volume mang tiền tố
`p6-test_`. Host bindings là `127.0.0.1:25432` (PostgreSQL),
`127.0.0.1:23000` (Grafana) và `127.0.0.1:23100` (Loki).

Trong môi trường Python đang hoạt động tại worktree:

```powershell
python -m pip install numpy pandas pyyaml 'psycopg[binary]>=3,<4'
$env:POSTGRES_PASSWORD = Read-Host 'Mật khẩu PostgreSQL của stack P6' -MaskInput
python -m scripts.seed_p6_alerts
python -m scripts.seed_p6_alerts
```

Compose dùng tài khoản phát triển trong `.env.example` theo mặc định. Nhập
mật khẩu tương ứng với stack đã khởi động. Lệnh `Read-Host -MaskInput` dùng
PowerShell 7.2 trở lên. Nếu dùng tài khoản riêng, đặt cùng `POSTGRES_USER`
và `POSTGRES_PASSWORD` khi khởi động Compose và khi chạy seed.
Script yêu cầu mật khẩu từ môi trường, kết nối cố định đến
`127.0.0.1:25432/vnpt_log_p6` và kiểm tra tên database trên server trước
khi ghi.

Mở [dashboard P6](http://127.0.0.1:23000/d/p6-sample-alerts) và đăng nhập bằng
tài khoản Grafana của stack P6. Grafana đọc dashboard JSON từ file provider
khi khởi động.

## Dữ liệu và bộ lọc

Fixture tổng hợp gồm 240 cảnh báo, mỗi cặp `bgl` hoặc `openssh` và
`CRITICAL` hoặc `MEDIUM` có 60 dòng. Tên nguồn minh họa hợp đồng K3.
Các giá trị là dữ liệu mô phỏng, không phải kết quả thực nghiệm BGL.
Khoảng thời gian mẫu là 00:00 đến 09:55 UTC ngày 30/11/2026. AlertFactory
tạo và kiểm tra bản ghi, dùng ID xác định trước và đánh dấu nguồn fixture
trong `evidence.context`. Seed dùng một transaction, bind tham số PostgreSQL
và bỏ qua khóa chính đã tồn tại. Lần chạy thứ hai trên cùng volume ghi 0 dòng.

Hai biến query `source` và `severity` lấy giá trị từ PostgreSQL, hỗ trợ
chọn nhiều và để trống Custom all value. Grafana mở rộng All thành danh
sách giá trị của biến. Định dạng `:sqlstring` tạo SQL literals và nhân đôi
dấu nháy đơn trong giá trị. Các literal được đưa vào mảng `text[]` để so
sánh bằng `ANY`. Macro `$__unixEpochFilter(a.ts_epoch)` dùng epoch giây
từ time picker. Giữ range mặc định ngày 30/11/2026 để thấy fixture ngay.

## Kiểm tra lại

1. Xem `docker @p6 ps` và xác nhận PostgreSQL healthy. Kiểm tra dashboard và
   datasource qua `/api/dashboards/uid/p6-sample-alerts` và
   `/api/datasources/uid/vnpt-postgres` với phiên Grafana đã đăng nhập.
2. Mở Query Inspector. Đối chiếu thời gian, các cột và danh sách ID với
   `SELECT` trực tiếp trên `vnpt_log_p6`. Với cả hai biến là All, cần
   200 trong 240 dòng, ID đầu `p6-week5-240`, ID cuối `p6-week5-041`.
3. Chọn source `bgl` hoặc severity `CRITICAL` riêng, mỗi truy vấn phải
   có 120 dòng. Chọn cả hai source và severity `MEDIUM` phải có 120
   dòng. Chọn `openssh` và cả hai severity phải có 120 dòng. Chọn
   `openssh` và `CRITICAL` phải có 60 dòng. Một khoảng nằm ngoài
   30/11/2026 phải trả 0 dòng.
4. Chạy `docker @p6 restart`, chờ PostgreSQL healthy, mở lại dashboard
   và kiểm tra vẫn có 240 fixture trong database và 200 dòng ở bảng All.
5. Cài thêm thư viện kiểm thử bằng
   `python -m pip install pytest scikit-learn drain3 pyarrow`. Chạy
   `python -m pytest -q`, `git diff --check` và so sánh container,
   cổng, mạng và volume của các project cũ trước và sau.

P7 có thể thêm Data Link từ `alert_id` tới biến `var-alert_id` khi
dashboard chi tiết có UID chính thức.

## Kết quả nghiệm thu ngày 30/11/2026

- Docker Engine 29.9.3, Docker Compose 5.7.0 và Grafana 11.5.2.
  `config --quiet` qua, ba cổng bind loopback và PostgreSQL healthy.
- API Grafana trả `meta.provisioned=true` và datasource UID
  `vnpt-postgres`. Trình duyệt tải bảng từ URL dashboard mặc định.
- Seed ghi 240 dòng, lần chạy lại ghi 0. Truy vấn PostgreSQL xác nhận
  60 dòng cho mỗi cặp source/severity và toàn bộ evidence là JSONB object
  có dấu hiệu nhận diện fixture.
- Kiểm tra trước khi stage xác nhận seed từ chối database `postgres` của
  chính stack P6 trước lệnh INSERT. Chạy lại trên `vnpt_log_p6` giữ nguyên
  240 dòng, kể cả khi môi trường libpq chỉ định địa chỉ và database khác.
- Qua trình duyệt, All trả 200 dòng từ `p6-week5-240` đến `p6-week5-041`.
  Hai ca lọc đơn và hai ca chọn nhiều đều trả 120, ca kết hợp trả 60.
  Khoảng thời gian ngoài mẫu trả 0 và panel hiển thị `No data`.
  Các phản hồi được đối chiếu với PostgreSQL theo đủ cột và thứ tự.
- Giá trị source thử có dấu nháy đơn được Grafana gửi thành
  `ARRAY['p6 o''clock']::text[]` và khớp đúng một dòng. Bản ghi kiểm tra
  tạm thời đã được xóa, tổng fixture trở lại 240.
- Sau restart `p6-test`, database vẫn có 240 dòng, dashboard tiếp tục
  provision và All trả lại đúng 200 dòng. Năm container của
  `pr81-test` và `detect-anomaly-network-log` giữ nguyên ID, thời điểm
  khởi động, số lần restart, cổng, mount và mạng qua đối chiếu Docker.
- Pytest hoàn tất với 84 PASS, 0 FAIL, 0 SKIP. `git diff --check` và
  kiểm tra whitespace riêng cho năm file mới đều qua.

SQL lấy từ `executedQueryString` của Grafana khi mở dashboard mặc định
với All cho cả hai biến:

```sql
SELECT
    to_timestamp(a.ts_epoch) AS "time",
    a.source,
    a.severity,
    a.detector,
    a.alert_type,
    a.title,
    a.score,
    a.threshold,
    a.status,
    a.alert_id
FROM public.alerts AS a
WHERE a.ts_epoch >= 1795996800 AND a.ts_epoch <= 1796083200
  AND a.source = ANY (ARRAY['bgl','openssh']::text[])
  AND a.severity = ANY (ARRAY['CRITICAL','MEDIUM']::text[])
ORDER BY a.ts_epoch DESC, a.alert_id DESC
LIMIT 200;
```

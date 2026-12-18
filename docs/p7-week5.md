# P7 tuần 5 · Chi tiết cảnh báo

P7 tra cứu một cảnh báo theo khóa chính `alert_id` trên datasource `vnpt-postgres`. Dashboard hiển thị trạng thái xử lý, Evidence và mã Playbook. Mở dashboard P6 trong cùng Grafana, chọn một ID trong cột `alert_id`, rồi mở **Chi tiết cảnh báo**. Chọn ID ở P7 để mở **Mở log trong Loki Explore**. Hai link lấy nguồn và các mốc thời gian tuyệt đối từ bản ghi PostgreSQL.

P6 và P7 dùng hàm `public.alert_loki_bounds` trong `database/init.sql` để xác định khoảng thời gian cho drilldown, Loki Explore và annotation. Cửa sổ đại diện ưu tiên `evidence.window.ts_epoch` hợp lệ rồi mới dùng `alerts.ts_epoch`. Với mốc dedup hợp lệ, khoảng thời gian bao phủ cửa sổ đại diện và toàn bộ sự cố. Độ dài cửa sổ là số giây nguyên dương và dùng 300 giây khi giá trị thiếu hoặc không hợp lệ.

Loki 2.9.2 đọc cả `start` và `end` dạng nanosecond int64, nên mỗi mốc giây nguyên phải nằm trong `[-9223372036, 9223372036]`. Nếu khoảng đầy đủ vượt giới hạn, hàm trả hai mốc `NULL`. P6 vẫn mở P7 theo ID và P7 vẫn hiển thị thông tin cảnh báo cùng Evidence. Link Loki, timeline và annotation chỉ có khi khoảng truy vấn được hỗ trợ. Mốc URL tính bằng mili giây UTC. ID và payload Explore được mã hóa URL trong PostgreSQL. Grafana dùng cột URL ẩn của từng hàng làm đích Data Link.

## Chạy riêng p7-test

Từ worktree P7, kiểm tra Docker project, container, volume, network và listener (`docker compose ls -a`, `docker ps -a`, `docker volume ls`, `docker network ls`, `netstat -ano -p tcp`). Xác nhận cổng và tài nguyên của P7 còn trống trước lần khởi động đầu tiên. Kiểm tra `database/p7-grafana-role.sh` có line ending LF. Trên Windows, nếu editor hiển thị CRLF, đổi sang LF và lưu trước khi chạy Compose.

Compose dùng `.env.example` làm cấu hình phát triển. Trước khi khởi động, có thể đặt `POSTGRES_USER`, `POSTGRES_PASSWORD`, `GRAFANA_ADMIN_USER` và `GRAFANA_ADMIN_PASSWORD` trong môi trường PowerShell để ghi đè các giá trị đó. Luôn đặt thêm `P7_GRAFANA_DB_PASSWORD` riêng cho datasource Grafana, khác mật khẩu tài khoản khởi tạo PostgreSQL. Không lưu mật khẩu thật vào Git. Ví dụ nhập mật khẩu datasource bằng PowerShell 7.2 trở lên:

```powershell
$env:P7_GRAFANA_DB_PASSWORD = Read-Host 'P7 Grafana PostgreSQL password' -MaskInput
```

```powershell
$p7 = @('compose','--env-file','.env.example','-p','p7-test','-f','docker-compose.yml','-f','docker-compose.p7.yml')
docker @p7 config --quiet
docker @p7 up -d --wait
docker @p7 ps
```

PostgreSQL, Grafana và Loki bind lần lượt vào `127.0.0.1:35432`, `127.0.0.1:33000`, `127.0.0.1:33100`. Database là `vnpt_log_p7`, network là `p7-test_default` và các volume dùng tiền tố `p7-test_`. Role `p7_grafana` được cấp SELECT trên `public.alerts`. Hook khởi tạo PostgreSQL chạy tự động với volume mới. Với volume P7 đã tồn tại, hook không tự chạy lại. Để nâng cấp từ prototype dùng chung mật khẩu hoặc đổi mật khẩu datasource, giữ volume và chạy:

```powershell
docker @p7 up -d --wait --no-deps postgres
docker @p7 exec -T postgres sh /docker-entrypoint-initdb.d/02-p7-grafana-role.sh
docker @p7 up -d --wait --no-deps grafana
```

Với volume hiện có, chạy lại `init.sql` bằng tài khoản khởi tạo PostgreSQL để bổ sung hàm tính khoảng thời gian trước khi cập nhật hai dashboard.

```powershell
docker @p7 exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /docker-entrypoint-initdb.d/01-init.sql'
```

Khi stack test đã sẵn sàng và môi trường Python đã có `pytest`, `numpy`, `pandas`, `pyyaml` cùng các thư viện trong `requirements-api.txt`, đặt `POSTGRES_PASSWORD`, `P7_GRAFANA_DB_PASSWORD` và `GRAFANA_ADMIN_PASSWORD` theo cấu hình stack rồi chạy các bài kiểm thử P6/P7.

```powershell
$env:P7_COMPOSE_TEST = '1'
python -m pytest -q tests/test_grafana_dedup.py
```

Để kiểm tra Compose chung trên project nghiệm thu riêng, có thể đặt thêm
`P7_TEST_POSTGRES_PORT`, `P7_TEST_POSTGRES_DB`, `P7_TEST_GRAFANA_URL` và
`P7_TEST_LOKI_URL` theo cổng và database của project đó. Bộ test tạo alert
và log synthetic để kiểm tra P6, P7 và truy vấn P8. Chỉ chạy trên project
nghiệm thu đã xác minh, không chạy vào `bgl-real-demo`.

### Vấn đề phụ thuộc H11

Trong acceptance trên Windows, `GET /alerts/{id}` trả HTTP 500 với `first_ts_epoch = last_ts_epoch = 253402300499` và `window.duration_sec = 300` vì `datetime.fromtimestamp()` ném `OSError`. Với cùng Evidence, dashboard vẫn trả thông tin cảnh báo và bỏ link Loki vì khoảng năm 9999 vượt giới hạn timestamp nanosecond. Ca tái hiện HTTP 500 dành cho Huy xử lý trong H11.

Giữ mật khẩu tài khoản khởi tạo khớp với volume hiện có. Các thiết lập thông tin kết nối lấy từ môi trường Compose. Loki của P7 chấp nhận log synthetic có timestamp cố định trong quá khứ.

Cài `numpy pandas pyyaml 'psycopg[binary]>=3,<4'` trong môi trường Python. Đặt `POSTGRES_USER` và `POSTGRES_PASSWORD` theo tài khoản khởi tạo PostgreSQL của stack P7, sau đó chạy:

```powershell
python -m scripts.seed_p7_fixtures
```

Lần đầu tạo 240 fixture P6 và một alert P7; lần hai INSERT 0 dòng. Script xác nhận database trước INSERT, dùng khóa chính để bỏ qua ID trùng và gửi log vào Loki P7. Script yêu cầu Loki flush log lịch sử. Chờ Loki báo ready trước khi seed. Nếu truy vấn rỗng sau flush, đợi thêm một chu kỳ upload chỉ mục (khoảng một phút) và vài giây đồng bộ rồi thử lại. Đăng nhập bằng tài khoản Grafana đã cấu hình. Mở [P6 trong p7-test](http://127.0.0.1:33000/d/p6-sample-alerts) hoặc mở [P7](http://127.0.0.1:33000/d/p7-alert-detail) và nhập Alert ID. Dừng riêng P7 và giữ volume để tiếp tục nghiệm thu:

```powershell
docker @p7 stop
```

## Đối chiếu dữ liệu

```sql
SELECT current_database(), evidence #>> '{context,synthetic_fixture}' AS fixture,
       count(*) AS alerts
FROM public.alerts
GROUP BY 1, 2 ORDER BY 2;

SELECT alert_id, ts_epoch, source, playbook_id,
       evidence #>> '{window,duration_sec}' AS duration_sec,
       evidence #> '{detector_detail,top_features}' AS top_features
FROM public.alerts
WHERE alert_id = 'p7-week5-o''clock &1';
```

Fixture P7 bắt đầu lúc 10:00 và kết thúc lúc 10:07 UTC ngày 30/11/2026. Dùng ID trên để đối chiếu URL P6, vùng đánh dấu P7 và range Explore. Với datasource Loki, truy vấn:

```logql
{source="bgl"}
```

Kết quả kỳ vọng trong cửa sổ là `start`, `inside` và `last-second`. Log ở cuối cửa sổ thuộc biên loại trừ. Các log `before`, `end`, `after` và `different-source` nằm ngoài kết quả. Dùng alert `p6-week5-001` để kiểm tra cửa sổ không có log. Severity của alert giữ nguyên giá trị K3; fixture Loki dùng nhãn `source` và `fixture`.

Cả 241 alerts và bảy log trên đều là **synthetic**. Tên nguồn `bgl` chỉ dùng để minh họa. Dữ liệu BGL thực nghiệm cần alert xuất bởi detector cùng stream log trên thời gian sự kiện tương ứng. `total_alerts_gt` là nhãn đánh giá offline và được lược bỏ khỏi Evidence hiển thị.

P7 dựa trên P6 PR #90. K8 #87 quy định Evidence mở rộng, K9 #88 và K10 #89 quy định nội dung Playbook. P7 tuần 5 hiển thị mã Playbook có trong K3. Panel nội dung Markdown và feedback API thuộc đợt tích hợp sau.

## Nghiệm thu

Nghiệm thu ngày 01/12/2026 với Grafana 11.5.2 và Loki 2.9.2.

- **PASS — Compose và quyền đọc.** Cấu hình Compose hợp lệ, ba cổng loopback và volume riêng. Grafana API xác nhận provision cả hai dashboard. Datasource đăng nhập bằng `p7_grafana`, có quyền SELECT trên `public.alerts` và không có INSERT, UPDATE hoặc DELETE.
- **PASS — Fixture và P6.** PostgreSQL có 240 dòng P6 và một dòng P7, seed lại chèn 0 dòng. Grafana trả đúng 200 ID mới nhất theo thứ tự SQL. Bộ lọc kết hợp `openssh` và `CRITICAL` trả 60 dòng.
- **PASS — Chi tiết và Evidence.** Grafana khớp PostgreSQL với ID đã chọn, ID rỗng, ID không tồn tại và Playbook NULL. Evidence lược bỏ nhãn offline, Top features giữ thứ tự và bảng rỗng với alert P6 thiếu Top features. SQL dùng 300 giây cho duration thiếu, bằng 0 hoặc sai kiểu, và giữ 420 giây của fixture hợp lệ.
- **PASS — Trình duyệt và Annotation.** Edge xác nhận URL P6 giữ đúng dấu nháy, dấu cách và ký tự `&` trong ID. P7 gửi Annotation với hai mốc 10:00–10:07 UTC, tiêu đề và tags khớp SQL. Link Explore giải mã thành datasource `vnpt-loki`, truy vấn theo `bgl` và cùng cửa sổ tuyệt đối.
- **PASS — LogQL và Explore.** Truy vấn API và trình duyệt đều trả đúng ba dòng `start`, `inside`, `last-second`; loại biên cuối, log ngoài cửa sổ và nguồn khác. Alert P6 tại 00:00 UTC trả 0 log. Lượt đầu trả rỗng trước khi Loki flush và upload index; cấu hình cuối của P7 yêu cầu flush khi seed và rút ngắn chu kỳ đồng bộ index.
- **PASS — Hồi quy và cách ly.** Pytest 84/84. So sánh chín container hiện có theo ID, thời điểm khởi động, số lần restart, cổng, mount và network cho kết quả giống trước thử nghiệm.

Nghiệm thu dùng fixture synthetic. Chưa đánh giá tương quan alert với log BGL thực nghiệm.

### Final review trước commit

- **PASS — Tài khoản datasource.** Dùng mật khẩu riêng cho `p7_grafana`. Trên PostgreSQL mới chạy bằng tmpfs, init hook LF tạo role và SELECT thành công. Trên volume hiện có, chạy hook thủ công để cập nhật mật khẩu và giữ dữ liệu. Role không có SUPERUSER, CREATEDB, CREATEROLE, REPLICATION hay BYPASSRLS. INSERT, UPDATE, DELETE, TRUNCATE và CREATE TABLE trong `public` đều bị PostgreSQL từ chối. Các phép thử dùng transaction rollback.
- **PASS — SQL và URL.** Edge xác nhận `sqlstring` trả rỗng cho ID lạ có dấu nháy, khoảng trắng, `&`, `%` hoặc cú pháp giống SQL. URL từ hàng P6 không bị mã hóa hai lần. Đối chiếu SQL riêng cho ID chứa `%` và selector Loki có dấu nháy, dấu gạch chéo ngược. Sáu truy vấn dùng cùng quy tắc duration, qua mười ca gồm thiếu, NULL, 0, âm, số thập phân, chuỗi sai và vượt giới hạn.
- **PASS — Seed và restart.** Kết nối thử vào database `postgres` trên instance P7 bị từ chối trước INSERT. Xác nhận cổng Loki thuộc container `p7-test-loki-1`. Seed lại chèn 0 alert. Truy vấn quan sát đúng 7 log fixture cả trước và sau lần gửi lại, kể cả sau restart riêng P7. Script vẫn gửi lại payload và yêu cầu flush mỗi lần, nên số dòng truy vấn được không chứng minh storage chỉ ghi một lần.
- **PASS — Hồi quy.** Sau restart, PostgreSQL có 241 alert, P6 All trả đúng 200 dòng theo thứ tự SQL và bộ lọc kết hợp trả 60 dòng. P7 và Explore tiếp tục truy vấn đúng. Chín container ngoài P7 có cùng metadata trước và sau. Pytest ghi nhận 84 PASS, 0 FAIL, 0 SKIP.

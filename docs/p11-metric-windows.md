# P11 — KPI đa nguồn: nền tảng schema, tổng hợp và P6 (Issue #46)

Đây là giai đoạn độc lập của P11. Chưa tích hợp loader raw TelecomTS/VNPT
(H12), detector/dedup đa chuỗi (K20/K21), hay chạy dữ liệu VNPT. KPI là
measurement, không phải cảnh báo hoặc log. P6/P7/P8 giữ UID và datasource
cũ, P6 thêm bảng KPI theo cửa sổ. Không nạp dữ liệu synthetic vào stack demo.

## Hợp đồng đầu vào đề xuất để H12/K20 xác nhận

`MetricSample(source, series_key, ts_epoch_ms, metric_name, unit, value)`:
- `source`: tên nguồn ổn định, tối đa 20 ký tự; `series_key`: định danh chuỗi ổn định
  (tách thiết bị/chuỗi/thí nghiệm trùng thời gian, tối đa 512 ký tự).
- `ts_epoch_ms`: UTC epoch **mili giây nguyên**, không làm tròn sang giây;
  adapter phải giữ timestamp gốc trong dữ liệu raw. Cửa sổ 300 giây align UTC.
- `metric_name` và `unit`: dictionary đã duyệt; unit rỗng nghĩa là chưa có
  đơn vị xác nhận. Không tự đổi đơn vị. H12 chỉ chuyển các KPI số thuộc allowlist,
  không chuyển nhãn Jamming, scenario label hoặc ground truth vào feature.
- `value`: int/float hữu hạn biểu diễn được theo float64, hoặc None nếu thiếu.
  Không ép thiếu thành 0, không impute. Không suy ra bất thường từ thiếu dữ liệu.
- Chỉ truyền batch hoàn chỉnh cho từng (source, series, window, metric).
  Xử lý từng tập cửa sổ/chuỗi vừa bộ nhớ; có CLI preview CSV chuẩn hóa
  giới hạn số mẫu, chưa triển khai loader raw hay streaming production.
  Không có đủ metadata nguồn để tự phân biệt batch lần đầu là đầy đủ hay cắt dở.

`metric_windows` lưu aggregate (không phải raw): sample_count là số timestamp
duy nhất đã nhận cho từng KPI, valid_count là số giá trị hữu hạn không NULL.
Có min/max/sum, timestamp đầu/cuối và SHA-256 canonical của mẫu theo thứ tự
timestamp. Trung bình là sum/valid_count; nếu valid_count=0 thì NULL. Tỷ lệ
valid_count/sample_count chỉ đo độ hợp lệ trên mẫu nhận được, không chứng minh
sampling coverage. Hai chuỗi hoặc KPI khác nhau không được gộp chung. Số đo âm
vẫn hợp lệ nếu thuộc KPI đã duyệt.

Duplicate trong batch chỉ gộp nếu cùng timestamp, giá trị và đơn vị; nếu khác,
dừng. `persist_metric_windows(conn, windows)` dùng psycopg 3, tuple row,
READ COMMITTED; insert-only, khóa chính (source, series_key, window_start_epoch,
metric_name). Exact replay skip; khác fingerprint hoặc aggregate trên cùng key
là lỗi, rollback batch. Không cộng lặp, không ghi đè, không tự nối partial
window. Xử lý dữ liệu đến muộn/reconciliation cần contract và dữ liệu raw
đầy đủ trước khi phát triển; giữ nguyên hàng đã lưu.

Ví dụ đơn vị giả lập **chỉ trong test**, không phải kết quả TelecomTS/VNPT:

```python
from src.storage.metric_windows import MetricSample, aggregate_metric_windows

rows = aggregate_metric_windows([
    MetricSample("telecomts", "fixture-a", 1735689600000, "RSRP", "dBm", -90.0),
    MetricSample("telecomts", "fixture-a", 1735689600100, "RSRP", "dBm", None),
])
assert rows[0].sample_count == 2
assert rows[0].mean_value == -90.0
```

## Preview CSV chuẩn hóa (không ghi DB)

Chỉ dùng CSV từ adapter đã được xác nhận, hoặc fixture synthetic dưới đây.
Header và thứ tự cột phải đúng sáu trường, UTF-8 (chấp nhận BOM).
Epoch phải là số nguyên mili giây, ô value rỗng nghĩa là thiếu, không phải 0.
Số thập phân hợp lệ được chuyển sang float64; từ chối NaN, Infinity, số nguyên
không biểu diễn chính xác, overflow và underflow thành 0. Không tự sửa header,
timestamp, đơn vị, tên nguồn hoặc series. CSV lỗi bị từ chối toàn batch.

Ví dụ fixture synthetic, **không phải mẫu thật TelecomTS/VNPT** (lưu ngoài Git):

```csv
source,series_key,ts_epoch_ms,metric_name,unit,value
telecomts,fixture-a,1735689600000,RSRP,dBm,-90.5
telecomts,fixture-a,1735689600100,RSRP,dBm,
telecomts,fixture-a,1735689600200,RSRP,dBm,0
```

Từ thư mục repo:

```powershell
python -m scripts.p11_metric_preview --csv "$env:TEMP/p11-normalized-fixture.csv"
```

Kỳ vọng: input_samples=3, unique_samples=3, sample_count=3, valid_count=2,
mean_value=-45.25, window_start_epoch=1735689600. Mỗi hàng có fingerprint.
CLI không kết nối PostgreSQL/Grafana/Loki, chỉ xuất JSON sau khi validate toàn
batch. Mặc định tối đa 100.000 mẫu; nếu lớn hơn, dừng thay vì cắt âm thầm.
Chỉ chia file tại ranh giới cửa sổ đầy đủ cho từng series/KPI. CLI không có
tham số ghi DB; luồng ghi chính thức dùng aggregate_metric_windows +
persist_metric_windows sau khi contract adapter được duyệt.

## Migration và quyền

Với stack mới, Compose chạy `03-p11-metric-windows.sql` sau init schema và hook
role P7. Sau khi PostgreSQL sẵn sàng, `grafana-preflight` đăng nhập qua TCP bằng
`p7_grafana`, kiểm tra schema, quyền và SQL của dashboard P6 trong transaction
chỉ đọc. Compose chỉ khởi động Grafana khi preflight trả mã 0.

Với volume hiện có, entrypoint không chạy lại các file init. Giữ Grafana cũ
đang phục vụ trên cấu hình cũ. Xác minh project, DB, mount, schema và role. Tạo
backup có thể đọc và ghi lại checksum dữ liệu. Chạy migration thủ công bằng DB
owner trên PostgreSQL đang chạy. Sau đó chạy riêng preflight trên cùng project
trước khi dùng `up` để provision P6 mới. Khi migration hoặc preflight thất bại,
dừng nâng cấp và giữ Grafana cũ. Không chạy migration vào `bgl-real-demo`.

Ví dụ PowerShell, chỉ sau khi xác minh đúng project và thông tin DB của stack
nghiệm thu (cổng và env phải khớp bản đã kiểm kê):

```powershell
$compose = @('-p', 'n310-p12-acceptance')
# Dùng file Compose P11 và thêm đúng các -f overlay cùng env của project đã kiểm kê.
docker compose @compose ps
# Chỉ tiếp tục sau khi đối chiếu project/container/volume và xác minh backup.
Get-Content -Raw database/p11-metric-windows.sql |
    docker compose @compose exec -T postgres sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
if ($LASTEXITCODE -ne 0) { throw 'P11 migration failed' }
# Kiểm tra checksum trước khi provision. Lặp migration trong lượt nghiệm thu.
docker compose @compose run --rm --no-deps grafana-preflight
if ($LASTEXITCODE -ne 0) { throw 'P11 Grafana preflight failed' }
docker compose @compose up -d --wait
```

Role `p7_grafana` được SELECT metric_windows và chỉ cột source trong
log_windows để hỗ trợ lựa chọn nguồn. Migration kiểm tra danh sách cột, kiểu,
nullability, cột generated, khóa chính, các CHECK và unique index của
`metric_windows`. Cùng một validator trong migration và preflight từ chối
mọi khóa ngoại trên bảng này, kể cả `FOREIGN KEY NOT VALID`, vì khóa ngoại
chưa validate vẫn áp dụng cho dữ liệu ghi mới. Khi phát hiện schema lệch,
migration rollback, giữ nguyên bảng, ràng buộc và dữ liệu để kiểm tra thủ công.
Nếu cần quay lui sau provision, phục hồi JSON/Compose cũ và
giữ `metric_windows` cùng backup. Chỉ thu hồi grant hoặc xóa bảng khi có duyệt
và đã xuất dữ liệu. Dùng luồng Compose có dependency preflight để provision.

## Dashboard

Sau tích hợp, P6 có 9 panel, gồm tám panel cảnh báo và bảng KPI của P11.
P7 có 4 panel và P8 có 1 panel. Xem [cấu hình provisioning P6–P8](p12-grafana-provisioning.md).

P6: source lấy union từ alerts, log_windows và metric_windows, kể cả nguồn chưa
có alert. Tám panel cảnh báo giữ nguyên truy vấn và filter severity. Panel 9
là lịch sử KPI theo cửa sổ (tối đa 500 hàng), cùng filter UTC/source nhưng
không áp severity lên measurement. Không gom các đơn vị dị loại lên một trục.
P7 vẫn truy xuất BGL theo ID và bounds hiện có. KPI drilldown cần contract
Evidence series_key và detector K20, chưa tự join theo source. P8 vẫn LogQL
tự do; không biến KPI SQL thành dòng Loki. Không tạo source giả VNPT.

## Nghiệm thu

Chạy unit test:

```powershell
python -m pytest -q tests/test_p11_metric_windows.py tests/test_p11_metric_preview.py tests/test_grafana_provisioning.py tests/test_p6_alert_overview.py
```

Chỉ sau khi xác minh DB cô lập đã áp migration, cấu hình
`P11_COMPOSE_TEST=1`, đặt `P11_TEST_PG_DSN` là DSN owner và
`P7_GRAFANA_DB_PASSWORD` là mật khẩu role của stack nghiệm thu. Đặt `psql`
trong `PATH` để test chạy migration và preflight bằng đúng SQL được triển khai.
Test PostgreSQL dùng database tạm hoặc transaction rollback cho fixture.
Để chạy test Grafana API, bật thêm
`P11_GRAFANA_TEST=1` và đặt `P11_TEST_GRAFANA_URL` cùng project đã xác minh.
Export biến `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD` cho Python; Compose
đọc .env nhưng Python không tự đọc file đó. Không đặt DSN demo hoặc ghi mật
khẩu vào Git/log. CI dùng stack riêng, áp lại migration hai lần, chạy test SQL
và Grafana. Test API commit fixture ngắn hạn với hai source ngẫu nhiên, xóa
riêng hai source trong finally, và xác minh không còn hàng fixture; nếu tiến
trình bị kill phải kiểm kê và dọn đúng fixture trên DB nghiệm thu. Kiểm tra
dashboard panel 9, source/time/multi-source, null vs zero và không lọc KPI theo
severity; KPI cảnh báo không tăng khi chỉ có measurement. Test SQL kiểm replay
và phân quyền ngay trong transaction rollback.
Chạy regression suite và kiểm tra fresh init. Trên volume trước P11 có fixture,
xác nhận preflight thất bại trước migration và Grafana cũ giữ 8 panel. Sau hai
lượt migration, xác nhận preflight đạt, Grafana có 14 panel (P6=9, P7=4, P8=1)
và checksum dữ liệu cũ giữ nguyên sau restart. Test schema drift chạy trong
transaction rollback trên DB nghiệm thu cô lập.
Chưa đóng Issue #46 cho tới khi H12/K20/K21 xác nhận các hợp đồng cần thiết
và nghiệm thu phạm vi thật theo kế hoạch.


### Ranh giới nghiệm thu P11

| AC | Nền tảng độc lập | Nghiệm thu còn cần |
| --- | --- | --- |
| AC01–02 | CSV normalized, epoch ms, UTC 300s; unit test | Adapter/schema thật đã duyệt |
| AC03–04 | Aggregate/fingerprint, giữ series, missing/zero | Đối chiếu CSV hợp lệ thật với SQL/Grafana |
| AC05 | Reject conflict, insert-only, unit test fingerprint | Replay qua PostgreSQL thật |
| AC06–07 | SQL source union, panel 9, UID và datasource giữ nguyên | Grafana API/Chrome cùng stack |
| AC08 | Không join theo source một cách mù quáng | BLOCKED: H12/K20 evidence source/series/bounds |
| AC09 | DDL read-only role, có test SQL opt-in | PostgreSQL TCP/Grafana thật |
| AC10–11 | Có regression và CI dự kiến | Full pytest/Ruff/CI, migration cũ, restart và BGL E2E |
| AC12 | Không tạo dữ liệu VNPT giả | BLOCKED: data dictionary, quyền sử dụng, H12/K21 |

Kết quả fixture không phải kết quả chính thức trên TelecomTS/VNPT. Không coi
test mới là đã PASS runtime chỉ vì đã viết test.

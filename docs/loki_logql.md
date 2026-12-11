# Nạp và truy vấn log BGL trong Loki (H9)

## Khởi động Loki

Từ thư mục gốc dự án, chạy:

```powershell
docker compose up -d loki
Invoke-RestMethod http://127.0.0.1:3100/ready
```

Khi Loki đã chạy và chỉ cần nạp lại cấu hình:

```powershell
docker compose restart loki
```

Endpoint readiness cần trả về `ready`. Xem log khởi động bằng `docker compose logs loki --tail 50`.

`config/loki.yaml` đặt ngày bắt đầu schema là `2000-01-01` để Loki chấp nhận timestamp BGL 2005–2006. `reject_old_samples: false` cho phép nạp lại log lịch sử. Các giới hạn ingestion được tăng để phù hợp với các lô dữ liệu lớn; `split_queries_by_interval: 0` tắt việc chia truy vấn theo 30 phút (xem bẫy B bên dưới). Schema vẫn dùng boltdb-shipper, filesystem, v11 và chu kỳ index 24 giờ.

## Đẩy dữ liệu

Script đọc CSV theo khối, giữ nguyên chuỗi `NULL`, chỉ đọc các cột cần cho log và không nạp các cột nhãn `gt_*`:

```powershell
python scripts/push_bgl_to_loki.py --limit 10000
python scripts/push_bgl_to_loki.py
```

Mặc định đẩy các dòng `[0, 474.795)` (xấp xỉ 10% file), theo lô 5.000 dòng. Các tham số:

| Tham số | Ý nghĩa |
|---|---|
| `--input` | File CSV đã parse (mặc định `data/processed/bgl_parsed.csv`) |
| `--start N` | Bỏ qua N dòng dữ liệu đầu, dùng để đẩy nối tiếp (bẫy D) |
| `--limit M` | Chỉ số dòng kết thúc, không gồm dòng M; số dòng đẩy = `M - N` |
| `--batch-size` | Số dòng mỗi request push (mặc định 5.000) |
| `--url` | Địa chỉ Loki (mặc định `http://127.0.0.1:3100`) |
| `--no-flush` | Không gọi `POST /flush` sau khi đẩy (mặc định có gọi, bẫy A) |

Ví dụ đẩy 20% đầu (`bgl_first20`, 949.592 dòng) rồi nối tiếp thêm 50.000 dòng:

```powershell
python scripts/push_bgl_to_loki.py --limit 949592
python scripts/push_bgl_to_loki.py --start 949592 --limit 999592
```

Kết quả (dải dòng, số dòng, thời gian, tốc độ, có flush hay không) được ghi đè vào `reports/loki/h9_push_summary.txt` sau mỗi lần chạy; muốn giữ số liệu của một lần chạy thì sao chép file đó ra trước khi chạy tiếp.

Đối chiếu số lượng với Loki:

```powershell
python scripts/check_loki_counts.py
```

Lệnh hỗ trợ cùng `--input`, `--limit`, `--url`, ghi bảng so sánh số dòng pandas/Loki và thời gian truy vấn vào `reports/loki/h9_benchmark.txt`. Khoảng thời gian dài được chia thành các nửa khoảng `[left, right)` rời nhau, tối đa 7 ngày mỗi truy vấn; mỗi truy vấn là instant query tại `right - 0,5 s` với `d = right - left` (bẫy C).

## Thiết kế nhãn và nội dung log

Mỗi stream chỉ có ba label: `source`, `severity` (giá trị từ `severity_raw`) và `component`. Không dùng `node` làm label vì node có cardinality cao; thay vào đó node nằm trong JSON line để lọc sau `| json`. `line_no` cũng là dữ liệu của log line, không phải label. Nhãn đáp án `gt_alert_type` và `gt_is_alert` không được gửi lên Loki để tránh làm lộ ground-truth trong kho log quan sát.

Log line là JSON gọn với các khóa `line_no`, `node`, `component`, `severity`, `message`; timestamp Loki được tạo từ `ts_epoch` theo nanosecond. Không gửi `template_id` trong task này.

## Ví dụ LogQL

Chạy các truy vấn trong Grafana Explore với datasource Loki hoặc qua Loki HTTP API:

```logql
{source="bgl", severity="FATAL"}
```

```logql
{source="bgl", component="KERNEL"} |= "machine check"
```

```logql
{source="bgl"} | json | node="R02-M1-N0-C:J12-U11"
```

```logql
sum by (severity) (count_over_time({source="bgl"}[5m]))
```

```logql
sum by (component) (count_over_time({source="bgl"}[1h]))
```

Log BGL thật có `ts_epoch=1117961699`, node `R11-M0-NB-C:J07-U11`, severity `FATAL`, message `machine check interrupt`. Để xem ±5 phút quanh dòng đó, đặt time range của Explore từ `2005-06-05 08:49:59 UTC` đến `2005-06-05 08:59:59 UTC`, rồi dùng:

```logql
{source="bgl", severity="FATAL"} |= "machine check"
```

Các nhãn cho phép lọc stream trước; `| json` trích trường JSON để lọc `node` hoặc nội dung log. Timestamp lịch sử hiển thị đúng cần đặt time range rõ ràng trong Grafana.

Lưu ý: panel đếm theo cửa sổ (`count_over_time(...[5m])`) có thể lệch vài dòng so với pandas ở các dòng nằm đúng mốc cửa sổ (bẫy C). Khi cần số khớp tuyệt đối, dùng `scripts/check_loki_counts.py`.

## Bẫy khi nạp log lịch sử

BGL có timestamp năm 2005, cũ hơn rất nhiều so với thời điểm nạp. Loki được thiết kế cho log "đang chảy" nên với log lịch sử có bốn hành vi dễ gây hiểu nhầm. Cả bốn đều đo được khi kiểm tra H9 (01–02/12/2026, Loki 2.9.2, cấu hình single-binary trong `docker-compose.yml`).

**A. Phần cuối stream còn trong bộ nhớ không truy vấn được.**
Loki giữ log mới nhận trong ingester (bộ nhớ) một thời gian rồi mới ghi xuống store. Với khoảng thời gian cũ, querier chỉ đọc store, không hỏi ingester. Hiện tượng: sau khi đẩy 1.050.000 dòng, đếm thiếu đúng 512 dòng, là một khối liền nhau của stream `{component="APP", severity="FATAL"}` từ `line_no` 1.024.933. Đặt `querier.query_ingesters_within: 0` rồi restart không khắc phục được. Cách xử lý: gọi `POST /flush` để ép ingester ghi xuống store, sau đó đếm đủ ngay. `push_bgl_to_loki.py` mặc định gọi `LokiClient.flush()` ở cuối; `--no-flush` để tắt.

**B. `split_queries_by_interval` làm `count_over_time` bỏ sót dòng ở mốc chia.**
Mặc định frontend chia truy vấn theo 30 phút rồi cộng kết quả. Dòng có timestamp nằm đúng mốc chia bị cả hai mảnh loại ra: đo được 50/30.000 dòng có `(END - ts)` chia hết cho 1.800 s bị thiếu. Cách xử lý: `limits_config.split_queries_by_interval: 0`.

**C. Dòng nằm đúng biên của `[d]` bị loại.**
BGL có độ phân giải timestamp 1 giây và nhiều dòng trùng giây. Khi biên của range vector trùng đúng một giây có log, các dòng đó có thể không được đếm, hoặc bị đếm ở cả hai cửa sổ liền kề. Cách xử lý trong `check_loki_counts.py`: đặt mốc lệch nửa giây (truy vấn tại `right - 0,5`, `d = right - left`) để không dòng nào nằm đúng biên. `LokiClient.query_instant` nhận epoch dạng số thực.

**D. Stream từ chối log cũ hơn dòng mới nhất của nó quá khoảng 1 giờ.**
Mỗi stream chỉ nhận log không cũ hơn dòng mới nhất nó đã có quá khoảng 1 giờ (lỗi HTTP 400 `entry too far behind`), kể cả khi `reject_old_samples: false`. Sau khi restart, Loki khôi phục stream từ WAL nên việc đẩy lại từ dòng 0 bị từ chối. Cách xử lý: đẩy theo thứ tự thời gian và dùng `--start` để đẩy nối tiếp từ chỗ đã dừng. Muốn nạp lại từ đầu thì xóa riêng volume `loki_data`: `docker compose rm -sf loki`, tìm tên volume bằng `docker volume ls` (dạng `<tên-project>_loki_data`), rồi `docker volume rm <tên đó>` và `docker compose up -d loki`. Không dùng `docker compose down -v` vì lệnh đó xóa cả dữ liệu PostgreSQL và Grafana. Hệ quả cho H10 `POST /ingest`: file có log cũ hơn dữ liệu đang có trong cùng stream sẽ bị Loki từ chối, nên API cần báo lỗi rõ ràng thay vì im lặng.

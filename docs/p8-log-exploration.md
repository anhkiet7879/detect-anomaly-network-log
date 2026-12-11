# P8 · Tìm kiếm và khám phá log

Dashboard 3 đọc từ datasource `vnpt-loki`. Nhập truy vấn LogQL trả về dòng
log rồi nhấn Enter. Panel hiển thị tối đa 500 dòng mới nhất theo khoảng UTC
đã chọn. Mở một dòng để xem chi tiết và dùng **Explore** trong menu panel
để tiếp tục phân tích truy vấn.

## Chạy riêng để nghiệm thu

Từ thư mục gốc, chọn ba cổng loopback còn trống. Ví dụ PowerShell sau dùng
project `p8-test` với network và volume riêng. Nếu `p8-test` đã tồn tại,
kiểm tra đó là project dành cho lần nghiệm thu của bạn trước khi dùng lại.

```powershell
docker compose ls -a
Get-NetTCPConnection -State Listen -LocalPort 45432,43000,43100 -ErrorAction SilentlyContinue
$env:POSTGRES_PORT = '45432'
$env:GRAFANA_PORT = '43000'
$env:LOKI_PORT = '43100'
$p8 = @('compose', '--env-file', '.env.example', '-p', 'p8-test')
docker @p8 config --quiet
docker @p8 up -d --wait
Invoke-RestMethod http://127.0.0.1:43100/ready
```

Mở [Dashboard P8](http://127.0.0.1:43000/d/p8-log-exploration) và đăng nhập
bằng tài khoản Grafana của project. Khoảng mặc định là một giờ gần nhất.
Để kiểm tra BGL lịch sử, nạp CSV đã parse vào Loki của project P8 theo
[H9](loki_logql.md), dùng `--url http://127.0.0.1:43100`. Chọn khoảng UTC cùng
ngày sự kiện. Nếu dữ liệu vừa nạp chưa xuất hiện, kiểm tra Loki đã flush và
đồng bộ index theo hướng dẫn H9.

## Truy vấn và đối chiếu

```logql
{source="bgl"}
{source="bgl", severity="FATAL", component="KERNEL"} |= "machine check"
{source="bgl", severity="FATAL"} | json | node="R11-M0-NB-C:J07-U11"
```

- Với mẫu H9 có `ts_epoch=1117961699`, chọn **2005-06-05 08:49:59–08:59:59 UTC**
  và chạy truy vấn node ở trên. Xác nhận có dòng `machine check interrupt`.
- Trong Explore, dùng `vnpt-loki`, cùng LogQL và cùng hai mốc UTC. Đối chiếu
  timestamp, label và nội dung các dòng trả về. Thu hẹp khoảng thời gian nếu
  chạm giới hạn 500 dòng.
- Đổi sang một bộ lọc không khớp để kiểm tra trạng thái rỗng. Nhập LogQL sai
  cú pháp để kiểm tra Grafana hiện lỗi truy vấn, rồi khôi phục truy vấn hợp lệ.
- Nếu dùng overlay P7, thử P8 trên cùng Grafana với P6 và P7. Có thể dùng
  mốc **2026-11-30 10:00–10:07 UTC** và fixture trong [hướng dẫn P7](p7-week5.md)
  để kiểm tra lọc log synthetic.

`docker @p8 stop` dừng project thử và giữ dữ liệu để kiểm tra lại.

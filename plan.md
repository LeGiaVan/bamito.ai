# SportClip

Sản phẩm cho cụm sân **cầu lông** và **pickleball**: người chơi quét QR tại chỗ ngồi, xem lại **30 phút gần nhất** của đúng sân đó, cắt highlight, tải `.mp4`. Không app, không tài khoản người chơi, không thu tiền lẻ.

Chủ sân **không mua thêm máy**: tải `SportClip-Setup.exe` từ landing, cài ngầm trên PC quầy thu ngân. Agent kéo camera RTSP trong LAN, đẩy lên Cloud VPS. Clip và xem lại chạy trên cloud.

Chi tiết từng giai đoạn nằm trong thư mục [`plan/`](plan/).

---

## Đã chốt

| Hạng mục | Quyết định |
|---|---|
| Quyền xem | Ai quét QR của sân đó xem được **30 phút gần nhất**. Không khóa theo giờ đặt sân. |
| Doanh thu MVP | **B2B SaaS**: chủ sân trả phí tháng theo số sân. Người chơi xem/tải **miễn phí**. Không VietQR từng clip. |
| Cloud | **1 VPS chung** cho pilot và các sân đầu. Tách VPS khi quá tải. |
| Kết nối mép sân | Agent đẩy **SRT ra VPS**. Nhúng **Cloudflare Tunnel** để hỗ trợ từ xa vào Agent. |
| Code | `sportclip-demo/` **chỉ tham khảo UX/luồng QR**. Production viết lại. |
| Phần cứng sân | 0đ thêm. Dùng PC quầy + camera IP sẵn có. |
| Cắt clip | Concat `-c copy` rồi **burn logo** (re-encode). Đoạn 15–30s, lưu **Cloudflare R2**. Mốc < 2s của plan gốc **không còn** vì overlay. |
| Chạy Giai đoạn 1 | **Docker Compose trên máy local** trước. Đưa VPS sau khi luồng + cắt chạy ổn. |
| DB | **MongoDB** — rẻ, sửa nhanh. |

Còn vài mục kỹ thuật nhỏ, **không chặn Giai đoạn 1**, ghi ở [`plan/00-quyet-dinh.md`](plan/00-quyet-dinh.md). Chưa hỏi thì chưa khóa.

---

## Kiến trúc đang làm

```
Camera IP (LAN sân)
        │ RTSP/TCP
        ▼
PC quầy — SportClip Agent (Windows Service)
        │  mediamtx.exe (kéo cam, đẩy SRT)
        │  cloudflared.exe (tunnel hỗ trợ từ xa)
        │  heartbeat 30s
        │  SRT (outbound)
        ▼
Cloud VPS (đa tenant, 1 máy lúc đầu)
        │  MediaMTX  — nhận SRT, ra HLS low-latency (segment 2s)
        │  FastAPI   — ring buffer 30 phút / sân
        │  Worker    — cắt .mp4, watermark, đẩy R2
        ▼
Điện thoại người chơi  ← QR tĩnh /c/{court}
Dashboard chủ sân      ← sân, QR in, online/offline, thống kê clip, Setup Token
```

Luồng khách: quét QR → web mobile → tua buffer 30 phút của đúng sân → chọn 15–30s → nhận file `.mp4`.

---

## Năm giai đoạn

| # | Folder | Mục tiêu | Khi nào xong |
|---|---|---|---|
| 1 | [plan/01-streaming-cloud.md](plan/01-streaming-cloud.md) | Compose local: SRT → buffer 30 phút → clip 15s có logo | 3 luồng giả lập cắt được 15s, file có watermark |
| 2 | [plan/02-agent-setup-exe.md](plan/02-agent-setup-exe.md) | `SportClip-Setup.exe` zero-config trên PC quầy | Cài máy Windows 11 sạch, reboot vẫn đẩy luồng |
| 3 | [plan/03-web-b2c-b2b.md](plan/03-web-b2c-b2b.md) | Web quét QR + dashboard chủ sân + landing tải exe | Điện thoại tua −5 phút, cắt 20s, tải < 10s |
| 4 | [plan/04-pilot.md](plan/04-pilot.md) | 1 cụm sân thật, 30 ngày | Mất gói / Wi-Fi / cúp điện đã xử lý tại chỗ |
| 5 | [plan/05-thuong-mai.md](plan/05-thuong-mai.md) | Ký số, auto-update, hồ sơ bán sân tiếp | Uptime giờ mở cửa ≥ 98% ở sân pilot |

Làm **tuần tự**. Không nhảy giai đoạn. Giai đoạn 3 không bắt đầu khi Giai đoạn 1 chưa cắt được clip trên cloud.

---

## Không làm trong MVP

- Tài khoản người chơi, app native
- Khóa xem theo lịch đặt sân
- VietQR / thu phí từng clip
- AI tự cắt smash / rally
- Lưu cả buổi lên cloud (chỉ buffer 30 phút + clip khách chủ động cắt)
- Tích hợp app đặt sân bên ngoài
- VPS riêng per sân (chỉ khi quá tải, Giai đoạn 5)

`sportclip-demo/` giữ nguyên để đối chiếu UX. Không biến nó thành production.

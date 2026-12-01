# Quyết định — đã chốt / còn hỏi

Không tự khóa mục dưới đây. Hỏi trước, ghi vào bảng này, rồi mới đưa vào task.

## Đã chốt (2026-12-01)

| ID | Chủ đề | Quyết định | Ảnh hưởng |
|---|---|---|---|
| B1 | Quyền xem QR | Mở 30 phút gần nhất cho ai quét đúng sân. Không cần lịch đặt. | Giai đoạn 3: không có cổng “chưa tới giờ đặt”. Dashboard không bắt buộc module booking. |
| B2 | Doanh thu MVP | Chủ sân trả phí tháng theo số sân. Người chơi miễn phí. | Giai đoạn 3: **không** làm SePay/PayOS/VietQR. |
| T1 | Tenant cloud | 1 VPS chung → tách khi quá tải | Giai đoạn 1: `court_id` + `stream_token` trên 1 MediaMTX. |
| T2 | Mép sân → cloud | SRT outbound + Cloudflare Tunnel (nhúng `cloudflared.exe`) | Giai đoạn 2: embed 2 binary, tunnel phục vụ hỗ trợ từ xa. |
| T3 | Codebase | Demo chỉ tham khảo. Production viết lại. | Không evolve `sportclip-demo/`. |
| T4 | Chỗ chạy GĐ1 | Docker Compose **local** trước, VPS sau khi cắt clip ổn. | Không mua/SSH VPS lúc này. |
| T6 | DB | **MongoDB**. | Court, stream_token, metadata clip. |
| T10 | Watermark file | **Burn logo vào .mp4** (re-encode). | Bỏ SLA cắt < 2s. Logo GĐ1 dùng file placeholder. |
| T8 | Bộ cài Windows | **Một file `SportClip-Setup.exe`**. Lần đầu mở UI ghép camera, rồi tự extract vào `ProgramData` và cài Windows Service. Không Inno/WiX. | Chủ sân tải 1 file. Nhúng thêm `ffmpeg.exe` vì MediaMTX không tự đẩy SRT. |
| T9 | Cảnh báo mất luồng | **Telegram Bot**. | Chat ID `6218733077` (@bamitoai_bot). |
| T7 | Frontend GĐ3 | HTML + `hls.js` do FastAPI serve. Không Next/SPA. | Ít stack, đủ mobile. |
| B4 | Thương hiệu | **SportClip** trên landing/player; venue **Bamito Club**. | |
| T14 | Auth chủ sân GĐ3 | Mật khẩu cookie (`ADMIN_PASSWORD`). Chưa OAuth. | |

## Chưa chốt — hỏi khi đụng tới

Các mục này **không chặn Giai đoạn 1**. Khi bắt đầu giai đoạn liên quan, dừng lại hỏi.

| ID | Chủ đề | Giai đoạn | Gợi ý đang để trống |
|---|---|---|---|
| T5 | Domain / TLS | 4 | QR local `http://<LAN>:8080/c/...`. HTTPS khi lên VPS. |
| T11 | Nhà VPS + region | 1→4 | Hỏi khi rời local lên máy thật. |
| T12 | Logo sân thật | 3–4 | GĐ1 dùng PNG placeholder. Upload per sân hỏi khi làm dashboard. |
| B3 | Giá gói tháng / số sân | 5 | Không cần để code Giai đoạn 1–4. |

## Tham khảo từ demo — không phải spec production

`sportclip-demo/` có: trang player `/c/{slug}`, admin mật khẩu, in QR, HLS `hls.js`, cắt concat `-c copy`.

Được lấy:

- QR tĩnh theo sân
- Player mobile không app
- Cắt nhanh không re-encode

Không lấy:

- Khóa theo booking / PlaySession
- Ring buffer local trên đĩa máy demo
- HLS trực tiếp cổng 8888 LAN
- SQLite file cạnh process

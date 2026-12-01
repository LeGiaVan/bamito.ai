# SportClip — Báo cáo kỹ thuật

**Ngày:** 2026-12-01  
**Phạm vi:** Giai đoạn 1–3 trên máy local (Docker + Agent Windows). Chưa VPS production, chưa domain/TLS cố định, chưa Cloudflare R2.  
**Thương hiệu:** SportClip. Venue demo: Bamito Club.

---

## 1. Mục tiêu sản phẩm

SportClip phục vụ cụm sân cầu lông / pickleball:

- Người chơi quét QR tĩnh tại ghế, xem **30 phút gần nhất** của đúng sân, cắt highlight **15–30 giây**, tải file `.mp4`.
- Không app, không tài khoản người chơi, không thu phí từng clip.
- Chủ sân trả phí B2B theo số sân. **0đ phần cứng thêm:** dùng PC quầy + camera IP sẵn có.

Quyền xem: ai quét đúng QR sân đó thì xem được buffer 30 phút. Không khóa theo lịch đặt sân.

---

## 2. Kiến trúc

```
Camera IP (LAN sân)  ──RTSP/TCP──►  PC quầy (SportClip Agent)
                                      mediamtx.exe  (kéo cam / file)
                                      ffmpeg.exe    (đẩy SRT)
                                      heartbeat 30s
                                              │
                                              │ SRT outbound :8890/udp
                                              ▼
                              Cloud (hiện tại: Docker trên PC dev)
                                      MediaMTX  — nhận SRT, HLS ~2–4s/segment, ghi 30 phút
                                      FastAPI   — API, web, proxy HLS, cắt clip, watermark
                                      MongoDB 7 — sân, token, clip, heartbeat
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    ▼                         ▼                         ▼
             Điện thoại               Dashboard chủ sân            Telegram
             /c/{court_id}            /admin                       mất luồng
```

Luồng khách:

1. Quét QR → `GET /c/{court_id}`
2. `GET /api/v1/player/{court_id}/session` — HLS live, DVR, cửa sổ 30 phút, gợi ý cắt
3. HLS live đi **cùng origin** qua proxy FastAPI (`/api/v1/player/.../live/...`) — điện thoại chỉ cần cổng web, không gọi thẳng MediaMTX
4. `POST /api/v1/player/{court_id}/clips` — cắt đoạn đã chọn, burn logo, trả URL tải

---

## 3. Công nghệ đã chọn

| Lớp | Công nghệ | Lý do |
|---|---|---|
| Ingest | SRT (MediaMTX 1.21.4) | Đẩy ra khỏi LAN sân, chịu mất gói hơn RTSP WAN |
| Live / DVR | HLS MPEG-TS, segment ~2–4s, record 30 phút | Đủ iPhone + Android; buffer trên đĩa cloud |
| API + web | FastAPI, HTML + hls.js (không Next/SPA) | Ít stack, FastAPI serve luôn trang |
| DB | MongoDB 7 | Sửa schema nhanh giai đoạn đầu |
| Agent | Go, 1 file `SportClip-Setup.exe` | Embed mediamtx + ffmpeg + cloudflared |
| Cắt clip | FFmpeg concat `-c copy` rồi **re-encode burn logo** | Overlay bắt buộc → không giữ SLA cắt < 2s |
| Cảnh báo | Telegram Bot | Chat ID `6218733077` (@bamitoai_bot) |
| Auth chủ sân | Cookie mật khẩu (`ADMIN_PASSWORD`) | Chưa OAuth |
| Auth HLS | HTTP auth MediaMTX → FastAPI `/internal/mediamtx-auth` + `stream_token` theo sân | Không xem nhầm sân khác |

**Cố ý không dùng trong MVP:** tài khoản người chơi, VietQR, AI highlight, Next.js, VPS riêng từng sân.

---

## 4. Hiện trạng triển khai (local)

Chạy trên máy dev, IP LAN ví dụ `192.168.110.114` (Cursor chiếm `127.0.0.1:8000/8080`).

| Thành phần | Cổng | Ghi chú |
|---|---|---|
| FastAPI (Docker `api`) | **8080** → 8000 | Landing, player, admin, API, proxy HLS |
| MediaMTX (Docker) | **8890/udp** SRT, **8887** HLS, **9997** API | HLS public không để điện thoại gọi thẳng |
| MongoDB | 27017 | Volume Docker |
| Agent console | — | `SportClip-Setup.exe --data-dir ...\data\agent console` |
| Cloudflare quick tunnel | HTTPS tạm | iPhone cần HTTPS; URL `trycloudflare.com` **đổi mỗi lần chạy** |

**Giả lập camera:** `file:D:\bamito.ai\demo_long.mp4` (~15 phút 38 giây, loop). Agent encode **720p ~1.4 Mbps, H.264 Baseline** để điện thoại xem mượt qua tunnel.

**Watermark:** PNG placeholder, burn vào mỗi clip. Logo từng sân chưa làm (T12 chưa chốt).

**Lưu clip:** đĩa Docker volume `clips/`. Chưa đẩy Cloudflare R2.

---

## 5. Mô-đun phần mềm

### 5.1 Cloud API (`sportclip/apps/api`)

- `player_api.py` — session, proxy HLS (cookie Secure trên HTTP nội bộ, chuyển `user`/`pass` query), DVR m3u8, cắt clip công khai
- `admin_api.py` — đăng nhập, sân, QR, thống kê, Setup Token
- `clips.py` — chọn segment, concat, burn logo
- `buffer.py` / `dvr.py` — cửa sổ 30 phút từ file record MediaMTX
- `web/player.html` — timeline phóng quanh đoạn cắt, khung xanh 15/20/30s, gợi ý −20s/−1/−5/−10 phút
- `web/admin.html` — in QR, tải exe
- `web/home.html` — landing

Gợi ý cắt do server trả theo `max_rewind_seconds` (chỉ hiện mốc đã có trong buffer).

### 5.2 Agent (`sportclip/apps/agent`)

- Lần đầu: UI local ghép camera (ONVIF hoặc RTSP / `file:`)
- MediaMTX local RTSP `127.0.0.1:8555` → ffmpeg copy MPEG-TS → SRT cloud
- Heartbeat 30s: sân online/offline
- Cài Windows Service Delayed Auto Start (cần quyền admin). Dev đang chạy **console**
- Nhúng `cloudflared.exe` cho tunnel hỗ trợ từ xa khi có token named tunnel (quick tunnel hiện chạy tay)

### 5.3 Auth luồng

- Publish SRT: `streamid=publish:{court_id}:publisher:{stream_token}`
- Player HLS: token sân, proxy cùng origin để iPhone không bị mixed-content / firewall cổng 8887
- Admin: cookie sau `POST` mật khẩu

---

## 6. Giao diện người chơi (đã chỉnh)

Yêu cầu: đơn giản, vẫn đủ cắt clip.

- Video full width; **Live** / **Về live**
- Thanh tổng 30 phút (vạch mỏng) + **timeline phóng** quanh đoạn chọn
- **Khung xanh** = đúng đoạn sẽ xuất file, nhãn `15s`/`20s`/`30s`
- Chip: Vừa rồi, 1 phút, 5 phút, 10 phút
- Một nút **Tải clip**

Sự cố đã xử lý trên điện thoại:

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| Đứng hình | Playlist phụ HLS `main_stream.m3u8` trả **401** (cookie `Secure` không gửi qua HTTP nội bộ; query `session` bị nuốt) | Proxy chuyển query `user`/`pass`, cookie jar cho phép cookie Secure trên HTTP; `Cache-Control: no-store` |
| Cảm giác clip chỉ 15s | Nút cắt mặc định 15s + video demo ngắn | Mặc định 20s; demo ~15 phút loop |
| 1080p ~6.5 Mbps đứng trên tunnel | Băng thông | Encode 720p ~1.6 Mbps Baseline |

---

## 7. Quyết định đã chốt / chưa chốt

Đã chốt (2026-12-01): B1 mở 30 phút; B2 B2B SaaS; T1 VPS chung; T2 SRT + cloudflared; T3 không evolve `sportclip-demo/`; T4 Docker local trước; T6 MongoDB; T7 HTML+hls.js; T8 một file exe; T9 Telegram; T10 burn logo; T14 cookie admin; B4 SportClip / Bamito Club.

**Chưa chốt — phải hỏi trước khi làm:**

| ID | Nội dung | Khi nào cần |
|---|---|---|
| T5 | Domain / TLS production | In QR mica, iPhone bền |
| T11 | Nhà VPS + region | Rời Docker local |
| T12 | Logo upload per sân | Watermark sân thật |
| B3 | Giá gói tháng | Giai đoạn 5 |

---

## 8. Tiến độ theo plan

| Giai đoạn | Mục tiêu | Trạng thái |
|---|---|---|
| 1 Streaming | SRT → buffer 30 phút → clip có logo | Xong local |
| 2 Agent exe | Một file Setup, đẩy luồng | Exe + console OK. Service reboot máy sạch chưa kiểm chứng hiện trường |
| 3 Web QR + admin | Điện thoại tua −5 phút, cắt 20s, tải | Đã có UI + API. Cần xác nhận trên iPhone 4G (download < 10s) |
| 4 Pilot sân thật | 1 cụm, 30 ngày | **Chưa bắt đầu** — phụ thuộc T5, T11 |
| 5 Thương mại | Ký số exe, auto-update, giá | Chưa |

Code demo cũ `sportclip-demo/` **không** phải production.

---

## 9. Giới hạn hiện tại

- Clip lưu đĩa local, chưa R2.
- QR HTTPS đang dùng tunnel Cloudflare tạm, URL không ổn định.
- Wi‑Fi sân kiểu client isolation: điện thoại **không** gọi được IP LAN; cần HTTPS public (tunnel hoặc domain).
- Agent local MediaMTX log `child exited` sau `Wait()` — nhiễu log, không phải restart vòng.
- Cắt clip có encode logo: thường vài giây, không dưới 2s.
- Một worker uvicorn + proxy HLS đồng bộ: ổn 1–vài điện thoại; tải cao cần xem lại khi lên VPS.

---

## 10. Việc tiếp theo (Giai đoạn 4)

Không thêm tính năng (không AI, không thanh toán, không booking).

1. Khóa **T11 VPS** và **T5 domain/TLS**.
2. Đưa Compose lên VPS, QR in URL HTTPS cố định.
3. Cài Agent trên PC quầy sân thật, ping camera Lost = 0%, tắt Sleep.
4. Chạy 30 ngày: uptime heartbeat, số clip, cảm nhận tua trên 4G.

Chi tiết checklist: `plan/04-pilot.md`.

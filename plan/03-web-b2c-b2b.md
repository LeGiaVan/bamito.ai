# Giai đoạn 3 — Web người chơi & Dashboard chủ sân

**Mục tiêu:** người chơi chỉ quét QR; chủ sân quản lý sân, in QR, tải exe, lấy Setup Token, thấy cam online/offline và số clip.

**Phụ thuộc:** Giai đoạn 1 (HLS + cắt + R2). Giai đoạn 2 (exe + token) — nút tải exe có thể trỏ file build tay nếu installer chưa đẹp.

**Đã chốt cho UI:** không cổng đặt sân. Không paywall. Không tài khoản người chơi.

## Điều kiện xong

- Mobile web: `hls.js` (Safari iOS + Chrome Android), tua buffer 30 phút của **đúng sân QR**.
- Timeline kéo tay, cắt 15–30s, tải `.mp4` về thư viện ảnh.
- QR tĩnh in được, có khung nhận diện sân.
- Dashboard: tạo sân, trạng thái cam, thống kê số clip, Setup Token, nút tải `SportClip-Setup.exe`.
- Landing: giải thích sản phẩm + CTA tải / liên hệ chủ sân (không bán lẻ clip).
- Test: điện thoại quét QR, tua −5 phút, cắt 20s, file về máy **dưới 10 giây**.

## Việc làm (theo thứ tự)

### 3.1 Hỏi trước khi dựng UI

- [ ] T7: HTML do FastAPI serve vs SPA. Không tự dựng Next nếu chưa chốt.
- [ ] T5: domain public cho QR (điện thoại cần HTTPS). QR `http://ip-lan` **cấm** — trái kiến trúc cloud.
- [ ] B4: tên hiện trên landing (SportClip / Bamito) nếu đã muốn khóa copy.
- [ ] T10: logo sân upload từ dashboard hay watermark chữ.

### 3.2 Player (B2C)

- [ ] Route kiểu `/c/{court_public_id}` khớp QR. Không login.
- [ ] Session API: trả HLS URL đã ký (ngắn hạn) + cửa sổ 30 phút (server time).
- [ ] Không phát nhầm sân khác. Token HLS khôngreuse sang court_id khác.
- [ ] Scrubber: 30 phút, chọn đoạn 15–30s, preview nếu làm được không tốn worker (HLS seek); nút Tải gọi `POST /api/v1/clips`.
- [ ] Hết buffer (cam mới online < 30 phút): chỉ cho tua trong phần đã có.
- [ ] Cam offline: message rõ, không spinner chết.
- [ ] Tham khảo layout `sportclip-demo/static/player.html` — **không** copy cổng booking.

### 3.3 Dashboard + landing (B2B)

- [ ] Auth chủ sân (email/password hoặc magic link — **cách auth chưa chốt, hỏi trước khi làm OAuth**).
- [ ] CRUD sân: tên, môn (cầu lông / pickleball), logo tùy T10.
- [ ] Xuất trang in QR (mica): URL production, tên sân, brand.
- [ ] Online/Offline theo heartbeat Giai đoạn 2.
- [ ] Thống kê: số clip / sân / ngày (phục vụ Giai đoạn 5 bán hàng).
- [ ] Setup Token + nút tải exe + 5 bước cài (dán token, chọn cam, xong).
- [ ] Landing: 0đ phần cứng, QR tại ghế, phí theo sân — **không** nhắc trả tiền từng pha bóng.

### 3.4 Không làm

- [ ] VietQR, SePay, PayOS, webhook thanh toán
- [ ] App Store / Play
- [ ] Lịch đặt, ân hạn 15 phút sau giờ đá
- [ ] Tài khoản Facebook/Google cho người chơi

### 3.5 Kiểm chứng

- [ ] iPhone Safari + Android Chrome, cùng 4G (không chỉ Wi-Fi sân).
- [ ] Tua −5 phút, cắt 20s, download < 10s, mở được trong Photos.
- [ ] In QR, quét ra đúng sân.
- [ ] Token HLS hết hạn không xem được path khác.
- [ ] 2 sân song song không lẫn buffer.

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| iOS Safari HLS + cookie Secure | HTTPS + test thật, không tin desktop |
| 4G vừa xem HLS vừa tải mp4 | Clip ngắn 15–30s; đo Giai đoạn 4 |
| QR in sai URL staging | Domain production chốt T5 trước khi in mica |

## Output khi xong

- Player + dashboard + landing trên domain tạm/thật
- File in QR mẫu
- Exe gắn trên dashboard (build Giai đoạn 2)

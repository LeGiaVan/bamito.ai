# SportClip — Hướng dẫn sử dụng

Người chơi quét QR tại ghế, xem lại 30 phút gần nhất, cắt clip 15–30 giây, tải về máy. Không app, không tài khoản, không thu tiền lẻ.

Tài liệu này theo **thứ tự làm việc**. Làm xong bước trên mới sang bước dưới.

Tự bật server / VPS để test: [hdsd-deploy.md](hdsd-deploy.md).

---

## Bước 1 — Chuẩn bị (chỉ lần đầu)

Cần sẵn:

- PC quầy: Windows, quyền Administrator. **Tắt Sleep.**
- Camera IP và PC **cùng mạng LAN** (cùng switch). Không để cam trên Wi‑Fi khách bị chặn máy-này-không-thấy-máy-kia.
- IP từng camera + tài khoản xem hình (`admin` / mật khẩu lúc lắp cam).
- Mở CMD trên PC quầy, gõ `ping IP-camera`. Mất gói thì **chưa cài SportClip** — sửa mạng trước.

---

## Bước 2 — Cài lần đầu trên PC quầy

1. Mở trang quản lý SportClip (`/admin`). Mật khẩu local mặc định: `sportclip`.
2. **Tải SportClip-Setup.exe**.
3. Chrome/Edge báo *isn't commonly downloaded*: bấm **↑** hoặc **…** cạnh tên file → **Keep** → **Keep anyway**. File do mình build, chưa ký số nên trình duyệt lạ — không phải virus.
4. Chạy file trên PC quầy. Windows SmartScreen: **More info → Run anyway**.
5. Trình duyệt mở trang Agent (thường `http://127.0.0.1:17890`).
6. Ô **Địa chỉ Cloud API:** điền địa chỉ SportClip (sân thật: domain HTTPS; máy demo: IP LAN, ví dụ `http://192.168.110.114:8080`).
7. Copy **Setup Token** ở trang quản lý → Tổng quan → dán vào Agent.
8. Bấm **Lấy danh sách sân**. Hiện tên cụm sân là token đúng.

---

## Bước 3 — Setup camera → sân

Mỗi sân gắn **một** camera. Không dùng chung một cam cho hai sân.

1. Bấm **Quét camera (~3s)**.
2. Có list cam: từng hàng sân, chọn đúng camera.
3. Không có list (cam không ONVIF): dán RTSP tay vào ô sân đó.

RTSP lấy từ web camera hoặc NVR, dạng:

`rtsp://tên:mậtkhẩu@IP-camera:554/...`

Đường dẫn sau `:554` **theo hãng**. Copy trong menu camera, ví dụ:

`rtsp://admin:MatKhau@192.168.1.12:554/Streaming/Channels/101`

4. Bấm **Lưu và chạy**.
5. Đợi khoảng 10 giây.

---

## Bước 4 — In QR và dán ghế

1. Trang quản lý → **Sân & QR**.
2. Từng sân → **In QR**.
3. Dán mica **đúng ghế sân đó**. QR sân 1 không dán sân 2.

---

## Bước 5 — Kiểm tra trước khi mở cửa

1. Điện thoại dùng **4G** (không bắt Wi‑Fi sân).
2. Quét QR từng sân. Có hình đang đánh là đạt.
3. Thử cắt 20 giây, bấm **Tải về máy**. File mở được là xong.

Cài lần đầu kết thúc ở đây. Các ngày sau chỉ làm **Bước 6**.

---

## Bước 6 — Vận hành hằng ngày

1. Bật PC quầy **trước giờ mở cửa**. Để chạy cả ngày, không Sleep.
2. Camera có điện, đèn mạng cam sáng.
3. Quét thử QR một sân. Có hình thì mở cửa bình thường.
4. Cuối ngày: có thể tắt PC. Sáng hôm sau bật lại.

Không cần mở cửa sổ Agent mỗi ngày.

---

## Bước 7 — Việc phát sinh

**Thêm sân**

1. Trang quản lý → Sân & QR → tên, mã (`court_4`), môn → **Thêm sân**.
2. Mở lại Agent → **Lấy danh sách sân** → gán camera/RTSP sân mới → **Lưu và chạy**.
3. In QR, dán ghế sân mới.

**Đổi camera một sân**

Mở Agent → sửa RTSP đúng hàng sân → **Lưu và chạy** → quét QR kiểm tra.

**Chỉ khi chưa có camera (demo)**

Ô nguồn ghi `file:D:\bamito.ai\demo_long.mp4`. Không dùng cho sân thật.

---

## Bước 8 — Khách quét QR

1. Quét QR tại **ghế sân mình đang đánh**.
2. Chọn lúc: **Vừa rồi / 1 phút / 5 phút / 10 phút**, hoặc kéo thanh. Khung xanh = đoạn cắt.
3. Chọn độ dài **15s / 20s / 30s**.
4. **Tải clip** → đợi → **Tải về máy**.

Chỉ xem 30 phút gần nhất của đúng sân trên QR. Nút **i** trên trang: hướng dẫn ngắn. Nút **Live**: về hình đang phát. Không có tiếng: **Bật tiếng**. Hình đứng: chạm vào video.

---

## Sự cố

Làm theo hàng, từ trên xuống.

| Hiện tượng | Việc làm |
|---|---|
| Không ping được cam | Cùng LAN chưa? Cam có điện? Sửa mạng rồi mới mở Agent. |
| Quét camera không ra | Dán RTSP tay từ web cam / NVR. |
| Agent báo sai mật khẩu | Sửa `tên:mật khẩu` trong RTSP, lưu lại. |
| QR không mở | Điện thoại cần 4G hoặc Wi‑Fi. Tải lại trang. |
| QR mở nhưng không có hình | PC quầy tắt? Agent chưa Lưu và chạy? Cam offline? |
| Hình đứng một khung | Chạm video. Vẫn đứng → báo kỹ thuật. |
| Cắt clip lỗi | Cam mới online: đợi vài phút rồi cắt lại. |

---

## SportClip không làm

Không thu tiền từng clip. Không bắt khách cài app. Không lưu cả buổi — chỉ 30 phút gần nhất và clip khách tự cắt.

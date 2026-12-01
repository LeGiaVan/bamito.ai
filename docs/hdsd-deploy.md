# SportClip — Hướng dẫn deploy server (tự test)

Làm **theo thứ tự**. Xong bước trên mới sang bước dưới.

Có 2 đường:

- **A** — chạy lại trên máy Windows (Docker), giống lúc demo.
- **B** — đưa lên VPS Linux để điện thoại/QR dùng IP hoặc domain.

Cần: Docker, Git. Máy Agent (Windows) nếu muốn đẩy camera / video giả.

Không commit file `.env`. Không mở cổng Mongo ra internet.

---

## A. Test trên máy Windows (Docker)

### A1. Lấy code

```powershell
git clone https://github.com/LeGiaVan/bamito.ai.git
cd bamito.ai\sportclip
```

### A2. File cấu hình

```powershell
copy .env.example .env
```

Sửa `.env` — thay `127.0.0.1` bằng **IP LAN máy này** (CMD: `ipconfig`). Ví dụ `192.168.1.10`:

```
PUBLIC_BASE=http://192.168.1.10:8080
HLS_PUBLIC_BASE=http://192.168.1.10:8887
SRT_PUBLIC_HOST=192.168.1.10
SRT_PUBLIC_PORT=8890
SETUP_TOKEN=dev-setup-token
ADMIN_PASSWORD=sportclip
```

Cursor đôi khi chiếm `127.0.0.1:8080` — cứ dùng IP LAN.

### A3. Bật server

```powershell
docker compose up --build -d
docker compose ps
```

Mở:

- http://IP-LAN:8080
- http://IP-LAN:8080/admin — mật khẩu trong `.env`
- http://IP-LAN:8080/c/court_1

Lệnh kiểm tra: `curl http://IP-LAN:8080/api/v1/health` → `{"ok":true,...}`

### A4. Đẩy hình (chưa có camera)

Cần FFmpeg trên máy. Video mẫu `D:\bamito.ai\demo.mp4` (trong repo) hoặc tự nối file dài hơn.

Build Agent (lần đầu, tải mediamtx/ffmpeg/cloudflared):

```powershell
.\scripts\fetch-agent-bins.ps1
.\scripts\build-agent.ps1
```

Chạy:

```powershell
.\dist\SportClip-Setup.exe --data-dir D:\bamito.ai\sportclip\data\agent console
```

Trang Agent (`http://127.0.0.1:17890`):

- Cloud API = `http://IP-LAN:8080`
- Setup Token = trong `.env`
- Nguồn sân 1: `file:D:\bamito.ai\demo.mp4`
- **Lưu và chạy**

### A5. Tắt

```powershell
docker compose down
Get-Process SportClip-Setup, ffmpeg, mediamtx, cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force
```

---

## B. Deploy VPS Linux (tự test)

Máy chủ: Ubuntu 22.04+, 2 CPU / 4 GB RAM / 40 GB đĩa là đủ test 1–2 sân. Mở **firewall**: TCP `8080`, UDP `8890`. Không mở `27017`.

Ghi ra giấy trước: **IP public** của VPS (gọi là `IP-VPS`).

### B1. Cài Docker trên VPS

SSH vào VPS, rồi:

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
```

Đăng xuất SSH, vào lại cho quyền docker có hiệu lực.

### B2. Clone và cấu hình

```bash
git clone https://github.com/LeGiaVan/bamito.ai.git
cd bamito.ai/sportclip
cp .env.example .env
nano .env
```

Điền (HTTP, chưa HTTPS):

```
PUBLIC_BASE=http://IP-VPS:8080
HLS_PUBLIC_BASE=http://IP-VPS:8887
SRT_PUBLIC_HOST=IP-VPS
SRT_PUBLIC_PORT=8890
SETUP_TOKEN=doi-token-dai-kho-doan
ADMIN_PASSWORD=doi-mat-khau-admin
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

Trên VPS, **đóng Mongo ra ngoài**. Trong `docker-compose.yml` đổi:

```
ports:
  - "27017:27017"
```

thành:

```
ports:
  - "127.0.0.1:27017:27017"
```

(hoặc xóa hẳn khối `ports` của `mongo`).

Cổng `8887` và `9997` không cần public — điện thoại xem HLS qua cổng `8080`. Có thể xóa 2 dòng đó trong `mediamtx.ports` nếu muốn.

### B3. Bật

```bash
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8080/api/v1/health
```

Từ máy nhà: http://IP-VPS:8080/admin

### B4. iPhone cần HTTPS

Safari thường **không** xem HLS trên `http://`. Hai cách test:

**Cách 1 — Cloudflare Tunnel (nhanh, URL đổi mỗi lần nếu dùng quick tunnel)**

Trên VPS:

```bash
cloudflared tunnel --url http://127.0.0.1:8080
```

Dùng URL `https://….trycloudflare.com` để quét QR. Agent **vẫn đẩy SRT vào IP-VPS:8890** (UDP), không qua tunnel.

**Cách 2 — Domain + Cloudflare / Nginx TLS** (khi đã có domain). Chưa chốt nhà VPS/domain thì để sau.

### B5. Agent trên PC quầy trỏ lên VPS

Build exe trên Windows (A4), chạy Agent.

- Cloud API = `http://IP-VPS:8080` (hoặc `https://domain` nếu đã TLS)
- Setup Token = token trong `.env` VPS
- Camera thật: RTSP. Demo: `file:D:\bamito.ai\demo.mp4`

PC quầy phải **ra được UDP 8890** tới VPS (firewall nhà mạng không chặn). Không đẩy được: thử mạng 4G USB, hoặc hỏi nhà mạng.

### B6. Checklist test

1. `/admin` đăng nhập được.
2. `/c/court_1` mở được (HTTPS nếu iPhone).
3. Agent heartbeat: trang quản lý thấy agent.
4. Có hình live → tua / cắt 20s → **Tải về máy**.
5. `docker compose logs -f api` không spam lỗi 401 HLS.

### B7. Tắt / xem log

```bash
docker compose logs -f
docker compose restart api
docker compose down
```

Cập nhật code:

```bash
cd ~/bamito.ai
git pull
cd sportclip
docker compose up --build -d
```

---

## Cổng cần nhớ

| Cổng | Việc |
|---|---|
| TCP 8080 | Web + API + HLS (điện thoại chỉ cần cổng này) |
| UDP 8890 | Agent đẩy camera lên server |
| TCP 27017 | Mongo — **chỉ localhost** |
| TCP 8887 / 9997 | Nội bộ, không public |

---

## Sự cố thường gặp

| Hiện tượng | Việc làm |
|---|---|
| `health` không lên | `docker compose logs api` — Mongo chưa healthy thì đợi. |
| Admin 401 | Sai `ADMIN_PASSWORD` trong `.env`, `docker compose up -d` lại. |
| Agent không đẩy hình | Firewall UDP 8890; `SRT_PUBLIC_HOST` phải là IP **công cộng** VPS, không phải 127.0.0.1. |
| iPhone không xem được | Thiếu HTTPS. Dùng tunnel B4. |
| QR LAN không mở trên ĐT | Wi‑Fi tách khách. Dùng IP-VPS hoặc HTTPS, không dùng IP máy quầy từ 4G. |

---

Xem dùng hàng ngày / camera: [hdsd.md](hdsd.md).

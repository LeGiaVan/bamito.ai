# SportClip — Giai đoạn 1 (local)

Docker Compose: MediaMTX (SRT + HLS) + FastAPI + MongoDB. Cắt clip 15–30s, burn logo placeholder. Chưa VPS, chưa R2, chưa Agent.

## Chạy

```powershell
cd D:\bamito.ai\sportclip
docker compose up --build
```

Dùng IP LAN (Cursor chiếm `127.0.0.1:8080`). Ví dụ http://192.168.110.114:8080

- Landing: http://192.168.110.114:8080
- Người chơi (QR): http://192.168.110.114:8080/c/court_1
- Quản lý: http://192.168.110.114:8080/admin (mật khẩu `sportclip`)

Đẩy 3 luồng giả lập (cần FFmpeg trên máy, dùng `demo.mp4`):

```powershell
.\scripts\publish.ps1
```

Đợi ~8 giây cho buffer, rồi:

```powershell
.\scripts\cut_test.ps1
```

Hoặc mở `http://<LAN>:8080` bấm **Cắt 15s**.

## Token dev

| Sân | Token |
|---|---|
| court_1 | `dev-token-court-1` |
| court_2 | `dev-token-court-2` |
| court_3 | `dev-token-court-3` |

Publish:

`srt://127.0.0.1:8890?streamid=publish:court_1:publisher:dev-token-court-1&pkt_size=1316`

## API

```http
POST /api/v1/clips
{
  "court_id": "court_1",
  "stream_token": "dev-token-court-1",
  "duration": 15
}
```

`start` (ISO) hoặc `start_offset` (số âm, giây từ cuối buffer) là tùy chọn.

Sai token → 401.

## Giai đoạn 2 — Agent Windows

`dist\SportClip-Setup.exe` là **một file** (không Inno/WiX): lần đầu mở http://127.0.0.1:17890 để dán Setup Token và ghép camera, rồi tự cài Windows Service.

- Setup Token local: `dev-setup-token`
- Telegram: set `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` trong môi trường Compose khi có bot. Chưa có thì watchdog chỉ ghi MongoDB.
- Test không camera: nguồn `file:D:\bamito.ai\demo.mp4`
- Chạy console (không cần Admin):

```powershell
# dừng publisher FFmpeg GĐ1 nếu đang chiếm SRT
Get-Process ffmpeg -ErrorAction SilentlyContinue | Stop-Process -Force
.\dist\SportClip-Setup.exe --data-dir D:\bamito.ai\sportclip\data\agent console
```

Build lại:

```powershell
.\scripts\fetch-agent-bins.ps1
.\scripts\build-agent.ps1
```

## Tắt

```powershell
docker compose down
Get-Process ffmpeg -ErrorAction SilentlyContinue | Stop-Process -Force
```

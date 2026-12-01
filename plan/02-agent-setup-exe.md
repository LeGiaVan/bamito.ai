# Giai đoạn 2 — `SportClip-Setup.exe`

**Mục tiêu:** một file cài cho chủ sân, không mở CMD, không cấu hình tay. Cài xong: camera được quét, ghép sân, luồng tự đẩy lên cloud, chạy ngầm sau reboot.

**Phụ thuộc:** Giai đoạn 1 đã nhận SRT + auth `stream_token`.

**Không làm:** UI người chơi, landing public, ký số EV (Giai đoạn 5).

## Điều kiện xong

- Một binary/installer Windows 64-bit.
- Nhúng `mediamtx.exe` + `cloudflared.exe`.
- ONVIF/WS-Discovery: quét LAN ~3 giây, list camera.
- Dán Setup Token (cấp từ cloud; Giai đoạn 3 sẽ có UI — Giai đoạn 2 dùng token cấp tay/API).
- Chủ sân nhập mật khẩu camera, map `Cam → Sân`.
- Agent sinh `mediamtx.yml`: kéo RTSP **TCP**, đẩy **SRT** lên VPS.
- Cài vào `C:\ProgramData\SportClipAgent\`, Windows Service **Automatic Delayed Start**, restart sau 5 giây nếu die.
- Rule firewall `netsh` cho đúng process.
- Heartbeat 30s. Mất tín hiệu > 5 phút trong giờ mở cửa → cloud báo (kênh T9 chưa chốt: Telegram và/hoặc Zalo).
- Cloudflare Tunnel lên để support SSH/debug Agent, không phải để publish HLS từ sân.
- Test: Windows 11 sạch, Wi-Fi 5GHz, reboot, luồng lên VPS **trước khi** user login (service, không phải startup folder).

## Việc làm (theo thứ tự)

### 2.1 Hỏi trước khi code installer

- [ ] T8: single exe tự extract vs Inno vs WiX.
- [ ] T9: Telegram / Zalo / cả hai cho alert mất heartbeat.

Không tự chọn tool.

### 2.2 Agent Golang

- [ ] Service loop: config, spawn MediaMTX, spawn cloudflared, heartbeat, restart con nếu chết.
- [ ] `//go:embed` hai binary; version ghim, không tải lúc cài.
- [ ] Config local (token, map cam, RTSP URL) mã hóa đĩa ở mức hợp lý — **cách mã hóa chưa chốt, hỏi nếu làm DPAPI vs file trần.**
- [ ] Log quay vòng trong `ProgramData`, không popup console.

### 2.3 Discovery + onboarding

- [ ] WS-Discovery / ONVIF: timeout ~3s, hiện model + IP.
- [ ] Camera không ONVIF: cho nhập RTSP URL tay.
- [ ] Setup Token → API cloud: danh sách sân của venue, nhận `court_id` + `stream_token` + SRT endpoint.
- [ ] UI onboarding tối thiểu (cửa sổ lần đầu): chọn cam, gõ user/pass cam, map sân. Sau đó không hiện lại (chạy service).
- [ ] `rtspTransport: tcp`. Không UDP trong LAN Wi-Fi.

### 2.4 Windows Service + tunnel

- [ ] Delayed auto-start. Recovery: restart after 5s.
- [ ] Chạy được không cần user logon.
- [ ] `netsh advfirewall` allow outbound SRT + cloudflared; inbound chỉ nếu ONVIF cần (thường outbound/multicast).
- [ ] Tunnel: outbound tới Cloudflare, hostname hỗ trợ (không public HLS).
- [ ] Heartbeat: POST cloud mỗi 30s (cpu, số cam, last srt ok). Cloud: nếu giờ mở cửa (cấu hình venue) và im 5 phút → alert.

Giờ mở cửa venue: schema đơn giản trên cloud; **chưa chốt timezone/UI** — Giai đoạn 2 hardcode giờ pilot nếu T9/B chưa có form.

### 2.5 Kiểm chứng

- [ ] VM/máy Windows 11 sạch, không cài Python/FFmpeg sẵn.
- [ ] Cài exe, dán token, map 1 cam giả hoặc cam lab.
- [ ] Task Manager: service đang chạy, không cửa sổ.
- [ ] Reboot, chưa login: VPS đã có luồng (xem MediaMTX/API).
- [ ] Tắt mạng 6 phút (trong giờ mở cửa): có alert.
- [ ] Sai mật khẩu cam: báo trên UI onboarding, không treo service.

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| SmartScreen chặn exe chưa ký | Chấp nhận cảnh báo đến Giai đoạn 5. Ghi trong README cài pilot. |
| ONVIF không universal | Luôn có ô RTSP thủ công |
| PC quầy sleep / Wi-Fi 2.4GHz | Checklist Giai đoạn 4; Giai đoạn 2 document “tắt sleep” |
| cloudflared token lộ | Token tunnel per venue, rotate được từ cloud |

## Output khi xong

- Pipeline build exe
- Agent + service
- Tài liệu cài 1 trang cho chủ sân (chưa landing)

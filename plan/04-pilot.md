# Giai đoạn 4 — Pilot 1 cụm sân

**Mục tiêu:** chạy môi trường thật (Wi-Fi đông, ánh sáng sân, nhân viên quầy) — không thêm tính năng trừ khi blocker.

**Phụ thuộc:** Giai đoạn 1–3 đủ để 1 venue: exe, QR, cắt clip, dashboard.

## Điều kiện xong

- Cài xong tại quầy **khoảng 15 phút**.
- Ping cam `Lost = 0%`. PC quầy Wi-Fi thì **5GHz**, tắt tiết kiệm điện card Wi-Fi.
- QR mica đúng ghế từng sân.
- BIOS: RTC Alarm Power On trước giờ mở cửa 15 phút; Restore on AC Power Loss.
- Theo dõi **30 ngày**: băng thông 3–4 luồng, cảm nhận tua trên điện thoại, góc cam, clip có được share không (quan sát, không bắt buộc pixel tracking).

## Việc làm

### 4.1 Khảo sát trước ngày cài (checklist giấy)

- [ ] Số sân / số camera / POE hay Wi-Fi cam
- [ ] PC quầy: Windows bản, disk, có quyền admin, có bị sleep
- [ ] Uplink internet (speedtest upload). Ước: 4–8 Mbps × số cam
- [ ] Ảnh logo sân nếu T10 = upload
- [ ] Giờ mở cửa để heartbeat khỏi báo đêm

Nếu upload không đủ: **hỏi trước** trước khi tự hạ bitrate / giảm số cam — đây là chốt kỹ thuật tại hiện trường.

### 4.2 Ngày cài (~15 phút)

- [ ] `ping <IP_cam> -t` đến khi Lost = 0%
- [ ] Đổi Wi-Fi PC sang 5GHz nếu đang 2.4
- [ ] Device Manager: disable power saving Wi-Fi NIC
- [ ] Cài exe, token, map cam → sân
- [ ] Quét QR thử 1 điện thoại 4G
- [ ] Dán mica QR

### 4.3 Chống quên bật máy

- [ ] BIOS: Alarm Power On + Restore AC
- [ ] Windows: không sleep, không fast startup nếu làm service trễ (ghi nhận máy cụ thể)
- [ ] Test cúp nguồn giả (rút điện UPS nếu có)

### 4.4 30 ngày

- [ ] Dashboard: uptime heartbeat, số clip/ngày
- [ ] 1 lần/tuần: xem log Agent từ tunnel
- [ ] Ghi 3 số: upload thực tế, % tua mượt (hỏi miệng người chơi), số clip
- [ ] Không thêm AI, không thêm thanh toán, không thêm booking

Sự cố chỉ vá ổn định (mất SRT, HLS iOS, disk VPS, service không start). Feature mới → hỏi, không tự nhét.

## Rủi ro hiện trường

| Rủi ro | Hướng |
|---|---|
| Cam GOP dài → cắt lệch pha | Hỏi trước khi đổi GOP trên đầu ghi / cam |
| Firewall nhà mạng chặn SRT | Đổi port / bọc SRT trong tunnel — **hỏi trước khi đổi kiến trúc** |
| Nhân viên tắt PC | BIOS + hướng dẫn 5 dòng cạnh quầy |

## Output khi xong

- Nhật ký 30 ngày (uptime, clip, sự cố)
- Ảnh QR tại sân
- Quyết định có sang Giai đoạn 5 (mốc 98% giờ mở cửa)

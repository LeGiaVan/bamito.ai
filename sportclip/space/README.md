---
title: SportClip
emoji: 🏸
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# SportClip

Cloud FastAPI cho sân cầu lông / pickleball: QR xem 30 phút, cắt clip, ingest HTTPS từ Agent Windows.

Hugging Face Spaces chỉ mở HTTP công khai (cổng 7860). Agent đẩy MPEG-TS bằng `PUT /api/v1/ingest/{court}` — không dùng SRT UDP.

- Khách: `/c/court_1`
- Admin: `/admin` (mật khẩu secret `ADMIN_PASSWORD`)
- Health: `/api/v1/health`

# Giai đoạn 1 — Streaming & Cloud Ring Buffer

**Mục tiêu:** trên **máy local**, Docker Compose nhận SRT giả lập, giữ 30 phút, cắt clip 15 giây và **burn logo** vào `.mp4`. VPS để sau.

**Không làm ở giai đoạn này:** Agent Windows, landing, dashboard, QR thật, thanh toán, code signing.

## Điều kiện xong

- MediaMTX chạy Docker trên VPS, nhận **SRT**, xuất **HLS** segment ~2 giây (`.ts`).
- Mỗi sân một path; vào path phải có `court_id` + `stream_token`.
- Service Python giữ đúng 30 phút segment gần nhất / sân, tự xóa cũ.
- `POST /api/v1/clips` nhận `court_id`, mốc thời gian, `duration` 15–30s → `.mp4` (local disk GĐ1; R2 khi lên VPS).
- Cắt 2 bước: ghép `.ts` `-c copy`, rồi overlay logo (re-encode, preset nhanh). Logo = PNG placeholder.
- Clip không đen khung đầu (bám I-frame trước mốc).
- MongoDB lưu court / stream_token / metadata clip.
- Test: 3 luồng giả lập vào Compose local; cắt 15s ra file có watermark, mở được trên điện thoại.

## Việc làm (theo thứ tự)

### 1.1 Compose local (thay VPS)

- [ ] Repo production mới (không sửa `sportclip-demo/`).
- [ ] Docker Compose: MediaMTX + FastAPI + worker + **MongoDB**.
- [ ] Volume: segment 30 phút, clips, logo placeholder.
- [ ] HTTP local đủ dùng. Chưa TLS, chưa R2 — clip ghi disk, API trả file.
- [ ] SRT ingest bind localhost / LAN dev, có `stream_token`.

### 1.2 MediaMTX

- [ ] Path theo sân, ví dụ `srt://vps:port?streamid=...` / path HLS `/live/{court_id}/index.m3u8`.
- [ ] HLS low-latency, segment 2s, mpegts (`.ts`) — khớp ring buffer concat.
- [ ] Auth: reject publish/play thiếu `stream_token`.
- [ ] Không để HLS anonymous trên internet.

### 1.3 Ring buffer 30 phút

- [ ] Process/background trên VPS đọc playlist HLS hoặc hook segment của MediaMTX.
- [ ] Lưu `{court_id}/{unix_or_seq}.ts` trên NVMe (RAM disk `/dev/shm` chỉ khi đo được không tràn RAM 3–4 luồng × 30 phút).
- [ ] Index thời gian → file (để API cắt không quét cả thư mục mỗi lần).
- [ ] Xóa file già hơn 30 phút. An toàn khi process restart: không để đĩa đầy.

Ước lượng đĩa (chưa đo, tính khi có luồng thật): 1080p copy ~4–8 Mbps × 4 cam × 30 phút ≈ vài GB. Giai đoạn 4 mới chốt bitrate sân.

### 1.4 API cắt clip

- [ ] `POST /api/v1/clips` body: `court_id`, `start` (offset hoặc timestamp UTC), `duration` (15–30).
- [ ] Validate token/session nội bộ (dù Giai đoạn 3 mới có QR; Giai đoạn 1 dùng token test).
- [ ] Chọn đúng dãy `.ts`, FFmpeg concat `-c copy`. Nếu start không trùng keyframe: bắt đầu từ I-frame **trước** mốc, không decode.
- [ ] Bước 2: overlay PNG placeholder góc frame (re-encode `libx264` preset `ultrafast`). Log thời gian; không fail cứng theo mốc 2s.
- [ ] GĐ1: lưu `clips/` local, trả URL tải. R2 khi lên VPS (hỏi lại lúc đó).

### 1.5 Kiểm chứng

- [ ] Máy local: 3 publisher FFmpeg/OBS → SRT Compose (không dùng camera thật).
- [ ] Mở HLS bằng VLC/`hls.js` tối thiểu 1 path.
- [ ] Gọi API cắt 15s, tải `.mp4`, mở được trên điện thoại.
- [ ] Để chạy > 30 phút, xác nhận file cũ bị xóa, cắt gần “hiện tại” vẫn ra.
- [ ] Token sai → 401, không lộ playlist.

## Kiểm chứng (copy từ plan gốc, giữ nguyên)

FFmpeg trên máy này đẩy 3 luồng SRT vào Compose; gọi API cắt 15 giây; file có logo, mở được. Ghi lại thời gian encode thực tế (sẽ chậm hơn 2s).

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| Burn logo làm clip chậm | Chấp nhận; log thời gian; preset `ultrafast` |
| MediaMTX HLS cookie trên HTTP | Local: tắt/bypass cookie check; production HTTPS ở bước VPS |
| Disk đầy vì buffer | NVMe/volume Docker; xóa > 30 phút; không dùng RAM disk lúc này |
| 3 luồng giả H.264 B-frame | Publisher test: GOP ngắn, không B-frame (bài học demo) |

## Output khi xong

- `docker compose up` chạy MediaMTX + API + MongoDB + worker
- API clips sống, file local có watermark
- README chạy local
- Ghi chú thời gian encode đo được

Không commit secret (`stream_token`, URI Mongo) vào repo.

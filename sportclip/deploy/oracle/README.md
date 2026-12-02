# Oracle Cloud Always Free — SportClip

Hugging Face Docker Space phải trả PRO. Cloud chạy **VM ARM miễn phí** + Docker Compose (giống máy local). Agent vẫn đẩy **SRT UDP**.

## 1. Tạo máy (bắt buộc làm trên web Oracle)

1. Đăng ký https://cloud.oracle.com — chọn **Always Free**. Home region nên **Singapore** (`ap-singapore-1`).
2. Compute → Instances → Create:
   - Image: **Canonical Ubuntu 22.04** (aarch64)
   - Shape: **VM.Standard.A1.Flex** — 2 OCPU, 12 GB RAM
   - Networking: gán **Public IP**
   - Tải **SSH key** (`.key`)
3. Networking → Security List / NSG của subnet, Ingress:
   - TCP 22, 80, 443, 8080
   - UDP **8890**
4. Nếu Create báo *Out of capacity*: đổi AD (availability domain) hoặc region Tokyo / Seoul.

Gửi IP public + file key nếu muốn đẩy code từ máy này.

## 2. Cài Docker + bật SportClip

Từ máy Windows (đã có OpenSSH):

```powershell
cd D:\bamito.ai\sportclip\deploy\oracle
.\push.ps1 -HostName IP.PUBLIC -Key "D:\path\oracle.key"
```

Có DuckDNS/domain:

```powershell
.\push.ps1 -HostName IP.PUBLIC -Key "D:\path\oracle.key" -Domain sportclip.duckdns.org
```

Script mở iptables Oracle (hay chặn dù NSG đã mở), build compose, **không** public Mongo.

## 3. Agent / QR

- Cloud API (tạm HTTP): `http://IP:8080`
- SRT host: `IP` cổng `8890`
- iPhone: cần HTTPS. Chưa domain thì bật Cloudflare Tunnel trên VPS trỏ `http://127.0.0.1:8080` — QR dùng URL `https://….trycloudflare.com`. Có domain thì Caddy cấp Let’s Encrypt, `PUBLIC_BASE=https://domain`.

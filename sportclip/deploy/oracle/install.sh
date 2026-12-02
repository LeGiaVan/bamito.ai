#!/bin/sh
set -e
cd "$(dirname "$0")/../.."
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git iptables iptables-persistent

if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
fi

PUBLIC_IP="$(curl -fsS --max-time 8 https://api.ipify.org || true)"
if [ -z "$PUBLIC_IP" ]; then
  PUBLIC_IP="$(curl -fsS --max-time 8 http://169.254.169.254/opc/v1/vnics/ | python3 -c "import sys,json; print(json.load(sys.stdin)[0].get('publicIp',''))" 2>/dev/null || true)"
fi

if [ ! -f .env ]; then
  if [ -n "$DOMAIN" ]; then
    WEB_BASE="https://$DOMAIN"
  else
    WEB_BASE="http://$PUBLIC_IP:8080"
  fi
  cat > .env <<EOF
PUBLIC_BASE=$WEB_BASE
SRT_PUBLIC_HOST=${SRT_PUBLIC_HOST:-$PUBLIC_IP}
SRT_PUBLIC_PORT=8890
SETUP_TOKEN=${SETUP_TOKEN:-dev-setup-token}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-sportclip}
TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN:-}
TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}
DOMAIN=${DOMAIN:-}
EOF
fi

sh deploy/oracle/open-ports.sh
if [ -n "$DOMAIN" ]; then
  docker compose -f docker-compose.prod.yml --profile tls up -d --build
else
  docker compose -f docker-compose.prod.yml up -d --build
fi
docker compose -f docker-compose.prod.yml ps
echo "health: http://$PUBLIC_IP:8080/api/v1/health"
echo "player: http://$PUBLIC_IP:8080/c/court_1"
echo "SRT:    $PUBLIC_IP:8890/udp"

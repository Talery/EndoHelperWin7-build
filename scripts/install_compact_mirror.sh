#!/bin/bash
# Ubuntu/Debian с Docker. Без --local сохраняется зеркало GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
test "$(id -u)" = 0
test -s compact_mirror.py
host="${1:?Specify the IPv4 address}"
python3 -c 'import ipaddress,sys; sys.exit(str(ipaddress.IPv4Address(sys.argv[1]))!=sys.argv[1])' "$host"
mode="${2:---github}"
if [[ "$mode" != --local && "$mode" != --github ]]; then
    echo "Usage: $0 IPv4 [--local|--github]" >&2
    exit 1
fi
for tool in docker ss openssl curl runuser; do command -v "$tool" >/dev/null; done
root=/opt/endohelper-compact
name=endohelper-compact
if docker container inspect "$name" >/dev/null 2>&1 || test -e "$root"; then
    echo "Existing installation. Check $root and $name before making changes."
    exit 1
fi
test -z "$(ss -H -ltn 'sport = :8443')"
docker pull nginx:stable-alpine
getent passwd ehmirror >/dev/null || useradd --system --no-create-home --shell /usr/sbin/nologin ehmirror
install -d -m 755 "$root"
install -d -m 755 -o ehmirror "$root/files"
install -m 644 compact_mirror.py "$root/mirror.py"
if [[ "$mode" == --local ]]; then
    install -d -m 755 "$root/patches"
    for patch in patches/*.zip; do
        if [[ -f "$patch" && ! -L "$patch" ]]; then
            install -m 644 "$patch" "$root/patches/"
        fi
    done
fi
cd "$root"
if [[ "$mode" == --local ]]; then
    runuser -u ehmirror -- python3 mirror.py files --local patches
else
    runuser -u ehmirror -- python3 mirror.py files
fi
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 1825 \
    -subj /CN=EndoHelper-Compact -addext "subjectAltName=IP:$host" \
    -addext 'extendedKeyUsage=serverAuth' -keyout tls.key -out tls.pem
python3 - "$host" <<'PY'
import json
from pathlib import Path
import sys

config = {"host": sys.argv[1], "certificate": Path("tls.pem").read_text("ascii")}
Path("compact-server.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
PY
chmod 644 compact-server.json
cat >nginx.conf <<'NGINX'
worker_processes 1;
pid /tmp/nginx.pid;
error_log /dev/stderr warn;
events { worker_connections 128; }
http {
  access_log off;
  server_tokens off;
  client_body_temp_path /tmp/body;
  proxy_temp_path /tmp/proxy;
  fastcgi_temp_path /tmp/fastcgi;
  uwsgi_temp_path /tmp/uwsgi;
  scgi_temp_path /tmp/scgi;
  server {
    listen 8443 ssl;
    ssl_certificate /tls.pem;
    ssl_certificate_key /tls.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    location = /endohelper/test/index.json {
      alias /mirror/index.json;
      default_type application/json;
      add_header Cache-Control no-store;
    }
    location ~ ^/endohelper/test/(EndoHelper-[0-9a-z.-]+-delta-update\.zip)$ {
      alias /mirror/$1;
      default_type application/zip;
    }
    location / { return 404; }
  }
}
NGINX
chmod 644 nginx.conf tls.pem
uid=$(id -u ehmirror)
# В контейнер монтируются только файлы зеркала и его собственный сертификат.
# Закрытый ключ доступен только процессу раздачи, обновление работает от другого UID.
getent passwd ehmirrorweb >/dev/null || useradd --system --no-create-home --shell /usr/sbin/nologin ehmirrorweb
uid_web=$(id -u ehmirrorweb)
if test "$uid" = "$uid_web"; then exit 1; fi
chown "$uid_web" tls.key
docker run -d --name "$name" --restart unless-stopped --network host --read-only \
    --cap-drop ALL --security-opt no-new-privileges --user "$uid_web:$uid_web" \
    --memory 96m --pids-limit 32 --tmpfs /tmp:rw,noexec,nosuid,size=12m \
    -v "$root/nginx.conf:/etc/nginx/nginx.conf:ro" -v "$root/tls.pem:/tls.pem:ro" \
    -v "$root/tls.key:/tls.key:ro" -v "$root/files:/mirror:ro" \
    --entrypoint nginx nginx:stable-alpine -g 'daemon off;'
curl --noproxy '*' -fsS --retry 5 --retry-connrefused --connect-to "$host:8443:127.0.0.1:8443" \
    --cacert tls.pem "https://$host:8443/endohelper/test/index.json"
echo
echo "Скопируйте $root/compact-server.json рядом с EndoHelper.exe через доверенное соединение."
sha256sum compact-server.json
if [[ "$mode" == --local ]]; then
    echo "Локальные патчи: cd $root && sudo -u ehmirror python3 mirror.py files --local patches"
    exit 0
fi
cat >/etc/systemd/system/endohelper-mirror.service <<'UNIT'
[Unit]
Description=EndoHelper Compact update mirror
After=network-online.target
[Service]
Type=oneshot
User=ehmirror
WorkingDirectory=/opt/endohelper-compact
ExecStart=/usr/bin/python3 mirror.py files
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ReadWritePaths=/opt/endohelper-compact/files
TimeoutStartSec=5min
UNIT
cat >/etc/systemd/system/endohelper-mirror.timer <<'UNIT'
[Unit]
Description=Refresh EndoHelper Compact patches
[Timer]
OnBootSec=90s
OnUnitInactiveSec=10min
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now endohelper-mirror.timer
systemctl start endohelper-mirror.service
echo
cat tls.pem
sha256sum tls.pem

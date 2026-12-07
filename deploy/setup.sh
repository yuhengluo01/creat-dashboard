#!/usr/bin/env bash
# 阿里云一键部署：nginx + 密码保护 + 每 10 分钟从 GitHub 拉最新数据
# 用法（root）:  bash setup.sh <用户名> <密码> [仓库地址]
set -euo pipefail
USER_NAME="${1:?用法: bash setup.sh 用户名 密码 [仓库地址]}"
PASS="${2:?缺密码}"
REPO="${3:-https://github.com/yuhengluo01/creat-dashboard.git}"
DIR=/var/www/creator-dashboard
PORT="${PORT:-8088}"

if command -v apt-get >/dev/null; then
  apt-get update -y && apt-get install -y nginx git openssl
else
  yum install -y nginx git openssl
fi

export GIT_SSH_COMMAND="ssh -o StrictHostKeyChecking=accept-new"
ssh -o StrictHostKeyChecking=accept-new -T git@github.com >/dev/null 2>&1 || true  # 记下 GitHub 主机指纹，之后定时拉取不会卡住

if [ ! -d "$DIR/.git" ]; then
  git clone --depth 1 "$REPO" "$DIR"
else
  git -C "$DIR" pull -q
fi

# 看板有你的后台数据，加一道密码
printf '%s:%s\n' "$USER_NAME" "$(openssl passwd -apr1 "$PASS")" > /etc/nginx/creator-dashboard.htpasswd

CONF_DIR=/etc/nginx/conf.d
cat > "$CONF_DIR/creator-dashboard.conf" <<EOF
server {
    listen $PORT;
    server_name _;
    root $DIR;
    index index.html;
    auth_basic "creator dashboard";
    auth_basic_user_file /etc/nginx/creator-dashboard.htpasswd;
    location ~ /\.git { deny all; }
    location ~ ^/(data/snapshots|data/demo|deploy|scripts|\.github|NOVA\.md|README\.md|config\.json) { deny all; }
    location = /data/dashboard.json { add_header Cache-Control "no-cache"; }
    location /reports/ { default_type "text/plain; charset=utf-8"; }
}
EOF
nginx -t && (systemctl reload nginx || systemctl restart nginx)

# 定时拉取
( crontab -l 2>/dev/null | grep -v creator-dashboard ; \
  echo "*/10 * * * * cd $DIR && timeout 120 git pull -q >/dev/null 2>&1 # creator-dashboard" ) | crontab -

echo "完成：http://<你的服务器公网IP>:$PORT  （记得在阿里云安全组放行 $PORT 端口）"

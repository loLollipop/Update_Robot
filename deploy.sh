#!/bin/bash
# Keep-Alive Monitor - Deployment Script for Linux Servers
# Usage: sudo bash deploy.sh

set -e

INSTALL_DIR="/opt/keep-alive-monitor"
LOG_DIR="/var/log/keep-alive-monitor"
SERVICE_NAME="keep-alive-monitor"
SERVICE_USER="www-data"

echo "=========================================="
echo "Keep-Alive Monitor - 部署脚本"
echo "=========================================="

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "请使用 sudo 运行此脚本"
    exit 1
fi

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "错误: 未检测到 Python 3，请先安装"
    exit 1
fi

echo ""
echo "[1/6] 创建目录结构..."
mkdir -p "$INSTALL_DIR"
mkdir -p "$LOG_DIR"

echo "[2/6] 复制项目文件..."
cp -r ./app.py ./config.json ./requirements.txt "$INSTALL_DIR/"

# Copy results.json if exists, otherwise create empty
if [ -f "./results.json" ]; then
    cp ./results.json "$INSTALL_DIR/"
else
    echo "{}" > "$INSTALL_DIR/results.json"
fi

echo "[3/6] 创建 Python 虚拟环境..."
python3 -m venv "$INSTALL_DIR/venv"
"$INSTALL_DIR/venv/bin/pip" install --upgrade pip
"$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"

echo "[4/6] 设置文件权限..."
chown -R "$SERVICE_USER:$SERVICE_USER" "$INSTALL_DIR"
chown -R "$SERVICE_USER:$SERVICE_USER" "$LOG_DIR"
chmod -R 755 "$INSTALL_DIR"

echo "[5/6] 安装 systemd 服务..."
cp ./keep-alive-monitor.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable "$SERVICE_NAME"

echo "[6/6] 启动服务..."
systemctl restart "$SERVICE_NAME"
sleep 2

# Check service status
if systemctl is-active --quiet "$SERVICE_NAME"; then
    echo ""
    echo "=========================================="
    echo "✅ 部署成功！"
    echo "=========================================="
    echo ""
    echo "服务名称: $SERVICE_NAME"
    echo "安装目录: $INSTALL_DIR"
    echo "日志目录: $LOG_DIR"
    echo ""
    echo "访问地址: http://$(hostname -I | awk '{print $1}'):5000"
    echo ""
    echo "常用命令:"
    echo "  查看状态: sudo systemctl status $SERVICE_NAME"
    echo "  查看日志: sudo journalctl -u $SERVICE_NAME -f"
    echo "  重启服务: sudo systemctl restart $SERVICE_NAME"
    echo "  停止服务: sudo systemctl stop $SERVICE_NAME"
    echo ""
    echo "修改检查间隔:"
    echo "  编辑 $INSTALL_DIR/config.json 中的 interval 字段（单位：秒）"
    echo "  然后重启服务: sudo systemctl restart $SERVICE_NAME"
    echo ""
else
    echo ""
    echo "❌ 服务启动失败，请查看日志:"
    echo "  sudo journalctl -u $SERVICE_NAME -n 50"
    exit 1
fi

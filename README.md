# Keep-Alive Monitor - 服务端部署版

一个轻量级的网站/服务保活监控工具，支持自定义检查间隔，可部署到自己的服务器上。

## ✨ 特性

- 🚀 **自定义保活间隔**：不受 GitHub Actions 5 分钟限制，可设置任意秒数
- 📊 **实时状态面板**：自动刷新的 Web 界面，显示可用率、响应时间等指标
- 🔌 **REST API**：通过 API 添加/删除监控目标，修改配置
- 🐳 **多种部署方式**：支持 Docker、systemd、直接运行
- 📈 **历史记录**：保存最近 500 次检查记录
- 🪶 **轻量级**：只依赖 Flask + requests + gunicorn

## 📁 项目结构

```
Update_Robot/
├── app.py                          # Flask 应用主程序
├── config.json                     # 配置文件（监控目标、间隔等）
├── requirements.txt                # Python 依赖
├── Dockerfile                      # Docker 镜像构建文件
├── docker-compose.yml              # Docker Compose 配置
├── keep-alive-monitor.service      # systemd 服务文件
├── deploy.sh                       # 一键部署脚本
└── README.md
```

## 🚀 部署方式

### 方式一：Docker（推荐）

```bash
# 克隆项目
git clone https://github.com/loLollipop/Update_Robot.git
cd Update_Robot

# 启动服务
docker compose up -d

# 查看日志
docker compose logs -f

# 停止服务
docker compose down
```

访问 `http://your-server-ip:5000` 查看监控面板。

### 方式二：systemd（Linux 服务器）

```bash
# 克隆项目
git clone https://github.com/loLollipop/Update_Robot.git
cd Update_Robot

# 一键部署
sudo bash deploy.sh
```

部署脚本会自动：
1. 复制文件到 `/opt/keep-alive-monitor`
2. 创建 Python 虚拟环境并安装依赖
3. 安装并启动 systemd 服务
4. 设置开机自启

### 方式三：直接运行（开发/测试）

```bash
# 安装依赖
pip install -r requirements.txt

# 直接启动
python app.py
```

## ⚙️ 配置

编辑 `config.json`：

```json
{
  "targets": [
    {
      "name": "我的网站",
      "url": "https://example.com"
    }
  ],
  "interval": 60,
  "timeout": 10,
  "host": "0.0.0.0",
  "port": 5000
}
```

| 字段 | 说明 | 默认值 |
|------|------|--------|
| `targets` | 监控目标列表 | `[]` |
| `interval` | 检查间隔（秒），最小 10 秒 | `60` |
| `timeout` | 请求超时时间（秒） | `10` |
| `host` | 监听地址 | `0.0.0.0` |
| `port` | 监听端口 | `5000` |

### 环境变量（可覆盖配置）

| 变量 | 说明 |
|------|------|
| `MONITOR_INTERVAL` | 检查间隔（秒） |
| `MONITOR_PORT` | 监听端口 |
| `MONITOR_HOST` | 监听地址 |

## 🔌 API 接口

### 查询状态
```bash
curl http://localhost:5000/api/status
```

### 获取监控目标列表
```bash
curl http://localhost:5000/api/targets
```

### 添加监控目标
```bash
curl -X POST http://localhost:5000/api/targets \
  -H "Content-Type: application/json" \
  -d '{"name": "我的服务", "url": "https://my-service.com"}'
```

### 删除监控目标
```bash
curl -X DELETE http://localhost:5000/api/targets/https://my-service.com
```

### 获取/更新配置
```bash
# 获取
curl http://localhost:5000/api/config

# 更新检查间隔为 30 秒
curl -X PUT http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"interval": 30}'
```

### 健康检查
```bash
curl http://localhost:5000/health
```

## 🛠️ 常用命令

### Docker 部署
```bash
docker compose ps              # 查看状态
docker compose logs -f         # 查看日志
docker compose restart         # 重启服务
docker compose down            # 停止服务
```

### systemd 部署
```bash
sudo systemctl status keep-alive-monitor    # 查看状态
sudo systemctl restart keep-alive-monitor   # 重启服务
sudo journalctl -u keep-alive-monitor -f    # 查看日志
```

## 🔒 反向代理（可选）

使用 Nginx 反向代理 + HTTPS：

```nginx
server {
    listen 80;
    server_name monitor.your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🖥️ Zo Computer 保活模式

如果你是 Zo Computer 免费版用户，可以在 Zo 内部运行保活脚本：

### 原理

Zo 免费版会检测系统空闲状态，空闲后自动休眠。此脚本通过定期模拟系统活动来防止休眠：
- CPU 活动（哈希计算）
- 磁盘 I/O（临时文件读写）
- 网络活动（DNS 查询）
- 内存活动（分配/释放）
- 子进程（轻量 subprocess）

### 在 Zo 中部署

```bash
# 1. 克隆项目到 Zo
git clone https://github.com/loLollipop/Update_Robot.git
cd Update_Robot

# 2. 使用 screen 后台运行（推荐）
screen -dmS keepalive python3 keep_alive_zo.py

# 或者使用 nohup
nohup python3 keep_alive_zo.py > /dev/null 2>&1 &

# 3. 查看运行状态
screen -r keepalive        # 进入 screen 会话
# Ctrl+A, D 退出 screen
```

### 参数说明

```bash
# 默认 30 秒执行一次保活
python3 keep_alive_zo.py

# 自定义间隔（20 秒）
python3 keep_alive_zo.py --interval 20

# 同时开启 HTTP 健康检查端口（默认 8080）
# 可配合外部 UptimeRobot 做双保险
python3 keep_alive_zo.py --port 8080

# 不启动 HTTP 服务
python3 keep_alive_zo.py --no-server
```

### 配合外部监控（双保险）

1. 在 Zo 里运行 `keep_alive_zo.py`（内部保活）
2. 把 Zo 暴露的服务端口配到 UptimeRobot 或本项目的 `config.json`（外部唤醒）

### ⚠️ 注意事项

- **不保证 100% 有效**：Zo 可能会更新休眠策略，平台级休眠可能无法完全绕过
- **如果无效**：说明 Zo 的休眠是平台强制执行的，唯一解决方案是升级到 Basic 计划（$18/月，Always-on）
- **资源消耗极低**：脚本设计为轻量级，不会影响你的正常服务

## 📝 版本说明

- **v2.0** - 服务端部署版（当前）
  - Flask Web 服务 + REST API
  - Docker / systemd 支持
  - 自定义检查间隔（秒级）
  - Zo Computer 专用保活脚本

- **v1.0** - GitHub Actions 版
  - 仅支持 5 分钟最小间隔

## 📄 License

MIT

# Keep-Alive Monitor (保活机器人)

一个轻量级的网站保活/在线监控工具,类似于 UptimeRobot。通过 GitHub Actions 定时发送 HTTP 请求,保持目标服务在线,同时记录可用性数据。

## 功能特性

- 定时向配置的 URL 发送 HTTP GET 请求,防止服务休眠
- 记录响应状态码、响应时间和检查时间戳
- 自动计算各服务的可用性百分比
- 生成简洁美观的 HTML 状态页面
- 通过 GitHub Actions 自动运行,无需自建服务器
- 仅使用 Python 标准库,无需安装任何第三方依赖

## 项目结构

```
Update_Robot/
├── keep_alive.py          # 核心保活脚本
├── status.py              # 状态页面生成器
├── config.json            # 监控目标配置文件
├── results.json           # 监控结果数据(自动生成)
├── status.html            # 状态页面(自动生成)
├── requirements.txt       # 依赖说明
├── LICENSE                # 开源协议
└── .github/
    └── workflows/
        └── keep_alive.yml # GitHub Actions 工作流
```

## 快速开始

### 1. 配置监控目标

编辑 `config.json` 文件,添加需要监控的 URL:

```json
{
  "targets": [
    {
      "name": "My Website",
      "url": "https://example.com"
    },
    {
      "name": "My API",
      "url": "https://api.example.com/health"
    }
  ],
  "interval": 300,
  "timeout": 10
}
```

配置说明:

| 字段 | 说明 | 默认值 |
|------|------|--------|
| `targets` | 监控目标列表 | - |
| `targets[].name` | 目标名称(用于显示) | - |
| `targets[].url` | 目标 URL | - |
| `interval` | 本地运行时的检查间隔(秒) | 300 |
| `timeout` | 请求超时时间(秒) | 10 |

### 2. 部署到 GitHub Actions

1. Fork 本仓库或将代码推送到你的 GitHub 仓库
2. 确保仓库的 Actions 功能已启用
3. GitHub Actions 会按照 cron 表达式自动运行(每5分钟一次)
4. 也可以在 Actions 页面手动触发运行

### 3. 查看状态

每次运行后,会自动生成:
- `results.json` - 详细的监控结果数据
- `status.html` - 可视化状态页面

你可以通过 GitHub Pages 托管 `status.html` 来公开展示状态页面。

## 本地运行

```bash
# 单次检查(CI 模式)
CI=true python keep_alive.py

# 持续运行模式
python keep_alive.py

# 生成状态页面
python status.py
```

## 工作原理

1. **定时触发**: GitHub Actions 按照 cron 表达式(每5分钟)触发工作流
2. **发送请求**: `keep_alive.py` 读取 `config.json` 中的目标列表,依次发送 HTTP GET 请求
3. **记录结果**: 将每次检查的状态码、响应时间、时间戳记录到 `results.json`
4. **计算可用性**: 基于历史检查记录计算每个目标的可用性百分比
5. **生成报告**: `status.py` 读取结果数据,生成 HTML 状态页面
6. **提交更新**: 工作流自动将更新后的结果和状态页面提交到仓库

## 适用场景

- 保持 Render、Heroku 等平台的免费服务不休眠
- 监控个人网站或 API 的可用性
- 定时检查第三方服务的健康状态
- 简单的 uptime 监控需求

## 注意事项

- GitHub Actions 的 cron 调度可能有几分钟的延迟,这是正常现象
- 免费账户的 Actions 运行时间有限额,请合理设置检查频率
- 监控结果保留最近 100 条记录,避免文件过大

## 许可证

本项目采用 MIT 许可证开源,详见 [LICENSE](LICENSE) 文件。

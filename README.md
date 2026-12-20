# Z

一款手机优先、融合泥塑文化的 IP 陪伴自律 PWA。新版按照五页结构重新搭建：

- 待办：红帽清单小黑猫负责每日任务
- 番茄：时钟太空机器人负责 25 分钟番茄钟和 5 分钟休息
- 打卡：发芽泥塑种子团子负责每日打卡浇水与连续天数
- 思政：青年大学习、易班优课、团日主题学习打卡
- 社交：机甲火箭小飞鱼负责好友 PK 和自律小队入口
- 我的：夜光蒙面幽灵小猫负责养成、星光能量、装扮、盲盒和海报

## 运行方式

```bash
python server.py 8000
```

然后打开：

```text
http://127.0.0.1:8000/z2.html
```

也可以打开 `http://127.0.0.1:8000/index.html`。`server.py` 绑定 `0.0.0.0`，手机与电脑同一 Wi-Fi 时，可访问电脑局域网地址。

运营后台地址：

```text
http://127.0.0.1:8000/admin.html
```

泥塑文化科普页面：

```text
http://127.0.0.1:8000/clay-culture.html
```

本地验证：

```bash
python -m unittest tests.test_integration -v
python -m tests.browser_smoke
```

`tests.browser_smoke` 需要本机已安装 Playwright 浏览器，仅用于界面回归验证。

## 泥塑主题

- 9 个吉祥物已统一重绘为不同姿态的泥塑造型，保留原有物种、识别道具、配色和低落/蓄力/高光三态设定
- 全站通过 `clay-theme.css` 加入陶土配色、手塑印章、手作纹理和泥塑感组件
- 新增 `clay-culture.html` 泥塑文化科普页面，包含源流、四步工序、地域流派、吉祥色彩、九只泥塑 IP 展示和互动小测验
- 新增 `assets/clay-culture-hero.png` 主视觉，由 `scripts/render_clay_hero.py` 基于当前泥塑吉祥物渲染生成
- PWA 图标、manifest、Service Worker 缓存清单均已同步更新

## 开发与验收证据

需求、设计、开发日志、测试部署记录和代码截图统一放在：

```text
docs/
```

入口文档为 `docs/README.md`。验收测试账号由以下脚本生成，统一以 `acceptance01` 至 `acceptance06` 命名：

```bash
python -m scripts.seed_acceptance_data --base-url http://127.0.0.1:8000
```

## 账号系统

- 注册/登录接口由 `server.py` 提供：`/api/auth/register`、`/api/auth/login`、`/api/state`
- 密码使用 PBKDF2 加盐哈希保存；服务端只保存会话令牌的 SHA-256 摘要，不保存明文令牌
- 用户成长数据存入 SQLite `data/z.sqlite3`，并在浏览器本地缓存，支持离线打开
- 首次启动会自动导入旧版 `data/users.json`、`data/sessions.json` 和 `data/states/*.json`，原文件保留不动
- 登录接口带失败次数限制；账号被管理员停用后，现有会话会立即失效
- 账号和数据库位于 `data/`，需要备份时直接复制该目录
- 手机原生打包后，如果账号服务部署在远程服务器，请在页面脚本前设置 `window.Z_API_BASE = "https://你的域名"`，例如 `z2.html` 里的 `<script>window.Z_STORAGE_KEY = "z-clean-v1";</script>` 附近

## 运营后台

- 后台页面：`/admin.html`，接口前缀：`/api/admin/`
- 支持查看注册用户和成长数据、搜索筛选、停用/恢复账号、重置用户密码、删除用户、查看操作日志和修改管理员密码
- 支持统计用户端页面访问：今日浏览、今日访客、7 日汇总和近 14 天趋势
- 流量图表只展示真实页面访问统计，不包含后台与静态资源请求，也不会生成模拟数据
- 首次启动时如果没有管理员账号：
  - 设置了 `Z_ADMIN_PASSWORD`：使用 `Z_ADMIN_USERNAME`（默认 `admin`）和该密码创建管理员
  - 未设置 `Z_ADMIN_PASSWORD`：自动生成随机密码，写入 `data/admin_bootstrap.txt` 并输出到启动终端
- 随机初始密码首次登录后必须在“账号安全”中修改；修改成功后 `admin_bootstrap.txt` 会自动删除
- 管理员密码至少 10 位，管理员会话默认 12 小时失效

常用环境变量：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `PORT` | `8000` | HTTP 端口 |
| `Z_HOST` | `0.0.0.0` | `server.py` 监听地址 |
| `Z_DATA_DIR` | `./data` | SQLite、备份和初始管理员文件目录 |
| `Z_ADMIN_USERNAME` | `admin` | 首次创建的管理员账号 |
| `Z_ADMIN_PASSWORD` | 自动生成 | 首次创建的管理员密码，至少 10 位 |
| `Z_SESSION_TTL_DAYS` | `30` | 用户登录有效天数 |
| `Z_ADMIN_SESSION_TTL_HOURS` | `12` | 管理员登录有效小时数 |
| `Z_TRUST_PROXY` | 未开启 | 设为 `1` 时读取反向代理的 `X-Forwarded-For` |
| `Z_ALLOWED_ORIGINS` | `*` | 用户端 API 跨域白名单，逗号分隔 |
| `Z_ADMIN_ORIGINS` | 空 | 后台 API 跨域白名单，逗号分隔；同域访问不需要设置 |
| `Z_STATS_OFFSET_MINUTES` | `480` | 访问统计按哪个时区切日，默认北京时间 UTC+8 |

## 手机安装

当前已补齐 PWA 图标、Manifest 和 Service Worker。手机安装方式：

- Android：用 Chrome 打开页面，菜单里选择「安装应用」或「添加到主屏幕」
- iPhone/iPad：用 Safari 打开页面，点分享按钮，选择「添加到主屏幕」
- 生产环境手机安装建议走 HTTPS；局域网本地测试可以直接访问电脑的 `http://192.168.x.x:8000/z2.html`

## 打包为手机 App

项目已提供 Capacitor 脚手架，打包 Android 需要先安装 Node.js 和 Android Studio：

```bash
npm install
npx cap add android
npx cap sync
npx cap open android
```

在 Android Studio 中连接手机或开启模拟器后即可生成 APK。iOS 打包需要 macOS 和 Xcode：

```bash
npx cap add ios
npx cap sync
npx cap open ios
```

## 正式上线

项目已经准备好 `Procfile`、`Dockerfile`、`render.yaml` 和 `railway.toml`，可以部署到支持 Python 的托管平台。

最省事的路线是 GitHub + Railway 或 Render：

1. 把这个项目推送到 GitHub 仓库
2. 在 Railway 或 Render 中导入该仓库
3. 启动命令使用 `python server.py $PORT`
4. 给服务挂载持久化磁盘，并把环境变量 `Z_DATA_DIR` 指向挂载目录
5. 部署完成后，把 `window.Z_API_BASE` 设置为正式域名，或让前端与后端同域访问

账号数据默认写入 `data/`。云平台如果使用临时文件系统，重启后数据会丢失，所以正式部署必须配置持久化磁盘或对象存储。

## 无需绑卡：PythonAnywhere

如果不想填信用卡，可以使用 PythonAnywhere 免费账号：

1. 在 PythonAnywhere 用邮箱注册
2. 打开 Bash 控制台，执行：

```bash
git clone https://github.com/yiwen-forge/z-discipline-app.git
```

3. 进入 Web 页，新建 Web App，选 `Manual configuration` + Python 3.12
4. 源码目录填 `/home/你的用户名/z-discipline-app`
5. WSGI 入口配置为 `/var/www/用户名_pythonanywhere_com_wsgi.py`，并确保将项目目录加入 `sys.path` 后导入 `wsgi.application`
6. 建议把持久化数据目录放在项目目录外，例如 `/home/你的用户名/z-data`，并设置 `Z_DATA_DIR`
7. 设置 `Z_TRUST_PROXY=1`，便于真实客户端 IP 与访问统计
8. 建议首次部署后立即登录后台修改随机生成的初始管理员密码
9. 点击 Reload

项目已包含 `wsgi.py`，可直接在 PythonAnywhere 上运行。

## 发布状态

```text
v2.1.0 GitHub Release:
https://github.com/yiwen-forge/z-discipline-app/releases/tag/v2.1.0

公网用户端:
https://zclay2026.pythonanywhere.com/z2.html

泥塑文化科普:
https://zclay2026.pythonanywhere.com/clay-culture.html

运营后台:
https://zclay2026.pythonanywhere.com/admin.html

健康检查:
https://zclay2026.pythonanywhere.com/api/health
```

旧版 `https://Wynne.pythonanywhere.com/z2.html` 已失效并返回 404。当前 v2.1.0 已部署在 PythonAnywhere 免费账户 `zclay2026`，使用 Python 3.12、自动续期 HTTPS 证书和独立持久化数据目录 `/home/zclay2026/z-data`。

## 当前边界

- 好友 PK 为本地模拟
- 自律小队、21 天挑战赛、云端自习室需要后端和实时服务
- 当前 9 个吉祥物已统一为泥塑风格 SVG 素材，后续可在同一造型规范下替换为 3D PNG
- 账号系统已同时支持本地 `server.py` 与 PythonAnywhere 公网部署；短信验证码、支付、独立域名与备案、企业级监控备份仍需后续接入

## 完整设计文档

产品架构、数据表、IP 规范、UniApp 工程说明位于：

```text
outputs/star-cat-app-docs/
```

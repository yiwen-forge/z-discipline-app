# Z

一款手机优先的 IP 陪伴自律 PWA。新版按照五页结构重新搭建：

- 待办：红帽清单小黑猫负责每日任务
- 番茄：时钟太空机器人负责 25 分钟番茄钟和 5 分钟休息
- 打卡：发芽羊毛毡种子团子负责每日打卡浇水与连续天数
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

## 账号系统

- 注册/登录接口由 `server.py` 提供：`/api/auth/register`、`/api/auth/login`、`/api/state`
- 密码使用 PBKDF2 哈希保存，不会明文写入 `localStorage`
- 登录后的成长数据会保存到 `data/states/`，并在浏览器本地缓存，支持离线打开
- 账号和用户数据文件位于 `data/`，需要备份时直接复制该目录
- 手机原生打包后，如果账号服务部署在远程服务器，请在页面脚本前设置 `window.Z_API_BASE = "https://你的域名"`，例如 `z2.html` 里的 `<script>window.Z_STORAGE_KEY = "z-clean-v1";</script>` 附近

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
5. WSGI 配置文件填 `/home/你的用户名/z-discipline-app/wsgi.py`
6. 环境变量 `Z_DATA_DIR` 填 `/home/你的用户名/z-discipline-app/data`
7. 点击 Reload

项目已包含 `wsgi.py`，可直接在 PythonAnywhere 上运行。

## 当前线上地址

```text
https://Wynne.pythonanywhere.com/z2.html
```

## 当前边界

- 好友 PK 为本地模拟
- 自律小队、21 天挑战赛、云端自习室需要后端和实时服务
- 当前吉祥物使用统一 SVG 素材，后续可替换为 AI 生成的 3D PNG
- 账号系统已接入本地 `server.py`，短信验证码、云托管、跨设备实时同步仍需接入第三方服务

## 完整设计文档

产品架构、数据表、IP 规范、UniApp 工程说明位于：

```text
outputs/star-cat-app-docs/
```

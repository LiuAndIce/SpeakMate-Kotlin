# 语伴 SpeakMate

**把英语放进真实情景，一句一句练到敢开口。**

SpeakMate 是一个 Kotlin Android 口语陪练课程项目，同时提供可在浏览器体验的交互版本。选择咖啡馆、机场、餐厅、酒店或职场情景，用英语和角色持续对话，查看中文纠错建议，收藏新表达，并在学习报告中回顾练习。网页和 Android 各自保存在本地的学习记录互不同步。

**官网：** <https://speakmate.qirin.love/> · **Android 1.1.0：** [下载签名 APK](https://github.com/LiuAndIce/SpeakMate-Kotlin/releases/latest/download/SpeakMate-v1.1.0.apk) · **所有版本：** [Releases](https://github.com/LiuAndIce/SpeakMate-Kotlin/releases)

![语伴网页情景练习首页](docs/screenshots/home.png)

## 能做什么

| 练习流程 | 当前实现 |
| --- | --- |
| 选择情景 | 6 个生活、旅行和职场情景，标注角色与参考等级 |
| 进行对话 | DeepSeek 在线多轮陪练，或有限规则的本地示例模式 |
| 看反馈 | 下一句情景回复、中文建议、改进表达和词汇采集 |
| 反复巩固 | 表达本搜索、掌握标记、朗读与历史对话 |
| 追踪进度 | 今日和近七天的轮次、纠错及学习报告 |
| 语音练习 | Android 系统语音识别与朗读；浏览器语音输入取决于浏览器支持 |

![情景对话与逐句反馈](docs/screenshots/chat.png)

会员和付费流程仅为**本地课程模拟**，不产生真实扣款。网页本地账户不等于云端账户；在线 AI 使用单独的站点访问口令。语音跟读使用识别文字相似度，不是专业发音评测。

## 快速体验

手机安装 APK 需要 Android 8.0 或以上；系统可能要求允许浏览器安装下载的应用。已安装课程调试 APK 的设备因签名不同，需要先卸载调试版，**卸载会删除该应用的本地学习记录**。从此正式版起，后续版本必须沿用同一发布签名才能覆盖升级。

Windows 使用官网即可。在 Edge 或 Chrome 的地址栏/菜单中选择“安装语伴 SpeakMate”，可作为独立窗口使用；这是可安装网页应用，需要浏览器运行环境，**没有单独的 Windows `.exe`**。网页本地账户和 Android 账户数据不互通。

需要 Node.js 22 或以上。仓库根目录运行：

```bash
node server/server.mjs
```

打开 <http://127.0.0.1:8765>，点击“先体验一下”，在个人中心选择**本地示例练习**，即可无需密钥体验完整页面流程。Windows 也可双击 `启动预览.cmd`，它使用端口 `8766`。网页需要通过本地服务打开，不要直接打开 HTML 文件。

在线模式需要自行在服务器上配置 DeepSeek API Key 和本站访问口令。复制 `server/service.env.example` 到仓库外的私有路径，填写配置，再通过 `SPEAKMATE_ENV` 环境变量指定该文件；密钥不要放入网页、APK 或 Git。部署步骤见 [服务器部署说明](docs/服务器部署.md)。公开站点必须使用 HTTPS、实际 `PUBLIC_ORIGIN` 和 `LOCAL_AUTO_AUTH=false`。

## Android 构建

用 Android Studio 打开 `android/`，准备 JDK 17、Android SDK 34 和 Build Tools 34.0.0。支持 Android 8.0（API 26）及以上。命令行构建：

```powershell
cd android
.\gradlew.bat testDebugUnitTest assembleDebug lintDebug
```

新账户预填官网代理地址和 `deepseek-flash`，默认使用本地示例。使用在线服务时，在“我的 → 配置 AI 服务”填写**本站访问口令**并启用真实 API；口令由站点管理者提供。不要把 DeepSeek 官方 API Key 配进客户端。真机语音识别、朗读及在线对话仍取决于设备服务和网络环境。

发布签名通过 `SPEAKMATE_KEYSTORE`、`SPEAKMATE_STORE_PASSWORD`、`SPEAKMATE_KEY_ALIAS`、`SPEAKMATE_KEY_PASSWORD` 环境变量提供，再运行 `assembleRelease`。密钥文件和密码必须离开公开仓库妥善备份；遗失后无法用同一包名覆盖升级已安装的正式版。

## 项目结构

```text
android/    Kotlin Android 应用、领域逻辑和单元测试
preview/    无前端依赖的网页交互版本
server/     Node.js 服务、接口校验和测试
deploy/     systemd、Nginx 配置示例
docs/       部署、接口协议与演示说明
tools/      本地预览和验证脚本
```

服务端代理固定情景提示，校验输入与模型返回，限制请求频率、每日额度和并发数。当前的授权会话及额度计数只保存在内存，适合小规模演示；多实例或长期开放服务需要持久化计数与更完整的用户鉴权。更多接口细节见 [API 说明](docs/API接入与待办.md)。

## 验证与维护

服务端测试：`cd server && npm test`。网页交互检查脚本：`python tools/check_preview.py`（需要 Playwright 及浏览器，先启动本地服务）。Android 构建命令见上文。修改网页后请同时检查窄屏布局和演示账户流程；修改代理协议后请检查 Android 与网页两端。

这是课程项目的源码仓库。报告、安装包、打包交付物和私有服务配置不纳入公开源码。已部署站点的具体地址和运行状态应由部署者单独确认；本仓库的示例配置不会自动更新线上实例。

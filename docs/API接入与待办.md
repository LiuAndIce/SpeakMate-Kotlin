# API 接入与后续待办

2026 年 12 月 3 日已使用用户提供的官方密钥查询 DeepSeek 模型列表，实际返回 `deepseek-flash` 与 `deepseek-v4-pro`，本项目采用 `deepseek-flash`。官方请求地址为 `https://api.deepseek.com/chat/completions`。

网页通过同源 `/api/chat/completions` 调用本站后端，后端固定请求官方地址；密钥只存于 `.secrets/service.env`，不返回给网页。AI 访问口令与官方密钥分开。公开部署时关闭本机自动授权，设置实际 HTTPS 域名。

真实网页验证见 `artifacts/DeepSeek联调结果.json`。后台鉴权、格式错误、限流与超时使用受控替身验证，避免人为造成模型计费和服务限流。

## 仍需要补齐

- [ ] 确认已部署站点的最终访问域名、HTTPS 和当前运行版本，并记录实际部署流程。
- [ ] Android“我的 → 配置 AI 服务”填写 `https://实际域名/api/chat/completions`、本站 AI 访问口令、`deepseek-flash`，启用真实 API。
- [ ] Android 手机验证连续三轮对话、词汇采集、网络失败及重试。
- [ ] 实机验证语音授权、英语识别、TTS、跟读与进程终止后的数据恢复。
- [ ] 补齐报告姓名、学号和班级，补充 Android 实机截图。

## 本站代理协议

网页先向 `/api/session` 提交 `{"code":"本站访问口令"}`，成功后获得 HttpOnly 会话 Cookie，有效期 12 小时。Android 使用 `Authorization: Bearer <本站访问口令>`。这两种方式都不会传输官方模型密钥。

请求：`POST /api/chat/completions`，`Content-Type: application/json`。

```json
{
  "scene": "cafe",
  "level": "A2",
  "messages": [
    {"role": "assistant", "content": "Welcome! What can I get for you?"},
    {"role": "user", "content": "I'd like a coffee, please."}
  ]
}
```

后端校验情景 ID、消息角色、输入长度与上下文数量，丢弃客户端系统提示并重建陪练提示。历史助手回复按完整 JSON 结构发送，保留已有中文反馈，避免多轮 JSON 模式出现纯空白回复或缺少字段。模型固定使用服务端配置，启用 JSON 输出、关闭深度思考、最多输出 1000 token。响应是兼容 Chat Completions 的 `choices[0].message.content`；content 内是以下对象的 JSON 字符串：

```json
{
  "reply": "What size would you like?",
  "explanation": "这句话表达清楚且礼貌。",
  "improved": "I'd like a coffee, please.",
  "corrected": false,
  "vocabulary": [{"expression": "to go", "meaning": "外带"}]
}
```

这段是结构示例，实测结果以随附联调记录为准。`corrected` 只标记语法或用词错误，不把单纯更礼貌的表达一律算作语法错误。

## 异常与凭证

服务端模型请求超时 45 秒、网页等待上限 55 秒、Android 读取超时 60 秒。鉴权失败、额度不足、超时及非法响应分别给出提示；失败不增加成功练习轮数、不回退本地示例。浏览器保留输入供重试。

Android 新账户三项配置仍为空，部署后必须填写；APK 不内置官方密钥。Android 保存的是本地私有配置，当前没有 Keystore 加密，因此建议只填写本站访问口令。若直接对接其他兼容模型协议，可改回官方完整请求地址，但不应将服务端共享密钥随 APK 分发。

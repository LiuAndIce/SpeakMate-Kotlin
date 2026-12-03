from pathlib import Path
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".tools/python"))
from playwright.sync_api import sync_playwright, expect

results = []
base = os.environ.get("SPEAKMATE_URL", "http://127.0.0.1:8766")

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True, channel="chrome")
    context = browser.new_context(viewport={"width": 1440, "height": 1040})
    page = context.new_page()
    errors = []
    calls = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: calls.append(request.post_data or "") if "/api/chat/completions" in request.url else None)
    page.goto(base, wait_until="networkidle")
    expect(page.locator(".mode")).to_contain_text("已连接")
    page.locator("#demo").click()
    page.locator('[data-scene="cafe"]').first.click()
    prompts = ["Yesterday I go to a coffee shop.", "I'd like a medium oat milk latte, please.", "Can you repeat my drink order before I pay?"]
    for index, prompt in enumerate(prompts):
        page.locator("#message").fill(prompt)
        with page.expect_response("**/api/chat/completions", timeout=65000) as pending:
            page.locator("#send-form button").click()
        assert pending.value.status == 200, pending.value.text()
        expect(page.locator(".message.user")).to_have_count(index + 1, timeout=65000)
        expect(page.locator("#message")).to_be_enabled()
    messages = page.evaluate("current().sessions.at(-1).messages")
    generated = [message for message in messages if message.get("source") == "deepseek"]
    assert len(generated) == 3
    assert generated[0]["feedback"]["corrected"] is True
    assert "went" in generated[0]["feedback"]["improved"].lower()
    last = generated[-1]["text"].lower()
    assert all(word in last for word in ["medium", "oat", "latte"]), last
    assert len(json.loads(calls[2])["messages"]) == 6
    results.append({"name": "DeepSeek 三轮真实对话、过去时纠错及饮品订单上下文", "result": "通过"})
    page.locator("#toast").wait_for(state="hidden")
    page.screenshot(path=str(ROOT / "artifacts/screenshots/08-deepseek-chat.png"), full_page=True)
    page.route("**/api/chat/completions", lambda route: route.fulfill(status=503, content_type="application/json", body='{"error":"测试服务暂时不可用，请重试。"}'))
    page.locator("#message").fill("Thank you! How much is it?")
    page.locator("#send-form button").click()
    expect(page.locator("#toast")).to_contain_text("暂时不可用")
    expect(page.locator("#message")).to_have_value("Thank you! How much is it?")
    expect(page.locator(".message.user")).to_have_count(3)
    results.append({"name": "失败时保留输入、不增加成功轮数、不回退示例", "result": "通过"})
    page.unroute("**/api/chat/completions")
    page.locator("#send-form button").click()
    expect(page.locator(".message.user")).to_have_count(4, timeout=65000)
    results.append({"name": "失败后重试真实 API 成功且无重复消息", "result": "通过"})
    page.locator('.nav [data-page="words"]').click()
    assert page.locator(".word-card").count() > 0
    results.append({"name": "真实模型词汇自动采集", "result": "通过"})
    page.locator('.nav [data-page="profile"]').click()
    assert page.locator('[name="key"]').count() == 0
    storage = page.evaluate("JSON.stringify(localStorage)")
    key = re.search(r"^DEEPSEEK_API_KEY=(.+)$", (ROOT / ".secrets/service.env").read_text(), re.M).group(1)
    assert key not in storage and key not in page.content() and all(key not in call for call in calls)
    results.append({"name": "网页、浏览器存储和请求均不含官方密钥", "result": "通过"})
    page.locator('[name="mode"]').select_option("local")
    page.locator("#ai-service-form button").click()
    expect(page.locator(".mode")).to_contain_text("本地示例")
    results.append({"name": "可显式切换本地示例模式", "result": "通过"})
    assert not errors, errors
    results.append({"name": "真实 API 流程无浏览器脚本异常", "result": "通过"})
    browser.close()

output = {"date": "2026-12-03", "model": "deepseek-flash", "passed": len(results), "checks": results, "errors": errors, "scope": "本机网页到本站后端到 DeepSeek 官方；Android 真机与公网服务器尚未验收"}
(ROOT / "artifacts/DeepSeek联调结果.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(output, ensure_ascii=False))

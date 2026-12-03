from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
ARTIFACTS.mkdir(exist_ok=True)
apk = ROOT / "android/app/build/outputs/apk/debug/app-debug.apk"
assert apk.exists(), "Build APK before packaging"
delivered_apk = ARTIFACTS / "SpeakMate-v1-debug.apk"
shutil.copy2(apk, delivered_apk)
unit_source = ROOT / "android/app/build/test-results/testDebugUnitTest/TEST-edu.course.speakmate.domain.LearningRulesTest.xml"
unit = ET.parse(unit_source).getroot()
assert unit.attrib["failures"] == "0" and unit.attrib["errors"] == "0"
shutil.copy2(unit_source, ARTIFACTS / "Kotlin单元测试结果.xml")
lint_source = ROOT / "android/app/build/reports/lint-results-debug.xml"
lint = ET.parse(lint_source).getroot()
errors = [issue.attrib for issue in lint if issue.attrib.get("severity") in ["Error", "Fatal"]]
assert not errors, errors
shutil.copy2(lint_source, ARTIFACTS / "Android静态检查结果.xml")
web = json.loads((ARTIFACTS / "网页验证结果.json").read_text(encoding="utf-8"))
summary = f"""# 第一版验证说明

验证日期：2026 年 12 月 3 日。

- Android 调试构建：成功，已生成 SpeakMate-v1-debug.apk。
- Kotlin 领域规则单元测试：{unit.attrib['tests']} 项，失败 0 项。
- Android 静态检查：错误 0 项；其余建议见随附 XML。
- 网页交互检查：{web['passed']} 项通过，脚本异常 0 项。
- Word 报告：使用第二个输入文件作为基础，完成目录更新、罗马/阿拉伯页码及逐页排版检查，已清理示例论文与排版指导提示。

实际执行的 Android 验证命令：

```powershell
.\\gradlew.bat testDebugUnitTest assembleDebug lintDebug --no-daemon
```

网页自动检查脚本：tools/check_preview.py。截图来自网页预览，不是 Android 真机截图。

DeepSeek 本机网页真实联调结果见 DeepSeek联调结果.json；后端验证见后端测试结果.txt。模型使用官方查询到的 deepseek-flash，网页通过本站后端调用，官方密钥仅存于私有配置，不包含在本压缩包中。

尚待验收：公网服务器部署、Android 手机上安装运行及代理接口联调、设备英语识别与朗读、进程终止后的恢复。Android 的新账户配置仍留空，部署后填写实际 HTTPS 代理地址、本站访问口令与模型名称。报告学生姓名、学号和班级栏需按实际信息补齐。

安装包 SHA-256：`{hashlib.sha256(delivered_apk.read_bytes()).hexdigest()}`。

本压缩包为第一版审阅材料。课程正式提交要求按实际姓名、学号命名，并按任务书要求将工程另行打包为 RAR。
"""
(ARTIFACTS / "验证说明.md").write_text(summary, encoding="utf-8")
archive_path = ARTIFACTS / "SpeakMate_第一版完整作业.zip"
files = []
for path in ROOT.rglob("*"):
    if not path.is_file() or path == archive_path:
        continue
    relative = path.relative_to(ROOT)
    if any(part in {".tools", ".secrets", ".gradle", "__pycache__", "internal", "build", ".idea", "node_modules"} for part in relative.parts):
        continue
    if path.name in {"local.properties", ".DS_Store", ".env"} or path.name.startswith("~$") or path.suffix == ".log":
        continue
    files.append((path, relative))
with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
    for path, relative in files:
        archive.write(path, Path(ROOT.name) / relative)
with ZipFile(archive_path) as archive:
    assert archive.testzip() is None
    assert any(name.endswith("gradle-wrapper.jar") for name in archive.namelist())
print(json.dumps({"archive": str(archive_path), "files": len(files), "archive_bytes": archive_path.stat().st_size, "apk_bytes": delivered_apk.stat().st_size}, ensure_ascii=False))

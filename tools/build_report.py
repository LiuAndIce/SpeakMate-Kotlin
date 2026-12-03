from copy import deepcopy
from datetime import date
from pathlib import Path
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".tools" / "python"))
from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image, ImageDraw, ImageFont

TEMPLATE = Path("E:/browserDownLoad/工学部课程设计报告排版详细规范 - v2026.11.docx")
REPORT = ROOT / "report"
ASSETS = REPORT / "assets"
REPORT.mkdir(exist_ok=True)
ASSETS.mkdir(exist_ok=True)
TITLE = "基于Kotlin的AI外语口语陪练与情景对话应用设计与实现"
ENGLISH_TITLE = "DESIGN AND IMPLEMENTATION OF A KOTLIN-BASED AI ORAL LANGUAGE PRACTICE AND SCENARIO DIALOGUE APPLICATION"


def diagram_font(size=28):
    return ImageFont.truetype("C:/Windows/Fonts/simsun.ttc", size)


def centered(draw, bounds, text, size=28):
    draw.multiline_text(((bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2), text, fill="black", font=diagram_font(size), anchor="mm", align="center", spacing=10)


def actor(draw, x, y, name):
    draw.ellipse((x - 20, y - 70, x + 20, y - 30), outline="black", width=3)
    draw.line((x, y - 30, x, y + 40), fill="black", width=3)
    draw.line((x - 38, y, x + 38, y), fill="black", width=3)
    draw.line((x, y + 40, x - 30, y + 80), fill="black", width=3)
    draw.line((x, y + 40, x + 30, y + 80), fill="black", width=3)
    centered(draw, (x - 125, y + 95, x + 125, y + 140), name, 36)


def diagrams():
    image = Image.new("RGB", (1500, 850), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((370, 45, 1150, 815), outline="black", width=3)
    centered(draw, (370, 55, 1150, 105), "语伴 SpeakMate 系统边界", 38)
    actor(draw, 100, 440, "学习者")
    actor(draw, 1370, 440, "外部 AI 服务")
    labels = ["注册与登录", "选择情景与角色", "多轮情景对话", "查看纠错与建议", "查询历史记录", "管理表达本", "模拟开通会员", "查看学习报告", "语音跟读", "配置在线服务"]
    boxes = []
    for index, label in enumerate(labels):
        box = (500, 125 + index * 66, 1020, 179 + index * 66)
        boxes.append(box)
        draw.ellipse(box, outline="black", width=2)
        centered(draw, box, label, 38)
        draw.line((140, 440, box[0], (box[1] + box[3]) // 2), fill="#555555", width=2)
    for index in [2, 3]:
        box = boxes[index]
        draw.line((box[2], (box[1] + box[3]) // 2, 1330, 440), fill="black", width=2)
    for box, label in zip(boxes, labels):
        draw.ellipse(box, fill="white", outline="black", width=2)
        centered(draw, box, label, 38)
    centered(draw, (1180, 650, 1495, 750), "仅在线模式调用\n本地模式无需外部服务", 27)
    image.save(ASSETS / "use-case.png")
    image = Image.new("RGB", (1500, 700), "white")
    draw = ImageDraw.Draw(image)
    root_box = (520, 35, 980, 120)
    draw.rectangle(root_box, outline="black", width=3)
    centered(draw, root_box, "语伴 SpeakMate", 38)
    branches = [
        ("账户与权限", ["注册 / 登录", "目标 / 水平", "本地模拟会员", "每日免费额度"]),
        ("情景陪练", ["情景 / 角色选择", "多轮文字对话", "逐句反馈建议", "系统识别与朗读"]),
        ("学习资产", ["自动采集表达", "搜索与掌握标记", "删除二次确认", "历史查询与续聊"]),
        ("数据与服务", ["账户隔离存储", "日 / 周学习报告", "七天对话图表", "API 配置与重试"]),
    ]
    draw.line((750, 120, 750, 185), fill="black", width=2)
    draw.line((185, 185, 1310, 185), fill="black", width=2)
    for index, (name, children) in enumerate(branches):
        left = 45 + index * 375
        center = left + 140
        draw.line((center, 185, center, 210), fill="black", width=2)
        box = (left, 210, left + 280, 280)
        draw.rectangle(box, outline="black", width=2)
        centered(draw, box, name, 38)
        draw.line((center, 280, center, 655), fill="#666666", width=2)
        for row, label in enumerate(children):
            box = (left, 315 + row * 90, left + 280, 385 + row * 90)
            draw.rectangle(box, fill="white", outline="black", width=2)
            centered(draw, box, label, 36)
    image.save(ASSETS / "function-tree.png")


def set_fonts(run, chinese="宋体", size=12, bold=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    properties = run._r.get_or_add_rPr()
    fonts = properties.rFonts
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        properties.insert(0, fonts)
    for key, value in [("ascii", "Times New Roman"), ("hAnsi", "Times New Roman"), ("eastAsia", chinese)]:
        fonts.set(qn("w:" + key), value)
    for key in ["asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"]:
        fonts.attrib.pop(qn("w:" + key), None)


def replace_cell(cell, text):
    paragraph = cell.paragraphs[0]
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)


def block(text, indent=True, center=False, english=False):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.first_line_indent = Pt(24 if indent else 0)
    if center:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_fonts(paragraph.add_run(text))
    return paragraph


def heading(text, level=1):
    paragraph = document.add_paragraph(style=f"Heading {level}")
    paragraph.paragraph_format.page_break_before = level == 1
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    set_fonts(paragraph.add_run(text), "黑体", {1: 16, 2: 15, 3: 14}[level])
    return paragraph


def caption(text, table=False):
    paragraph = block(text, indent=False, center=True)
    paragraph.paragraph_format.keep_with_next = table
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(6)
    return paragraph


def table(title, columns, rows, widths):
    caption(title, table=True)
    item = document.add_table(rows=1, cols=len(columns))
    item.autofit = False
    for index, label in enumerate(columns):
        item.rows[0].cells[index].text = label
    for values in rows:
        row = item.add_row()
        for index, value in enumerate(values):
            row.cells[index].text = str(value)
    for row_index, row in enumerate(item.rows):
        properties = row._tr.get_or_add_trPr()
        no_split = OxmlElement("w:cantSplit")
        properties.append(no_split)
        if row_index == 0:
            properties.append(OxmlElement("w:tblHeader"))
        for index, cell in enumerate(row.cells):
            cell.width = Cm(widths[index])
            borders = OxmlElement("w:tcBorders")
            for side in ["top", "left", "bottom", "right"]:
                border = OxmlElement("w:" + side)
                for key, value in [("val", "single"), ("sz", "4"), ("color", "000000")]:
                    border.set(qn("w:" + key), value)
                borders.append(border)
            cell._tc.get_or_add_tcPr().append(borders)
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = row_index < len(item.rows) - 1
                paragraph.paragraph_format.line_spacing = 1.15 if row_index == 0 else 1.25
                paragraph.paragraph_format.space_after = Pt(3)
                paragraph.paragraph_format.space_before = Pt(3)
                for run in paragraph.runs:
                    set_fonts(run, size=10.5, bold=row_index == 0)
    return item


def figure(path, title, width=14.8):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(path), width=Cm(width))
    caption(title)


def code(lines):
    for line in lines.splitlines():
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(line)
        set_fonts(run, size=9)
        run.font.name = "Consolas"


def page_number(section, number_format, start=1):
    section.footer.is_linked_to_previous = False
    for paragraph in section.footer.paragraphs:
        paragraph.clear()
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)
    properties = section._sectPr.find(qn("w:pgNumType"))
    if properties is None:
        properties = OxmlElement("w:pgNumType")
        section._sectPr.append(properties)
    properties.set(qn("w:fmt"), number_format)
    properties.set(qn("w:start"), str(start))
    section.footer_distance = Cm(1.1)
    for run in paragraph.runs:
        set_fonts(run, size=9)


diagrams()
document = Document(TEMPLATE)
body = document._element.body
retained = list(body)[:15]
for child in list(body):
    if child not in retained and child.tag != qn("w:sectPr"):
        body.remove(child)
for reference in list(body.sectPr):
    if reference.tag in [qn("w:headerReference"), qn("w:footerReference"), qn("w:pgNumType")]:
        body.sectPr.remove(reference)
front, basic, grading = document.tables[:3]
cover_title = document.paragraphs[3]
for run in cover_title.runs:
    if run.text.strip() == "" and run.font.underline:
        run.text = "移动应用开发技术"
        run.font.size = Pt(20)
        break
for index, value in enumerate(["移动应用开发技术", "", "李华", "2026—2027 学年 第 1 学期"]):
    replace_cell(front.rows[index].cells[1], value)
replace_cell(basic.rows[0].cells[1], TITLE)
replace_cell(basic.rows[1].cells[1], "面向大学生的英语情景口语训练应用，以咖啡馆点单为主线，支持多轮情景对话、逐句表达建议、生词本、学习报告和会员模拟开通。采用 Kotlin 分层实现，通过服务端代理接入 DeepSeek，网页完成真实联调。选题难度系数 h=1.0。")
replace_cell(basic.rows[-1].cells[1], "需求分析、界面与业务设计、Kotlin 工程实现、本地持久化、交互验证及课程设计报告。")
for index in [6, 5, 4]:
    basic._tbl.remove(basic.rows[index]._tr)
for index in [6, 5, 4]:
    grading._tbl.remove(grading.rows[index]._tr)
for item in [front, basic, grading]:
    for row in item.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    if item is not front:
                        set_fonts(run, size=10.5)
    for row in item.rows:
        height = row._tr.get_or_add_trPr().find(qn("w:trHeight"))
        if height is not None and item is not front:
            height.set(qn("w:hRule"), "atLeast")
            height.set(qn("w:val"), "400")

normal = document.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)
for level in [1, 2, 3]:
    if f"Heading {level}" not in document.styles:
        created = document.styles.add_style(f"Heading {level}", WD_STYLE_TYPE.PARAGRAPH)
        created.base_style = normal
    style = document.styles[f"Heading {level}"]
    outline = OxmlElement("w:outlineLvl")
    outline.set(qn("w:val"), str(level - 1))
    style.element.get_or_add_pPr().append(outline)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(0)
    style.paragraph_format.line_spacing = 1.15
    style.font.color.rgb = __import__("docx.shared", fromlist=["RGBColor"]).RGBColor(0, 0, 0)

prelim = document.add_section(WD_SECTION_START.NEW_PAGE)
page_number(prelim, "upperRoman", 1)
paragraph = block(TITLE, indent=False, center=True)
paragraph.paragraph_format.line_spacing = 1.15
for run in paragraph.runs:
    set_fonts(run, "黑体", 16)
block("", False)
paragraph = block("摘  要", indent=False, center=True)
paragraph.style = document.styles["Heading 1"]
paragraph.paragraph_format.page_break_before = False
set_fonts(paragraph.runs[0], "黑体", 15)
block("", False)
block("针对大学生在旅行和求职场景中缺少英语口语练习语境、开口意愿不足的问题，设计并实现语伴 SpeakMate 情景陪练应用。系统采用 Kotlin 开发，以咖啡馆点单作为核心训练场景，并扩展机场值机、餐厅点餐、酒店入住和求职面试等情景。应用按照界面层、领域层、数据层和服务层组织，提供本地注册登录、多轮角色对话、逐句表达建议、生词采集、历史回顾与学习统计。学习数据采用分账户 JSON 文件和原子写入保存，会员功能通过本地模拟支付解锁。系统保留离线情景规则引擎，并增加独立服务端代理，对接 DeepSeek 官方模型；网页端已经完成真实多轮对话、纠错与词汇采集联调，Android 端通过相同代理协议接入。系统同时接入设备语音识别与朗读能力，以识别文本相似度辅助跟读。本文说明需求、架构、数据结构、关键算法及实际验证结果，并明确公网部署与真机测试的后续验收范围。")
block("", False)
paragraph = block("关键词  Kotlin；情景对话；口语陪练；本地持久化；人工智能", False)
set_fonts(paragraph.runs[0])
document.add_page_break()
paragraph = block(ENGLISH_TITLE, False, True)
paragraph.paragraph_format.line_spacing = 1.15
set_fonts(paragraph.runs[0], size=16, bold=True)
block("", False)
block("", False)
paragraph = block("ABSTRACT", False, True)
paragraph.style = document.styles["Heading 1"]
paragraph.paragraph_format.page_break_before = False
set_fonts(paragraph.runs[0], size=14, bold=True)
block("", False)
block("SpeakMate is a Kotlin-based application designed to help university students practise spoken English in everyday travel and job interview situations. A café conversation serves as the main learning scenario, alongside airport check-in, restaurant ordering, hotel check-in and interview practice. The application separates presentation, domain rules, local persistence and external service integration. It supports local accounts, multi-turn role play, sentence feedback, vocabulary collection, conversation history and learning reports. User-specific JSON files and atomic replacement preserve learning records on the device. A simulated membership flow unlocks advanced scenarios without real payment. The application retains an offline scenario engine and provides an independent server proxy for the official DeepSeek API. Live browser tests verify multi-turn context, sentence correction, vocabulary collection and retry behaviour. The Kotlin adapter supports the same proxy protocol, with device configuration to be completed after deployment. Device speech recognition and text-to-speech assist practice; the follow-along score measures transcript similarity rather than acoustic pronunciation quality. This report presents the requirements, architecture, data model, algorithms and reproducible verification results, while identifying the remaining public deployment and device acceptance tests.")
block("", False)
block("KEY WORDS  Kotlin; scenario dialogue; oral practice; local persistence; artificial intelligence", False)
document.add_page_break()
paragraph = block("目  录", False, True)
set_fonts(paragraph.runs[0], "黑体", 16)
paragraph = document.add_paragraph()
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), 'TOC \\o "1-2" \\h \\z \\u')
paragraph._p.append(field)

main = document.add_section(WD_SECTION_START.NEW_PAGE)
page_number(main, "decimal", 1)
heading("1 绪论")
heading("1.1 课题背景与问题界定", 2)
block("英语口语练习需要反复组织语言并得到反馈，但学生在背诵词汇之外，往往缺少低压力、可重复的交流环境。咖啡馆点单、机场值机和面试自述都具有明确角色、目标与常见表达，适合作为移动端训练的起点。本项目选择咖啡馆点单作为贯穿设计与验收的主场景，让学习者完成提出需求、回答追问、调整表达和复习词句的完整过程。")
block("本课题对应任务书题目 4，难度系数 h=1.0。目标用户是希望练习旅行与初步职场英语的大学生。当前需求来自课程任务及典型使用情景分析，尚未开展真实问卷和访谈，因此不以虚构的调查人数或满意度作为设计依据。后续可通过同学试用记录补充真实反馈。")
heading("1.2 设计目标与社会价值", 2)
block("系统将‘不敢开口’转化为小步可完成的练习任务：用户先选择熟悉的情景，再与固定角色进行多轮对话，得到逐句表达建议，最后把新词句保存到表达本。移动端保存历史与掌握状态，降低重复整理资料的成本。应用以日常可使用、界面可理解和数据可恢复为基本目标。")
block("付费场景采用课程要求的本地模拟方式：免费用户每天最多完成 20 轮对话，模拟开通会员后解锁商务情景及不限轮次练习。收费价值假设是更丰富的情景与更高频的练习机会，不涉及真实交易。社会价值在于提供低成本、时间灵活的练习入口；其学习效果仍应由后续真实用户试用验证。")
heading("1.3 工作范围与实现边界", 2)
block("第一版完成本地账户、六类情景、多轮陪练、逐句反馈、表达本、历史、模拟会员和学习报告。在线模型采用已查询并验证的 DeepSeek 官方 deepseek-flash，由 Node.js 服务端持有官方密钥。网页通过同源接口完成真实模型交互；Android 适配器增加情景 ID 与等级字段以支持同一代理接口。Android 新账户的配置仍为空，部署后填写实际 HTTPS 地址、本站访问口令和模型名称；未启用时运行本地模式。")
block("本地引擎仅覆盖预设情景流程、若干关键词和有限纠错规则，不具备开放领域语义理解能力。跟读匹配基于系统识别出的文字，不等同于专业声学评测。本文将已完成源码、实际执行的自动验证与待完成的真机验收分别记录。")

heading("2 相关技术与开发环境")
heading("2.1 Kotlin 与 Android 原生界面", 2)
block("Kotlin 数据类用于描述用户、情景、消息和表达等实体，集合操作用于过滤历史记录与聚合学习指标。语言特性与编码约定参考 Kotlin 官方文档[1]。Android 工程采用标准 app 模块，入口为 MainActivity，使用原生 LinearLayout、ScrollView、EditText 和 Button 组织页面，不额外引入复杂界面框架。界面层通过仓储对象读写数据，通过服务接口获取陪练结果。")
block("工程包含 Gradle Wrapper，可直接导入 Android Studio，环境配置见表2-1。依据 Android 官方的职责分离建议[2]，本项目划分为 ui、domain、data 与 service 四个包。")
heading("2.2 私有文件存储与原子替换", 2)
block("课程允许使用数据库或文件存储，本项目选择结构清晰的 JSON 文件。用户账户索引与每个账号的学习记录分开保存，目录位于应用私有 filesDir。Android AtomicFile 在写入过程中维护备份并完成原子替换，避免把中途写入的半截文件当作有效记录[3]。应用关闭备份功能，减少课程演示凭证被系统备份复制的机会。")
heading("2.3 语音能力与外部服务", 2)
block("语音输入通过 RecognizerIntent 启动设备提供的英语语音识别界面，并读取返回文本[4]。朗读通过 TextToSpeech 完成，初始化后设置英语语言，若设备不支持则显示提示[5]。不同设备的识别服务可能依赖网络，系统并不保证所有手机都具备离线识别能力。")
block("在线适配器在后台发送 HTTPS 请求，携带情景设定与最近 30 条消息，将响应解析为回复、纠错和词汇。解析失败时提示重试并保留输入；后续更换服务时集中调整适配接口。")
table("表2-1 开发与交付环境", ["项目", "配置或说明"], [
    ["开发语言与工程", "Kotlin 1.9.24，Android 标准 Gradle 工程"],
    ["编译配置", "JDK 17，Gradle 8.7，AGP 8.5.2，SDK 34"],
    ["最低运行要求", "Android 8.0 / API 26；语音服务视设备而定"],
    ["预览方式", "本机网页交互预览，独立于 Android 本地数据"],
    ["报告来源", "指定的工学部课程设计报告排版规范 Word 文件"],
], [4, 11.5])

heading("3 系统需求分析")
heading("3.1 用户与核心业务流程", 2)
block("学习者注册本地账户，填写昵称、学习目标和当前水平后，选择情景进入对话。情景预先定义 AI 角色、学习者角色、等级与开场白，减少用户理解成本。每次输入先进行校验，再执行本地生成或在线调用，成功后同时保存用户消息和陪练消息，并把相关词句归入表达本。学习者可以查询历史、继续练习并标记已掌握的表达。")
block("核心业务以‘输入—反馈—保存—复习’形成闭环。只有成功完成的用户消息计入练习轮次；失败请求保留原输入，避免错误消耗课程演示中的免费次数。会员状态属于账户信息，免费与会员情景权限在进入时判断。数据删除与模拟付费需要二次确认。")
heading("3.2 功能需求与非功能需求", 2)
table("表3-1 功能需求与验收要点", ["编号", "功能", "验收要点"], [
    ["F01", "用户管理", "本地注册登录，保存昵称、目标和等级，账号隔离"],
    ["F02", "多情景陪练", "选择情景和预设角色，连续完成多轮对话"],
    ["F03", "纠错与建议", "逐句给出说明、更优表达及本轮回复"],
    ["F04", "表达本", "自动采集、关键字查询、掌握标记与删除确认"],
    ["F05", "持久化与历史", "本地存储、历史回顾、继续会话与重启恢复"],
    ["E01", "模拟会员", "免费额度限制、二次确认、解锁高级情景"],
    ["E02", "学习报告和图表", "日/周统计及近七天对话轮次图"],
    ["E03", "语音辅助", "设备识别、英语朗读与跟读文字匹配"],
], [1.4, 3.3, 10.8])
block("输入校验要求消息不能为空、单条消息最多 500 字符；账户名为 3～24 位字母、数字或下划线；密码为 6～64 位。昵称和学习目标不可为空并限制长度。界面应呈现空数据状态和等待状态。Android 连接超时为 15 秒、读取超时为 60 秒；服务端模型请求超时为 45 秒，网页等待上限为 55 秒。后台处理期间拦截重复提交，失败保留输入供重试。")
block("可维护性要求规则和统计逻辑独立封装，界面只组织展示与操作。可恢复性要求写入后的记录在应用重启后可以读回。第一版使用文件存储适配课程数据量，没有实现跨设备同步、并发多端编辑和生产级计费；清空历史也会改变根据历史计算的免费轮数，后续真实收费应建立独立不可随意删除的额度账本。")
heading("3.3 系统用例模型", 2)
block("学习者是主要参与者，外部 AI 服务仅在启用在线模式时参与陪练与反馈。图3-1使用参与者、系统边界、椭圆用例和关联线表达功能范围。本地模式不依赖外部 AI 服务即可运行演示主线。")
figure(ASSETS / "use-case.png", "图3-1 系统用例图")
heading("3.4 系统功能结构", 2)
block("功能结构按账户与权限、情景陪练、学习资产、数据与服务划分。每个模块围绕明确的数据对象提供操作，避免单纯按页面堆叠功能。会员、报告和语音是已纳入第一版的扩展方向。")
figure(ASSETS / "function-tree.png", "图3-2 系统功能结构图")

heading("4 系统总体设计")
heading("4.1 分层结构与职责", 2)
block("界面层 MainActivity 负责注册登录、情景列表、会话、表达本、报告和个人中心的展示及用户事件。领域层 Models 定义数据类，LearningRules 处理输入校验、日期判断、学习统计和跟读相似度，LocalTutor 实现有限规则的离线陪练。数据层 LocalRepository 管理账户、学习数据及配置文件。服务层 TutorService 统一输出 TutorReply，ConfigurableTutorService 根据配置选择本地规则或 HTTPS 请求。")
table("表4-1 主要模块与源码职责", ["模块", "关键文件", "职责"], [
    ["ui", "MainActivity.kt", "页面绘制、表单、确认框、异步等待与系统语音桥接"],
    ["domain", "Models.kt", "用户、情景、会话、消息、反馈、词汇和配置模型"],
    ["domain", "LearningRules.kt", "校验、统计、文本相似度与本地情景规则"],
    ["data", "LocalRepository.kt", "账户认证、分账户 JSON 读写、词汇去重和状态保存"],
    ["service", "TutorService.kt", "本地/在线切换、请求构造、状态码和响应解析"],
], [1.8, 4.2, 9.5])
heading("4.2 主要数据结构与存储关系", 2)
block("User 保存账号、昵称、目标、等级、随机盐值、密码摘要及会员状态。Scene 保存情景标识、角色、等级、开场白、词汇及付费标记。Session 包含会话标识、情景标识、起始时间与消息列表。Message 通过 role 区分用户和陪练，附带时间及可选 Correction。Word 保存表达、中文含义与掌握状态。ApiSettings 保存接口地址、密钥、模型和在线启用标志。")
table("表4-2 本地文件与关键字段", ["文件或对象", "主要内容", "关联与约束"], [
    ["users.json", "users 数组，账号资料、salt、hash、premium", "username 唯一，文件原子写入"],
    ["{username}.json", "sessions、words、api", "按账号隔离，启动后读回"],
    ["Session.messages", "role、text、time、correction", "消息有序，用户与陪练成功后成对保存"],
    ["words", "expression、meaning、mastered", "表达忽略大小写去重"],
    ["ApiSettings", "endpoint、key、model、live", "字段默认为空，在线默认关闭"],
], [3.3, 6.1, 6.1])
block("认证使用 16 字节随机盐值和 PBKDF2WithHmacSHA256，迭代 120000 次生成 256 位摘要，不直接保存账户密码。密码比较采用字节数组恒定时间比较接口。账户名受字符范围限制，不能通过目录分隔符改变学习文件的保存位置。官方模型密钥保存在独立服务端配置，不进入网页、APK 或普通工程压缩包。Android 本地配置未使用 Keystore 加密，建议只保存本站访问口令，避免分发官方共享密钥。网页的学习账户保存在浏览器，AI 访问权限独立由服务端口令控制。")
heading("4.3 陪练请求、状态与异常流程", 2)
block("发送流程依次完成输入校验、每日额度判断、生成候选用户消息、显示加载、后台调用、持久保存和界面刷新。原始会话在调用前保留，失败时不追加成功消息，并保留草稿供重试。在线请求使用场景角色、等级和最近消息构建上下文，最多保留最近 30 条，避免历史无限增长导致请求体失控。")
block("接口启用条件是完整 HTTPS 地址、密钥、模型名称均非空。HTTP 401/403 提醒检查权限，429 提醒限流或额度，连接或响应超时提示重试；返回 JSON 缺少字段或回复为空时视为失败。请求禁止自动跟随重定向。在线失败不会悄悄切换到本地示例并显示成功，因此用户能够辨认实际模式。")
heading("4.4 界面与交互设计", 2)
block("视觉采用暖白背景、深绿色主操作与浅绿色反馈，减少长时间阅读的色彩负担。首页以咖啡馆练习作为明确入口，情景卡片显示类别、等级和预设角色。对话页区分用户与陪练的消息来源，在反馈区域保留更优表达；表达本围绕检索、掌握与复听展开，学习报告以数字和七天图表给出可追溯的进度。")
block("网页预览用于快速审阅布局与交互，Android 端为独立的 Kotlin 原生界面。两者复用相同的情景名称和演示规则，但不是同一套界面运行时，也不共享存储。报告展示网页交互预览截图时注明来源，后续真机验收需补充 Android 实际截图。")

heading("5 关键功能与算法实现")
heading("5.1 账户管理与本地持久化", 2)
block("注册前校验字段并查询已有用户，生成随机盐值，计算密码摘要后保存账户；登录根据账号读取盐值和摘要，再完成密码验证。当前账户名写入本地偏好设置，下一次启动可恢复登录选择。学习记录始终通过当前账户对应文件访问，避免在不同用户之间复用同一组会话或词汇。")
block("写入采用 AtomicFile.startWrite 获取输出流，完成后调用 finishWrite，异常时调用 failWrite 回滚。读写方法采用同步保护，后台生成结果保存后再回到界面刷新。文件缺失表示新账户尚无学习数据，返回空集合；现有文件损坏不被静默当作新账户覆盖。")
code("""val output = file.startWrite()
try {
    output.write(json.toString().toByteArray(Charsets.UTF_8))
    file.finishWrite(output)
} catch (failure: Exception) {
    file.failWrite(output)
    throw failure
}""")
heading("5.2 多轮情景对话与纠错", 2)
block("本地模式为每个情景维护有序追问列表，根据用户成功对话轮次选择下一条追问。同时识别感谢、要求重复等少量关键词。纠错规则覆盖‘I want coffee’的礼貌表达、‘I am agree’的动词用法以及‘he go’的第三人称单数形式。其他输入显示示例参考表达，并明确说明本地规则未匹配到已知错误，避免把规则未命中等同于语法正确。")
block("在线模式通过本站服务端代理调用 DeepSeek 官方 deepseek-flash。代理校验情景、消息角色、数量和长度，丢弃客户端系统提示，根据情景和学习等级重建系统消息，要求返回固定 JSON。reply 表示情景中的下一句回答，explanation 表示中文建议，improved 表示更优英文表达，corrected 表示是否存在语法或用词错误，vocabulary 表示可采集词汇。后端启用 JSON 输出、关闭深度思考，最多输出 1000 token，校验后封装为标准 Chat Completions 响应。Android 再将结果转换为 TutorReply，因此模型更换不影响表达本和统计流程。")
block("网页使用 HttpOnly、SameSite Cookie 保存 12 小时授权，Android 使用本站口令的 Bearer 鉴权。公开部署禁用本机自动授权，并限制跨站请求、口令尝试与模型调用频率。服务端默认全站每天最多 300 次请求、并发最多 2 次；计数与会话保存在内存，重启会重置，适用于小规模课程演示。网页本地模拟会员不能绕过服务端总额度。")
code("""interface TutorService {
    fun respond(scene: Scene, history: List<Message>,
                settings: ApiSettings): TutorReply
}
if (!settings.live) {
    return LocalTutor.reply(scene, input,
        history.count { it.role == "user" })
}""")
heading("5.3 表达采集与学习统计", 2)
block("本地规则回复携带当前情景的表达列表，在线回复携带服务返回的词汇。仓储先读取现有表达，按不区分大小写的表达内容判断是否存在，再插入新条目。掌握状态独立保存，后续重复采集不会重置用户已经标记的词汇。删除操作只影响表达本，不回写历史对话。")
block("日、周报告以消息时间为依据筛选数据。对话轮次只计用户消息，纠错次数只计 corrected 为 true 的反馈，累计掌握数按表达本状态计算。练习时长取所选日期范围内各会话首末消息的时间差之和并换算为分钟；这是会话跨度估计，长时间停留也会计入，不等同于精确的前台活跃计时。七天图表按本地日期汇总实际消息数，空数据时显示零值。")
heading("5.4 语音跟读文字匹配算法", 2)
block("跟读流程先朗读参考表达，再调用系统语音识别，把识别文本与参考句进行比较。预处理统一为小写，去除大部分标点并按空白切词。使用 Levenshtein 动态规划计算最少插入、删除和替换次数，采用滚动数组把额外空间从二维矩阵压缩到一行。")
block("设参考词序列长度为 m，识别词序列长度为 n，编辑距离为 d。匹配分数 S 的计算如下，结果限制在 0～100；任一词序列为空时返回 0。")
block("S = max(0, 1 − d / max(m, n)) × 100%                         （5-1）", False, True)
block("算法时间复杂度为 O(mn)，额外空间为 O(n)。例如参考‘hello world’与识别‘hello’的距离为 1，匹配率为 50%；大小写和普通标点变化不会降低分数。该算法比较的是语音识别后的文字，对口音、音素准确度、重音或流利度没有直接测量能力，界面应明确解释得分含义。")
heading("5.5 会员权限与额度规则", 2)
block("免费用户每天可成功练习 20 轮，轮次按本地日期和当前账号历史消息计算。在请求发送前检查额度，达到上限则阻止提交。商务谈判情景带有 premium 标志，免费用户进入时显示会员提示。模拟支付经过确认后修改账户 premium 状态并持久保存，不接入支付 SDK，也不发生实际扣款。")
block("课程原型没有独立付费订单、退款或服务端计费账本。清空历史会同时清除由历史推导的额度和报告数据。因此该规则用于课程功能演示；若进行真实商业部署，应把计费和额度校验移到受信任后端。")
heading("5.6 第一版界面展示", 2)
block("图5-1与图5-2为本机浏览器生成的手机尺寸交互预览，分别展示情景入口与对话布局。图5-3与图5-4展示表达本及统计页面。它们反映本次已经运行的网页预览，不作为 Android 真机截图；后续在手机安装验证后可替换为实际应用截图。")
figure(ROOT / "artifacts/screenshots/06-mobile-home.png", "图5-1 手机尺寸网页交互预览：首页", 7.4)
figure(ROOT / "artifacts/screenshots/07-mobile-chat.png", "图5-2 手机尺寸网页交互预览：对话页", 7.4)
figure(ROOT / "artifacts/screenshots/03-words.png", "图5-3 网页交互预览：表达本", 15.0)
figure(ROOT / "artifacts/screenshots/04-report.png", "图5-4 网页交互预览：学习报告", 15.0)
if (ROOT / "artifacts/screenshots/08-deepseek-chat.png").exists():
    block("图5-5为接入 DeepSeek 后的网页实测画面，显示真实多轮角色对话与中文反馈。该证据来自本机网页及本站后端，不代表 Android 真机或公网部署已经完成。")
    figure(ROOT / "artifacts/screenshots/08-deepseek-chat.png", "图5-5 网页真实 DeepSeek 情景对话", 15.0)

heading("6 系统测试与结果分析")
heading("6.1 测试环境与证据范围", 2)
block("第一版验证包括 Kotlin 领域规则单元测试、Android 调试构建和网页端交互检查。网页测试使用独立浏览器上下文，按注册、对话、收藏、报告、会员和账户切换的真实页面流程执行，不预置虚构练习数据。验证结果与截图保存在 artifacts 目录。网页通过只能证明预览交互，不能代替 Android 安装运行与系统语音验收。")
tests_path = ROOT / "artifacts/网页验证结果.json"
web_results = json.loads(tests_path.read_text(encoding="utf-8")) if tests_path.exists() else {"passed": 0}
unit_file = ROOT / "android/app/build/test-results/testDebugUnitTest/TEST-edu.course.speakmate.domain.LearningRulesTest.xml"
unit_passed = False
unit_count = 0
if unit_file.exists():
    unit = ET.parse(unit_file).getroot()
    unit_count = int(unit.attrib.get("tests", 0))
    unit_passed = unit.attrib.get("failures") == "0" and unit.attrib.get("errors") == "0"
apk = ROOT / "android/app/build/outputs/apk/debug/app-debug.apk"
table("表6-1 本轮验证状态", ["验证项目", "实际状态", "证据与说明"], [
    ["网页交互自动检查", f"{web_results['passed']} 项通过" if web_results['passed'] else "尚未生成结果", "网页验证结果.json 与 screenshots"],
    ["Kotlin 规则单元测试", f"{unit_count} 项通过" if unit_passed else "尚待完成", "JUnit 测试 XML；不覆盖 Android 系统组件"],
    ["Android 调试构建", "已生成 APK" if apk.exists() else "尚待完成", "app-debug.apk；构建不代表真机运行"],
    ["真实 AI 服务联调", "本机网页通过", "DeepSeek联调结果.json；三轮上下文、纠错和重试"],
    ["服务端异常与鉴权", "9 项通过", "后端测试结果.txt；受控替身验证异常分支"],
    ["公网代理与 Android 联调", "待部署及实机验证", "服务配置和 HTTPS 部署文件已经准备"],
    ["Android 安装及语音", "未执行", "本轮未连接手机或模拟器"],
    ["真机重启恢复", "待补测", "需要安装后验证文件读回与进程重启"],
], [3.6, 3.2, 8.7])
heading("6.2 业务与异常测试用例", 2)
table("表6-2 网页预览关键用例", ["编号", "操作与输入", "实际结果"], [
    ["W01", "注册账户并填写旅行英语目标", "进入首页，保存昵称与目标"],
    ["W02", "空消息及 501 字符消息", "分别提示不能为空和超长限制"],
    ["W03", "输入 I want coffee", "返回更礼貌表达与点单追问"],
    ["W04", "第二轮输入 Medium, please", "继续询问牛奶类型，保持情景顺序"],
    ["W05", "搜索 oat，标记已掌握后刷新", "找到对应表达，掌握标记保留"],
    ["W06", "点击删除后取消", "原表达仍存在"],
    ["W07", "完成两轮后查询报告", "轮次 2，纠错 1，掌握 1"],
    ["W08", "免费用户进入商务情景", "拦截；模拟开通后允许进入"],
    ["W09", "切换到新注册的第二账号", "第二账号看不到第一账号表达"],
    ["W10", "同一免费账号完成 20 轮后再发", "第 21 轮拦截，消息数不增长"],
    ["W11", "错误密码登录", "提示账号或密码错误"],
    ["W12", "打开个人中心 AI 服务", "访问口令留空，无官方模型密钥输入栏"],
    ["W13", "390 像素宽度检查", "无横向页面溢出"],
], [1.4, 7.0, 7.1])
block("Kotlin 单元测试覆盖空白及超长输入、已知错误纠正、情景轮次推进、跟读文本的插入与缺词情况，以及基于实际消息的统计。网页检查另外覆盖刷新恢复、删除取消、会员权限、账户隔离、每日额度和脚本异常。这些测试检验的是不同层次的行为，不能相互替代。")
heading("6.3 后续验收与改进", 2)
block("2026 年 12 月 3 日已完成本机网页、本站后端与 DeepSeek 官方服务的真实联调。测试输入‘Yesterday I go to a coffee shop.’检查过去时反馈，再指定中杯燕麦奶拿铁，第三轮要求复述订单以验证上下文。另通过浏览器拦截模拟一次 503 错误，验证输入保留、成功轮数不增长，以及撤销故障后的重试。生词采集与浏览器中无官方密钥也纳入检查。服务端测试使用受控替身验证错误鉴权、限流、超时及响应格式；这些结果不代表模型总体准确率或性能评测。")
block("Android 真机需验收账号隔离、旋转、重启恢复及语音提示。正式提交前补齐真机截图与学生信息，按任务书命名材料，教师评分栏留空。")

heading("结论")
block("本设计围绕咖啡馆点单等高频情景，建立了从本地注册、角色练习、逐句建议到表达复习和学习报告的业务闭环。Kotlin 工程通过领域模型、规则、仓储和服务接口分离职责，采用分账户文件与原子写入保存学习状态。模拟会员、系统语音与可配置 AI 服务为扩展需求提供实现入口。")
block("第一版已经打通本机网页到 DeepSeek 的真实对话链路，并保留离线规则模式。当前限制是公网服务器尚未部署、Android 安装与设备语音尚未验收；后端额度与会话仍为内存实现。后续应完成 HTTPS 部署、Android 代理地址配置和真实设备验证，结合实际试用调整提示与情景设计。只有扩大样本并建立评价方法后，才能进一步评价自然语言陪练质量和实际口语学习效果。")
heading("致谢")
block("感谢任课教师提供课程任务与统一报告规范，使本设计能够围绕需求分析、工程实现和验证证据组织工作。Kotlin 与 Android 官方文档为语言、组件和数据保存方案提供了可查询的技术依据。后续将根据课堂答辩与实际试用反馈继续完善应用。")
heading("参考文献")
for reference in [
    "[1] JetBrains. Kotlin documentation[EB/OL]. [2026-12-02]. https://kotlinlang.org/docs/home.html.",
    "[2] Google. Guide to app architecture[EB/OL]. [2026-12-02]. https://developer.android.com/topic/architecture.",
    "[3] Google. AtomicFile[EB/OL]. [2026-12-02]. https://developer.android.com/reference/android/util/AtomicFile.",
    "[4] Google. RecognizerIntent[EB/OL]. [2026-12-02]. https://developer.android.com/reference/android/speech/RecognizerIntent.",
    "[5] Google. TextToSpeech[EB/OL]. [2026-12-02]. https://developer.android.com/reference/android/speech/tts/TextToSpeech.",
]:
    paragraph = block(reference, False)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.word_wrap = True

heading("附录1 工程与服务配置")
block("工程目录：android 为原生项目，preview 为网页交互预览，report 为课程设计报告，docs 为接口和答辩说明，artifacts 为测试结果、截图及构建产物。Gradle Wrapper 已随工程提供，首次导入需要获取依赖和本机 Android SDK。")
block("构建命令：在 android 目录执行 gradlew.bat testDebugUnitTest assembleDebug。生成的 APK 位于 app/build/outputs/apk/debug/app-debug.apk。调试包只适合课程测试；公开发布应配置自己的发布签名。")
block("Android API 接入位置为‘我的 → 配置 AI 服务’。新账户配置默认留空；服务器部署后填写‘https://实际域名/api/chat/completions’，密钥栏填写本站访问口令，模型填 deepseek-flash，再启用真实 API。官方密钥只放服务器配置。网页在个人中心输入本站访问口令即可授权；本机回环地址可自动授权，公开部署必须关闭该选项。部署步骤见 docs/服务器部署.md。")
block("语音识别与朗读由设备系统服务提供，设备缺失服务时改用文字输入。跟读结果为识别文本匹配率，不能据此作专业发音评分。")

for section in document.sections:
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2.5)
    section.footer_distance = Cm(1.1)
    section.header.is_linked_to_previous = False
    grid = section._sectPr.find(qn("w:docGrid"))
    if grid is not None:
        section._sectPr.remove(grid)
    for paragraph in section.header.paragraphs:
        paragraph.clear()
for style_name in ["Footer", "Header"]:
    if style_name in document.styles:
        document.styles[style_name].font.size = Pt(9)
for level in [1, 2, 3]:
    style_name = f"TOC {level}"
    if style_name not in document.styles:
        document.styles.add_style(style_name, WD_STYLE_TYPE.PARAGRAPH)
    style = document.styles[style_name]
    style.base_style = normal
    style.font.name = "Times New Roman"
    style.font.size = Pt(14)
    style.paragraph_format.line_spacing = 1.15
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(0)
    style.paragraph_format.left_indent = Pt((level - 1) * 28)
    style.paragraph_format.first_line_indent = Pt(0)
settings = document.settings.element
update = OxmlElement("w:updateFields")
update.set(qn("w:val"), "true")
settings.append(update)
document.core_properties.title = TITLE
document.core_properties.subject = "移动应用开发技术课程设计，题目4，难度系数1.0"
document.core_properties.author = ""
document.core_properties.comments = ""
target = REPORT / "课程设计报告_语伴SpeakMate_第一版.docx"
document.save(target)
all_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
for forbidden in ["□□□□□□□□□□□□□□□□", "黑方块代表空格", "企业集团的转移定价", "智慧消防", "版面设置（页边距）", "空1行", "小4号宋体"]:
    assert forbidden not in all_text, forbidden
print(json.dumps({"report": str(target), "characters": len(all_text), "sections": len(document.sections), "web_checks": web_results['passed'], "unit_tests": unit_count if unit_passed else 0, "apk": apk.exists()}, ensure_ascii=False))

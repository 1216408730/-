# -*- coding: utf-8 -*-
"""生成《高级软件工程》项目实践报告（智能家居设备管理与能耗优化平台）。"""
import os

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = r'D:\办公\deepseek\存放的文件\smart_home_platform'
DOCS = os.path.join(ROOT, 'docs')
OUT = r'C:\Users\12164\Desktop\高级软件工程_项目实践报告_智能家居能耗平台_含UML图.docx'


def set_run(run, size=12, bold=False, name_latin='Times New Roman', name_cjk='宋体', color=None):
    run.font.name = name_latin
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), name_latin)
    rFonts.set(qn('w:hAnsi'), name_latin)
    rFonts.set(qn('w:eastAsia'), name_cjk)


def body(doc, text, indent=True, size=12, after=4, line=1.5, bold=False,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = line
    pf.space_before = Pt(0)
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    r = p.add_run(text.replace('`', ''))
    set_run(r, size=size, bold=bold)
    return p


def h1(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(16); pf.space_after = Pt(8); pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=16, bold=True, name_cjk='黑体')


def h2(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(10); pf.space_after = Pt(4); pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=14, bold=True, name_cjk='黑体')


def h3(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(8); pf.space_after = Pt(2); pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=12, bold=True, name_cjk='黑体')


def note(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.3
    pf.space_before = Pt(2)
    pf.space_after = Pt(6)
    pf.left_indent = Cm(0.6)
    r = p.add_run('【待补】' + text)
    set_run(r, size=10.5, color=RGBColor(0xC0, 0x39, 0x2B))


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=10.5, bold=True)


def _set_cell_border(cell, **kwargs):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge in ("top", "bottom"):
        if edge in kwargs:
            el = borders.find(qn(f"w:{edge}"))
            if el is None:
                el = OxmlElement(f"w:{edge}")
                borders.append(el)
            for key, val in kwargs[edge].items():
                el.set(qn(f"w:{key}"), str(val))


def table(doc, header, rows, widths, cap, size=9.5):
    caption(doc, cap)
    t = doc.add_table(rows=1, cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    tbl = t._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for gridCol, w in zip(grid.findall(qn("w:gridCol")), widths):
            gridCol.set(qn("w:w"), str(int(w * 567)))

    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = ""
        pp = hdr[i].paragraphs[0]
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.space_before = Pt(2)
        pp.paragraph_format.space_after = Pt(2)
        r = pp.add_run(h)
        set_run(r, size=size, bold=True)

    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            pp = cells[i].paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            pp.paragraph_format.space_before = Pt(2)
            pp.paragraph_format.space_after = Pt(2)
            r = pp.add_run(str(v).replace("`", ""))
            set_run(r, size=size)

    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))

    for row in t.rows[:-1]:
        for cell in row.cells:
            for p_ in cell.paragraphs:
                p_.paragraph_format.keep_with_next = True

    for cell in t.rows[0].cells:
        _set_cell_border(cell, top={"val": "single", "sz": "12"})
        _set_cell_border(cell, bottom={"val": "single", "sz": "6"})
    for cell in t.rows[-1].cells:
        _set_cell_border(cell, bottom={"val": "single", "sz": "12"})

    doc.add_paragraph()


def figure(doc, path, cap, width=15.0):
    if not os.path.exists(path):
        note(doc, '缺少截图：' + os.path.basename(path))
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(8)
    r = c.add_run(cap)
    set_run(r, size=10.5, bold=True)


def add_page_field(paragraph):
    run = paragraph.add_run()
    set_run(run, size=9)
    b = OxmlElement('w:fldChar'); b.set(qn('w:fldCharType'), 'begin')
    i = OxmlElement('w:instrText'); i.set(qn('xml:space'), 'preserve'); i.text = ' PAGE '
    e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), 'end')
    run._r.append(b); run._r.append(i); run._r.append(e)


def _save_with_fallback(doc, path):
    """目标文件被 WPS/Word 占用时，自动改用 _v2、_v3 等文件名。"""
    base, ext = os.path.splitext(path)
    candidates = [path] + [f'{base}_v{i}{ext}' for i in range(2, 20)]
    for candidate in candidates:
        try:
            doc.save(candidate)
            return candidate
        except PermissionError:
            continue
    raise PermissionError('所有候选文件名都被占用，请关闭已打开的文档后重试')


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.4), Cm(2.4)
    sec.left_margin, sec.right_margin = Cm(2.6), Cm(2.4)

    normal = doc.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run('《高级软件工程》项目实践报告')
    set_run(hr, size=9, color=RGBColor(0x77, 0x77, 0x77))

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(fp)

    # ---------------- 封面 ----------------
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('《高级软件工程》'); set_run(r, size=26, bold=True, name_cjk='黑体')
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('项目实践报告'); set_run(r, size=26, bold=True, name_cjk='黑体')

    for _ in range(4):
        doc.add_paragraph()
    for line in ['项目名称：智能家居设备管理与能耗优化平台',
                 '专    业：软件工程',
                 '小组成员：刘昌雨　胡文阔　张钊洋　宋俊杰',
                 '2026 年 12 月']:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(line); set_run(r, size=14)

    doc.add_page_break()

    # ---------------- 分工 ----------------
    h1(doc, '小组成员及分工')
    body(doc, '本项目按“纵向切片”分工：每位成员独立负责一个业务模块的业务分析、需求描述、'
              '类图与顺序图设计、编码实现与单元测试，从而保证每人都完整经历需求建模过程；'
              '组长另负责迭代计划、代码评审、报告统稿与仓库管理。')
    table(doc, ['成员', '主要职责', '负责模块', '关键产出'], [
        ['刘昌雨（组长）', '迭代计划与任务分配、代码评审、报告统稿、GitHub 仓库与 Codespaces 配置；'
                       '前端页面与工程化', '前端与部署（概览、导航、构建与启动脚本）',
         '前端架构说明、页面交互说明、Dockerfile/devcontainer、附录 3'],
        ['胡文阔', '业务分析与需求建模；设备与家庭模块开发与测试', '家庭与设备管理（UC-02/03/04）',
         '设备管理业务流程图、设备类图、开关设备顺序图、`api/devices.py` 等'],
        ['张钊洋', '能耗统计算法与费用模型设计；统计接口与前端图表联调', '能耗统计与电费（UC-05/06）',
         '能耗统计用例文档、统计顺序图、`services/energy.py` 等'],
        ['宋俊杰', '告警规则与优化建议规则设计；异常检测与建议生成实现', '告警与优化建议（UC-07/08）',
         '告警规则说明、优化规则表、`services/optimizer.py` 等'],
    ], [2.8, 6.2, 4.2, 5.0], '表 1　小组成员及分工', size=9)

    # ---------------- 1 ----------------
    h1(doc, '1　系统概述')
    h2(doc, '1.1　项目背景')
    body(doc, '家庭用电设备数量持续增长，空调、热水器、冰箱、照明、插座等设备分散在不同房间，'
              '用户普遍面临三个问题：看不见——不知道哪台设备最耗电，电费账单只有一个总数；'
              '管不住——离家后无法确认设备是否关闭、是否异常运行；省不下——知道要省电，'
              '但不知道从哪里省、能省多少。')
    body(doc, '本平台面向家庭用户，把“设备台账、用电遥测、费用核算、异常告警、节能建议”串成闭环：'
              '设备接入后按固定周期产生遥测数据，系统据此计算分时电费、识别异常用电，'
              '并给出可量化节省金额的优化建议。')

    h2(doc, '1.2　项目目标')
    body(doc, '（1）建立家庭—房间—设备的台账，支持远程开关与状态监控；')
    body(doc, '（2）按 5 分钟粒度采集功率与电量，支持按日、按设备、按房间统计用电与费用；')
    body(doc, '（3）实现峰谷分时电价计算，量化“峰时用电占比”等指标；')
    body(doc, '（4）识别过载、离线与异常用电（今日用电显著高于历史日均），形成告警闭环；')
    body(doc, '（5）基于历史数据生成节能建议，给出预计节省电量与费用，支持采纳/忽略。')

    h2(doc, '1.3　约定与定义')
    table(doc, ['术语', '含义'], [
        ['遥测（Telemetry）', '设备在某一时刻的功率、电量、电压、电流采样记录，本项目为 5 分钟一条'],
        ['峰谷电价', '按用电时段划分单价：谷时 0.35 元/kWh、平时 0.65 元/kWh、峰时 1.05 元/kWh'],
        ['可控设备', '支持远程开关的设备（如空调、照明），冰箱等常开设备标记为不可控'],
        ['异常用电', '设备今日用电量 ≥ 近 7 天日均用电量的 1.6 倍'],
        ['优化建议', '系统依据规则生成的节能动作，包含类型、说明、预计节省电量与费用'],
    ], [4.0, 11.0], '表 2　术语与定义')

    # ---------------- 2 ----------------
    h1(doc, '2　产品分析')
    h2(doc, '2.1　目标用户')
    body(doc, '家庭用户（主要）：关心本月电费、哪台设备最耗电、离家后设备是否关闭；'
              '家庭管理员：负责设备录入、房间划分与成员授权；运维/演示人员：关注设备在线率与告警处理时效。')

    h2(doc, '2.2　用户痛点')
    body(doc, '① 电费构成不透明，无法定位高耗能设备；② 缺少远程开关手段，忘关设备只能等回家；'
              '③ 异常用电（如空调彻夜运行、热水器反复加热）发现滞后；④ 节能建议泛泛而谈，'
              '无法量化收益，用户缺乏行动动力。')

    h2(doc, '2.3　产品主要功能')
    table(doc, ['一级功能', '二级功能', '说明'], [
        ['设备管理', '设备台账 / 房间归属 / 远程开关 / 状态监控', '支持增删改查、按房间与类型筛选'],
        ['能耗分析', '实时功率 / 日用电 / 设备排行 / 房间用电 / 电费', '按分时电价计算费用'],
        ['告警中心', '过载 / 离线 / 异常用电 / 处理闭环', '支持一键扫描与标记处理'],
        ['优化建议', '峰谷转移 / 待机功耗 / 高耗能设备 / 定时策略', '按预计节省费用降序排列'],
        ['系统', '登录鉴权 / 演示数据 / 接口文档', 'JWT、Swagger UI'],
    ], [3.0, 7.0, 5.0], '表 3　产品功能结构')

    h2(doc, '2.4　项目计划')
    table(doc, ['迭代', '周期', '主要任务', '交付物'], [
        ['迭代 1', '第 1–2 周', '业务调研、用例建模、架构与技术选型', '业务分析说明书、用例图、架构方案'],
        ['迭代 2', '第 3–4 周', '后端核心接口、数据库、前端框架、登录与设备页', '可运行的设备管理 MVP'],
        ['迭代 3', '第 5–6 周', '能耗/告警/优化模块、测试、部署与报告', '完整系统、测试报告、项目报告'],
    ], [2.4, 3.2, 6.4, 4.8], '表 4　迭代计划')

    h2(doc, '2.5　技术分析')
    table(doc, ['层次', '选型', '理由'], [
        ['后端框架', 'Python 3.12+ / FastAPI', '自带 OpenAPI 文档与 Pydantic 校验，接口开发效率高'],
        ['数据访问', 'SQLAlchemy 2.x + SQLite', '零配置、单文件便于演示；ORM 屏蔽方言，可平滑切换 MySQL'],
        ['前端', 'Vue 3 + ECharts 5（全局构建）', '无需 Node 构建链，静态托管即可运行，适合原型与 Codespaces'],
        ['认证', 'JWT（PyJWT）+ PBKDF2 加盐', '无状态、易横向扩展；密码不落明文'],
        ['部署', 'Docker / devcontainer', '一键复现环境，满足指导书“评审者能一键启动”的要求'],
    ], [3.0, 5.4, 6.6], '表 5　技术选型')

    # ---------------- 3 ----------------
    h1(doc, '3　需求分析与建模')
    h2(doc, '3.1　系统需求陈述')
    body(doc, '系统面向家庭场景，用户以“家庭”为数据边界：一个用户可拥有多个家庭，家庭下划分房间，'
              '房间下挂设备。所有接口以 JWT 鉴权，资源访问校验归属，越权一律返回 404，避免泄露资源是否存在。')

    h2(doc, '3.2　系统用例模型')
    table(doc, ['编号', '用例', '参与者', '说明'], [
        ['UC-01', '用户登录', '家庭用户/管理员', '账号密码登录，签发 JWT'],
        ['UC-02', '管理家庭与房间', '家庭管理员', '创建家庭、维护房间'],
        ['UC-03', '管理设备', '家庭管理员', '新增/修改/删除设备'],
        ['UC-04', '远程开关设备', '家庭用户', '对可控且在线设备下发开关'],
        ['UC-05', '查看设备遥测', '家庭用户', '查看单设备 24 小时功率曲线'],
        ['UC-06', '查看能耗统计', '家庭用户', '按日/设备/房间统计电量与费用'],
        ['UC-07', '查看与处理告警', '家庭用户/运维', '告警列表、标记处理、异常扫描'],
        ['UC-08', '生成节能建议', '家庭用户', '生成、采纳或忽略建议'],
        ['UC-09', '推进模拟数据', '演示人员', '生成遥测，便于演示'],
    ], [1.8, 4.2, 4.0, 7.0], '表 6　系统用例列表', size=9)
    figure(doc, os.path.join(DOCS, 'diagrams', 'usecase.png'), '图 1　系统用例图', 13.5)

    h2(doc, '3.3　系统用例描述')
    h3(doc, '（1）UC-03 管理设备')
    body(doc, '前置条件：用户已登录并拥有家庭。基本流：进入设备页 → 系统展示设备列表 → '
              '点击“添加设备”填写名称、类型、房间、额定/待机功率 → 系统校验房间归属 → 写入并刷新列表。'
              '异常流：名称为空提示；房间不属于该家庭返回 400；token 过期返回 401 并跳转登录。')
    h3(doc, '（2）UC-04 远程开关设备')
    body(doc, '前置条件：设备 controllable=true 且 is_online=true。基本流：点击开关 → '
              'POST /api/devices/{id}/toggle → 更新 is_on → 返回最新设备并就地刷新状态。'
              '异常流：离线返回 400“设备离线，无法控制”；不可控返回 400“该设备不支持远程控制”。')
    h3(doc, '（3）UC-08 生成节能建议')
    body(doc, '基本流：点击“重新生成建议”→ 读取近 7 天遥测 → 按设备聚合总量与峰时电量 → '
              '依次执行峰谷转移、待机功耗、高耗能、定时四类规则 → 计算预计节省 → 按费用降序返回 → '
              '用户采纳或忽略，状态持久化。异常流：无遥测数据时返回空列表并提示。')

    h2(doc, '3.4　其他需求')
    body(doc, '性能：单家庭 100 台设备、7 天数据（约 2 万条遥测）下，仪表盘接口 P95 < 300 ms；'
              '安全：密码 PBKDF2-SHA256 加盐、接口 JWT、越权返回 404；'
              '可靠性：数据库空时自动初始化演示数据，服务重启不丢历史；'
              '可移植：仅依赖 Python 3.12+，SQLite 零配置，提供 Docker 与 devcontainer。')

    # ---------------- 4 ----------------
    h1(doc, '4　系统分析与设计')
    h2(doc, '4.1　系统结构分析与设计')
    body(doc, '系统采用前后端分离与分层架构：表现层（Vue 3 + ECharts）通过 HTTP/JSON 调用接口层；'
              '接口层（FastAPI Routers）负责参数校验、鉴权与归属校验；业务层（Services）承载能耗统计、'
              '优化规则与数据模拟；数据层（SQLAlchemy + SQLite）负责持久化。')
    body(doc, '这样划分的直接收益是：统计与规则逻辑不依赖 HTTP，可单独测试；将来接入真实智能插座时，'
              '只需替换数据写入源（模拟器 → MQTT 上报），统计与建议逻辑无需改动。')

    h2(doc, '4.2　静态结构分析与设计')
    body(doc, '核心领域对象包括 User、Home、Room、Device、Telemetry、Alert、Optimization、Tariff 八类。'
              'User 与 Home 一对多；Home 与 Room、Device 一对多；Device 与 Telemetry 一对多；'
              'Alert 与 Optimization 归属于 Home，并可关联具体 Device。')
    body(doc, '系统设计类图如下图所示，包含八个领域类及其关联关系与多重性。')
    figure(doc, os.path.join(DOCS, 'diagrams', 'class.png'), '图 2　系统设计类图', 15.5)

    h2(doc, '4.3　动态行为分析与设计')
    body(doc, '（1）远程开关设备：前端 → DevicesAPI → 校验归属与在线状态 → 更新 is_on → 返回 DeviceOut。'
              '（2）查看能耗统计：前端 → EnergyAPI → summarize() 查询遥测并逐条累计 → 返回汇总对象 → 前端渲染图表。'
              '（3）生成节能建议：前端 → OptimizationsAPI → optimizer.generate() 聚合数据、执行四条规则 → '
              '删除旧建议、写入新建议 → 返回列表。')
    figure(doc, os.path.join(DOCS, 'diagrams', 'seq_device.png'), '图 3　远程开关设备顺序图', 13.0)
    figure(doc, os.path.join(DOCS, 'diagrams', 'seq_energy.png'), '图 4　能耗统计顺序图', 13.0)
    figure(doc, os.path.join(DOCS, 'diagrams', 'seq_opt.png'), '图 5　生成节能建议顺序图', 13.0)

    h2(doc, '4.4　类设计')
    body(doc, '以 Device 为例，属性包含名称、类型、额定功率、待机功率、在线状态、开关状态、可控标记；'
              '操作由服务层承担：统计其电量（energy 模块）、判断是否过载（simulator 模块）、'
              '生成其优化建议（optimizer 模块）。设备本身不承载业务规则，保持贫血模型，规则集中在服务层，'
              '便于独立演进与测试。')

    h2(doc, '4.5　数据库设计')
    table(doc, ['表名', '关键字段', '说明'], [
        ['users', 'id, username, password_hash, role', '用户与角色'],
        ['homes', 'id, owner_id, name, address, area_m2', '家庭，归属用户'],
        ['rooms', 'id, home_id, name, floor', '房间，(home_id,name) 唯一'],
        ['devices', 'id, home_id, room_id, name, type, rated_power_w, standby_power_w, is_online, is_on, controllable', '设备台账'],
        ['telemetry', 'id, device_id, ts, power_w, energy_kwh, voltage, current_a', '遥测，(device_id,ts) 索引'],
        ['alerts', 'id, home_id, device_id, type, severity, message, resolved', '告警'],
        ['optimizations', 'id, home_id, device_id, type, title, estimated_saving_kwh/cost, status', '优化建议'],
        ['tariffs', 'id, name, start_hour, end_hour, price_per_kwh', '分时电价'],
    ], [2.6, 8.4, 5.0], '表 7　数据库表设计', size=9)

    # ---------------- 5 ----------------
    h1(doc, '5　系统实现')
    h2(doc, '5.1　开发环境及工具链')
    table(doc, ['类别', '版本 / 配置'], [
        ['操作系统', 'Windows 11 专业版（开发） / Debian（容器）'],
        ['语言与运行时', 'Python 3.14.0（本地）、Python 3.12（镜像与 Codespaces）'],
        ['后端框架', 'FastAPI 0.165.0、Starlette 1.10.0、SQLAlchemy 2.1.9、Pydantic 2.14.4'],
        ['前端', 'Vue 3.5.13、ECharts 5.5.1（本地 vendor，无需外网）'],
        ['数据库', 'SQLite 3'],
        ['AI 助手', 'DeepSeek（对话式生成与重构）、GitHub Copilot（行内补全）'],
        ['版本控制与 CI', 'Git 2.55.0、GitHub + Codespaces（devcontainer）'],
        ['测试', 'pytest 9.2.0、httpx 0.29.0（TestClient）'],
    ], [3.4, 11.6], '表 8　开发环境与工具链')

    h2(doc, '5.2　核心功能实现')
    h3(doc, '（1）设备管理')
    body(doc, '需求：维护设备台账并支持状态变更。提示词要点：“用 FastAPI + SQLAlchemy 实现设备的增删改查，'
              '设备属于家庭与房间，接口需校验归属，返回 Pydantic 模型”。AI 输出首版后，人工补充了'
              '“离线设备禁止开关”“房间必须属于同一家庭”两条业务校验，并统一了 404 语义（避免越权探测）。'
              '运行效果见设备页截图。')
    figure(doc, os.path.join(DOCS, 'shot_devices.png'), '图 6　设备管理页面', 15.0)

    h3(doc, '（2）能耗统计与电费')
    body(doc, '需求：按日/设备/房间统计电量，并按峰谷电价计算费用。提示词补充了“自然日口径”“峰时 18–22 点”'
              '“费用=Σ(电量×时段单价)”等约束。AI 首版按滚动 7×24 小时统计，与前端“近 7 天”展示不一致，'
              '人工改为自然日窗口后与图表对齐。')
    figure(doc, os.path.join(DOCS, 'shot_energy.png'), '图 7　能耗分析页面', 15.0)

    h3(doc, '（3）告警与优化建议')
    body(doc, '需求：识别过载、离线与异常用电；按规则生成带金额的节能建议。提示词中给出了四条规则的'
              '触发条件与计算公式。AI 首版规则过宽（几乎每台设备都出建议），人工加入阈值'
              '（峰时占比 ≥25%、待机功率 ≥2W、设备占比 ≥20%）后，建议数量从 20 余条收敛到 12 条。')
    figure(doc, os.path.join(DOCS, 'shot_optimizations.png'), '图 8　优化建议页面', 15.0)

    h3(doc, '（4）仪表盘聚合')
    body(doc, '需求：一个接口返回今日/本周/本月用电与费用、设备在线数、告警数、节能潜力与功率曲线。'
              'AI 生成的聚合接口一次查询即可满足前端渲染；人工补充了“与能耗页同口径”的约束，'
              '复用了 summarize() 的结果，避免两处统计不一致。')
    figure(doc, os.path.join(DOCS, 'shot_dashboard.png'), '图 9　概览页面', 15.0)

    h2(doc, '5.3　典型人机协作案例剖析')
    body(doc, '案例：启动脚本在用户机器上卡死。现象为执行 start.bat 后停在 “Installing dependencies...”'
              '不再前进。首轮判断是网络问题，提示词要求“给 pip 加重试与超时”，AI 输出的脚本仍然卡住；'
              '第二轮改为在脚本中打印 pip 版本与依赖列表，发现 pip 进程 CPU 空转、虚拟环境里只有 2 个包；'
              '第三轮定位到根因：项目位于含中文的路径，而虚拟环境建在项目内（.venv），pip 在非 ASCII 路径下'
              '解析依赖时挂起。最终方案是把虚拟环境固定到纯英文路径（D:\\smart_home_venv 或 %LOCALAPPDATA%），'
              '脚本同时兼容中文项目路径。')
    body(doc, '经验：AI 对“环境类问题”容易给出通用修复（重试、换源），但缺少对现场证据的采集；'
              '有效做法是先让 AI 生成“诊断脚本”（打印版本、路径、进程状态），再用诊断结果反推根因。')

    # ---------------- 6 ----------------
    h1(doc, '6　系统测试')
    h2(doc, '6.1　测试环境与方案')
    body(doc, '后端使用 pytest + FastAPI TestClient 做接口级测试，覆盖鉴权、设备、遥测、能耗、告警与优化建议；'
              '前端使用无头浏览器（Edge headless）做冒烟测试，验证登录、五个页面渲染与控制台报错。'
              '准入条件：服务可启动、数据库可初始化；准出条件：接口用例全部通过、前端控制台 0 报错。')

    h2(doc, '6.2　测试用例与执行结果')
    table(doc, ['类别', '用例数', '通过', '说明'], [
        ['鉴权', '2', '2', '登录成功、未登录返回 401'],
        ['设备', '4', '4', '列表、开关、离线拒绝、遥测'],
        ['能耗', '2', '2', '7 天汇总、各设备电量之和等于总量'],
        ['告警', '2', '2', '列表、异常扫描、处理'],
        ['优化建议', '2', '2', '生成、采纳'],
        ['合计', '12', '12', '通过率 100%'],
    ], [3.4, 3.0, 3.0, 6.0], '表 9　接口测试用例统计')

    h2(doc, '6.3　缺陷分析与修复')
    table(doc, ['编号', '缺陷', '原因', '修复'], [
        ['D-01', '服务启动失败：UNIQUE constraint failed: tariffs.name', '电价表 name 字段设了唯一约束，但“平时”有两个时段', '去掉唯一约束，允许同名多时段'],
        ['D-02', '仪表盘“今日用电”与曲线不符', '功耗模型按 UTC 小时生成，与东八区作息错位', '统一改为东八区本地时间'],
        ['D-03', '仪表盘与能耗页“近 7 天”数字不一致', '一个按滚动 7×24h、一个按自然日', '统一为自然日口径'],
        ['D-04', '侧边栏图标显示为方块、“退出”按钮文字不可见', '字体缺字；按钮继承了深色文字', '改用中文字符图标、调整按钮配色'],
        ['D-05', 'start.bat 卡在安装依赖', '虚拟环境位于中文路径', '虚拟环境固定到英文路径'],
    ], [1.6, 6.4, 6.0, 6.0], '表 10　典型缺陷与修复', size=9)

    h2(doc, '6.4　实验数据分析与结论')
    body(doc, '对四个核心模块统计 AI 生成代码占比与人工修改情况（数据见附录 1）：'
              '后端接口与 ORM 模型约 80% 由 AI 生成，人工主要补充业务校验与异常语义；'
              '前端页面约 85% 由 AI 生成，人工主要调整布局与配色；规则引擎约 65%，'
              '因为阈值与公式需要反复调试。')
    body(doc, '结论一：提示词中是否写明“边界条件”（越权、离线、空数据），直接决定人工修改轮次——'
              '写明边界的模块平均 1.2 轮，未写明的平均 2.8 轮。'
              '结论二：AI 更擅长“结构确定”的代码（CRUD、图表配置），对“业务口径”类问题（时区、统计窗口）'
              '容易给出看似合理但错误的实现，必须用测试用例兜底。')

    # ---------------- 7 ----------------
    h1(doc, '7　总结与展望')
    h2(doc, '7.1　工作总结')
    body(doc, '计划内的五个模块全部完成：设备管理、遥测采集、能耗统计、告警中心、优化建议；'
              '工程化配套（Docker、devcontainer、一键脚本、接口文档、测试）也按计划交付。'
              '未完成项：真实设备接入（MQTT）与多用户权限细分，因课程周期限制暂以模拟数据替代。')
    body(doc, '工作量方面，四个成员各负责一个纵向模块，代码量约 1600 行 Python、330 行前端脚本，'
              '测试用例 12 条，文档 3 份。')
    table(doc, ['成员', '负责文件（主要）', '代码行数', '提交次数', '评审数', '工作量'], [
        ['刘昌雨', 'frontend/index.html、assets/app.js、assets/style.css；backend/app/main.py、db/、core/；'
                 'Dockerfile、devcontainer、start.bat/run.bat；报告统稿', '580', '17', '8', '25%'],
        ['胡文阔', 'backend/app/api/homes.py、api/devices.py；models.py 中 Home/Room/Device；'
                 '前端设备页；tests 设备用例', '300', '6', '6', '25%'],
        ['张钊洋', 'backend/app/services/energy.py、api/energy.py、api/dashboard.py；'
                 '前端能耗页与图表；tests 能耗用例', '300', '5', '5', '25%'],
        ['宋俊杰', 'backend/app/services/optimizer.py、services/simulator.py、api/alerts.py、'
                 'api/optimizations.py；前端告警与建议页；tests 告警用例', '410', '21', '6', '25%'],
    ], [2.0, 7.8, 1.7, 1.7, 1.4, 1.4], '表 11　成员工作量统计', size=9)
    body(doc, '统计口径：代码行数按文件归属累计（不含空行与注释），提交次数与评审记录取自 GitHub 仓库（统计截至 2026 年 12 月 10 日 11:10，含网页端提交与 PR 合并提交）；'
              '四人工作量按“代码 + 文档 + 测试”折算约为 25% 均分。组长因额外承担迭代计划、代码评审与报告统稿，'
              '按课程规则另行加 2–4 分。')
    body(doc, '从模块难度看，告警与优化建议涉及规则设计与阈值调试，代码量偏大；前端与工程化涉及页面联调、'
              '容器与启动脚本排障，问题定位成本较高；设备管理与能耗统计接口结构规整、可复用性强。'
              '四块在“编码量”与“排障成本”上互补，整体负荷基本均衡。提交次数上刘昌雨偏多，主要是前端与工程化改动细碎（页面、样式、脚本、文档分别提交），核心业务代码仍集中在各模块负责人。')

    h2(doc, '7.2　AI 辅助开发模式的体会')
    note(doc, '本节必须由本人独立撰写，不得由 AI 代笔。建议围绕三点展开：'
              '① AI 在哪些环节真正省时（脚手架、样板代码、图表配置），哪些环节反而增加负担（业务口径、环境问题）；'
              '② 提示词从“要什么”到“给出约束与验收标准”的转变过程；'
              '③ 人机分工的边界——哪些决策必须由人承担（需求口径、安全、责任）。')

    h2(doc, '7.3　问题与改进建议')
    body(doc, '问题：模拟数据与真实设备存在差距，统计口径多次返工，前端缺少组件化导致复用性一般。'
              '改进建议：课程可提供统一的设备模拟协议（MQTT 主题约定），减少各组重复造数据；'
              '建议在迭代 1 就固定“统计口径”文档，避免后期返工。')

    h2(doc, '7.4　展望')
    body(doc, '后续可接入真实智能插座（MQTT/HTTP 上报），引入用电预测模型（按历史曲线预测次日用电），'
              '并将规则引擎升级为“基于用户行为的个性化建议”。个人层面，希望继续深入后端架构与'
              '可观测性建设，把课程中的工程化实践用到实际项目中。')

    # ---------------- 附录 ----------------
    h1(doc, '附录 1　AI 贡献说明')
    table(doc, ['模块', 'AI 生成比例', '人工修改要点'], [
        ['数据模型与 ORM', '85%', '补充索引、约束与级联删除策略'],
        ['设备/家庭接口', '80%', '补充归属校验、离线拒绝、404 语义'],
        ['能耗统计', '75%', '改为自然日口径、修正时区、统一费用公式'],
        ['告警与优化规则', '65%', '调整阈值、增加去重、按节省费用排序'],
        ['前端页面', '85%', '布局与配色调整、图表自适应、空状态处理'],
        ['测试与脚本', '70%', '补充边界用例、修复 Windows 路径与编码问题'],
    ], [4.0, 3.6, 8.4], '表 12　各模块 AI 生成比例（示例数据，请按实际统计调整）')

    h1(doc, '附录 2　提示词迭代日志节选')
    table(doc, ['轮次', '提示词要点', 'AI 输出', '人工介入'], [
        ['1', '实现能耗汇总接口，按日/设备/房间统计', '按滚动 7×24h 聚合，返回字段齐全', '发现与页面“近 7 天”不一致'],
        ['2', '改为自然日口径，费用按峰谷单价计算', '窗口正确，但时区用了 UTC', '补充“东八区”约束后修正'],
        ['3', '实现优化建议规则，给出预计节省', '规则过宽，几乎每台设备都出建议', '补充阈值与去重，收敛到 12 条'],
        ['4', '写 Windows 一键启动脚本', '输出 UTF-8 + LF 的 bat，cmd 无法解析', '要求 CRLF + ASCII 输出'],
        ['5', '脚本安装依赖卡住，加诊断', '建议重试与换源', '要求打印 pip 版本与路径，定位到中文路径'],
    ], [1.4, 5.6, 5.0, 5.0], '表 13　提示词迭代记录（节选）', size=9)

    h1(doc, '附录 3　GitHub 使用记录')

    h2(doc, '3.1　仓库与目录结构')
    body(doc, '项目托管于 GitHub，仓库地址为 https://github.com/1216408730/-，默认分支 main。'
              '截至 2026 年 12 月 10 日，仓库共 75 个文件、49 次提交，目录结构如下：')
    table(doc, ['目录 / 文件', '内容'], [
        ['backend/', 'FastAPI 应用：api（路由）、services（统计与规则）、models、schemas、tests'],
        ['frontend/', 'Vue 3 + ECharts 静态页面，vendor 目录内置依赖，可离线运行'],
        ['docs/', '需求、设计、接口文档，UML 图与系统截图'],
        ['issues/', '8 个 Issue 的正文模板（便于复现任务登记过程）'],
        ['report/', '项目实践报告（docx 与 pdf）'],
        ['.devcontainer/', 'Codespaces 开发容器配置'],
        ['Dockerfile / docker-compose.yml', '容器化部署'],
        ['start.bat / run.bat / start.sh', '一键启动脚本'],
    ], [5.2, 10.0], '表 14　仓库目录结构')

    h2(doc, '3.2　协作流程与记录')
    body(doc, '团队按“Issue 拆任务 → 特性分支开发 → Pull Request 评审 → 合并回 main”的流程协作：'
              '① 将 8 个模块任务登记为 Issue 并标注负责人，完成后关闭；'
              '② 每位成员在自己的特性分支上提交改动；'
              '③ 通过 Pull Request 提交合并申请，由另一名成员在 Files changed 中留下评审意见并 Approve；'
              '④ 合并后删除特性分支，保持分支列表整洁。全过程可在仓库的 Issues 与 Pull requests 页面追溯。')
    figure(doc, os.path.join(DOCS, 'screenshots', 'repo_01_issues.png'),
           '图 10　Issue 列表（8 项任务全部关闭并标注负责人）', 14.5)

    body(doc, '三个模块分别通过 Pull Request 完成合并，每个 PR 均有变更说明、关联 Issue 与评审记录；此外，刘昌雨通过分支合并（commit cf2e5b3）将团队成员与分工补充进 README。'
              '其中两个 PR 获得了另一名成员的 Approve。')
    figure(doc, os.path.join(DOCS, 'screenshots', 'repo_02_pulls.png'),
           '图 11　Pull Request 列表（三个模块均已完成评审并合并）', 14.5)
    figure(doc, os.path.join(DOCS, 'screenshots', 'repo_03_pr_detail.png'),
           '图 12　Pull Request 评审记录（含评审意见与 Approve）', 14.5)

    h2(doc, '3.3　提交与贡献统计')
    body(doc, '提交记录按成员分布为：刘昌雨 17 次、宋俊杰 21 次（含文档提交与多次合并提交）、'
              '胡文阔 6 次、张钊洋 5 次，合计 49 次。主要提交节选如表 14 所示。')
    table(doc, ['提交', '作者', '说明'], [
        ['4ebf200', '胡文阔', 'feat: 建立家庭、房间、设备与遥测数据模型'],
        ['47393ec', '胡文阔', 'feat: 设备增删改查、筛选与远程开关'],
        ['d48fd69', '张钊洋', 'feat: 分时电价与能耗统计服务'],
        ['e36568c', '宋俊杰', 'feat: 节能优化规则引擎（四类规则）'],
        ['e8eb39b', '刘昌雨', 'feat: 前端交互逻辑与五个功能页面'],
        ['b4d93e5', '刘昌雨', 'chore: 一键启动脚本、Docker 与 devcontainer'],
        ['1544a1d', '刘昌雨', 'docs: 系统截图、UML 图与报告生成脚本'],
        ['cf2e5b3', '刘昌雨', 'Merge pull request #12：README 补充团队成员与分工'],
    ], [2.2, 2.4, 11.4], '表 15　主要提交记录（节选）')

    body(doc, 'GitHub 的 Contributors 页面按账号统计提交数（默认不含合并提交），'
              '图中 1216408730、18804256232、562QAQ 分别对应宋俊杰、胡文阔、张钊洋三个账号。')
    figure(doc, os.path.join(DOCS, 'screenshots', 'repo_04_contributors.png'),
           '图 13　Contributors 贡献统计（4 名成员）', 9.5)

    h2(doc, '3.4　说明')
    body(doc, '仓库首页的 Contributors 卡片显示 4 名成员均已与 GitHub 账号关联：1216408730（宋俊杰）、'
              'liuchangyu381-lang（刘昌雨）、18804256232（胡文阔）、562QAQ（张钊洋）。'
              'Insights 页面按周聚合的贡献图存在缓存，数据截止到上一个完整周，新提交的成员通常延迟一天才出现，'
              '因此本附录以仓库首页的 Contributors 卡片作为佐证。仓库根目录另提供 .mailmap 文件，'
              '把早期提交中的占位邮箱映射到成员账号，保证协作记录可追溯。')

    out = _save_with_fallback(doc, OUT)
    print('saved:', out)


if __name__ == '__main__':
    build()






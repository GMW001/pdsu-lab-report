#!/usr/bin/env python3
"""Fill the golden 《数据结构与算法》 experiment-report form with generated content.

The script edits OOXML directly with the Python standard library, so no python-docx
or Office installation is required. It preserves the sample document's table
geometry, borders, row heights, fonts, bold heading runs and paragraph styles.

Usage:
  python build_report.py --sanitize --sample GOLDEN.docx --out assets/report_base.docx
  python build_report.py --build --data data.json --out report.docx [--flowchart spec.json]
  python build_report.py --build --data data.json --out report.docx --no-typography
  python build_report.py --apply-typography --docx report.docx
  python build_report.py --verify --docx report.docx
  python build_report.py --list-fields

--build applies the body typography spec by default (中文宋体 / 西文 Times New
Roman / 五号 / 固定值 20 磅 / 段前后 0 行); --no-typography restores the exact
golden-sample formatting. --verify byte-compares non-body parts against the base
(preserved=OK) and reports typography=PASS/FAIL with violation details.
"""

import argparse
import copy
import importlib.util
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

# XML 1.0 (5th ed.) 合法字符范围：#x9 | #xA | #xD | [#x20-#xD7FF] |
# [#xE000-#xFFFD] | [#x10000-#x10FFFF]。其余字符（C0 控制字符、未配对
# 代理项、U+FFFE/U+FFFF）写进 <w:t> 会让 word/document.xml 无法解析，
# Word 直接报「文档已损坏」（D-01）。此范围与 W3C XML 1.0 §2.2、
# python-docx 的 illegal_xml_chars_RE 一致；\t \n \r 本身合法，予以保留。
ILLEGAL_XML_CHARS_RE = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]"
)


def sanitize_xml_text(text):
    """Strip characters XML 1.0 forbids, so user-pasted code/logs stay safe."""
    return ILLEGAL_XML_CHARS_RE.sub("", str(text))


# (table ordinal, row ordinal, tc ordinal, data key)
# tc ordinal = position among real <w:tc> children in the row (merged placeholders excluded).
FIELDS = [
    (1, 1, 2, "学生姓名"),
    (1, 1, 4, "学号"),
    (1, 1, 6, "实验成绩"),
    (1, 2, 2, "专业"),
    (1, 2, 4, "班级"),
    (1, 2, 6, "实验日期"),
    (1, 3, 2, "课程名称"),
    (1, 3, 4, "任课教师"),
    (1, 4, 2, "实验名称"),
    (1, 4, 4, "实验序号"),
    (1, 5, 2, "实验地点"),
    (1, 5, 4, "实验台号"),
    (1, 5, 6, "指导教师"),
    (1, 6, 1, "一_实验目的及要求"),
    (1, 7, 1, "二_实验内容"),
    (1, 8, 1, "三_实验设备与环境"),
    (1, 9, 1, "四_实验设计方案"),
    (2, 1, 1, "五_实验结果"),
    (2, 2, 1, "六_实验小结"),
    (3, 1, 1, "附录"),
]
# Sections are the full-width cells: table 1 rows 6-9, all of table 2, and table 3.
SECTION_KEYS = {key for table_no, row_no, _, key in FIELDS if (table_no == 1 and row_no >= 6) or table_no >= 2}
# v1.3.8: 三、实验设备与环境 由用户自行填写，skill 不写入（保留模板空白）。
# 其余正文字段才是 skill 的填充范围。
NO_FILL_KEYS = {"三_实验设备与环境"}
FILL_KEYS = SECTION_KEYS - NO_FILL_KEYS
# Cells that can host an embedded flowchart (same keys as flowchart.CELL_MAP;
# derived here so the two modules stay independent until D-11 is addressed).
SECTION_CELLS = [key for _, _, _, key in FIELDS if key in SECTION_KEYS]

# 每个正文字段的首行必须逐字等于模板标题（references/format-spec.md
# 「各节首行必须逐字照抄」）。样本里的怪癖也要照抄：二、四、附录没有「二、」
# 「四、」「七、」前缀，一的标题带着模板的格式提示文字。
# 该契约此前只写在文档里，给错首行会静默产出（D-12）；现在 build() 直接拒绝，
# verify() 也会输出 section_titles=PASS/FAIL。
SECTION_TITLES = {
    "一_实验目的及要求": "一、实验目的及要求（格式：宋体，五号字体，行间距：固定值20磅）",
    "二_实验内容": "实验内容（或实验原理、实验拓扑）",
    "四_实验设计方案": "实验设计方案（包括实验步骤、设计思想、算法描述或开发流程等）",
    "五_实验结果": "五、实验结果（包括设计效果、测试数据、运行结果等）",
    "三_实验设备与环境": "三、实验设备与环境",
    "六_实验小结": "六、实验小结（包括收获、心得体会、注意事项、存在问题及解决办法、建议等）",
    "附录": "附录（包括作品、流程图、源程序及命令清单等）",
}
BUNDLED_BASE = Path(__file__).resolve().parents[1] / "assets" / "report_base.docx"

# ---------------------------------------------------------------------------
# 正文排版规范（用户给定，优先于 golden 样本的逐格原样）
#   中文宋体 / 西文 Times New Roman / 五号(10.5pt) / 行距固定值 20 磅
#   段前 0 行、段后 0 行 / 左对齐 / 与网格对齐 / 自动调整右缩进
#   大纲级别正文文本 / 从左向右 / 文本前后缩进 0 字符 / 首行缩进 2 字符
# OOXML 单位换算：字号 = 半点 (10.5pt -> 21)；行距 = twips (20pt x 20 -> 400)
#   字符缩进 = 1/100 字符 (2 字符 -> 200)；首行后备值 = 420 twips (2 x 10.5pt x 20)
# ---------------------------------------------------------------------------
TYPO = {
    "ascii": "Times New Roman", "hAnsi": "Times New Roman",
    "eastAsia": "宋体", "cs": "Times New Roman",
    "sz": "21", "szCs": "21", "jc": "left",
    "line": "400", "lineRule": "exact",
    "before": "0", "after": "0", "beforeLines": "0", "afterLines": "0",
    "beforeAutospacing": "0", "afterAutospacing": "0",
    "snapToGrid": "1", "adjustRightInd": "1",
    "ind_left": "0", "ind_right": "0",
    "ind_left_chars": "0", "ind_right_chars": "0",
    "ind_first_line_chars": "200", "ind_first_line": "420",
    "outline_lvl": "9", "bidi": "0",
}
# OOXML schema order — elements must be inserted at the right position.
PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
             "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd",
             "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
             "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
             "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
             "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
             "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl",
             "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"]
RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps",
             "strike", "dstrike", "outline", "shadow", "emboss", "imprint",
             "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing",
             "w", "kern", "position", "sz", "szCs", "highlight", "u", "effect",
             "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang",
             "eastAsianLayout", "specVanish", "oMath"]
VML_NS = "urn:schemas-microsoft-com:vml"


def ordered_child(parent, tag, order):
    """Get or create a child element without breaking OOXML schema order."""
    found = parent.find(W + tag)
    if found is not None:
        return found
    el = ET.Element(W + tag)
    idx = order.index(tag)
    for i, child in enumerate(list(parent)):
        name = child.tag.split("}")[-1]
        if name in order and order.index(name) > idx:
            parent.insert(i, el)
            return el
    parent.append(el)
    return el


def set_rpr(rpr):
    fonts = ordered_child(rpr, "rFonts", RPR_ORDER)
    for key in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(W + key, TYPO[key])
    for tag in ("sz", "szCs"):
        ordered_child(rpr, tag, RPR_ORDER).set(W + "val", TYPO[tag])
    # 正文字重必须是常规。基底是用 sanitize() 克隆出来的：如果原样本该节第一个
    # 正文段正好是小标题（如「实验一」），克隆出来的 body 模板就带 <w:b/>，
    # 于是整节正文全变粗；样式（如 Normal (Web)）也可能带粗体。写死 val=0
    # 才盖得住这两种继承（1.3.19）。
    for tag in ("b", "bCs"):
        ordered_child(rpr, tag, RPR_ORDER).set(W + "val", "0")


def has_drawing(p):
    for el in p.iter():
        if el.tag.startswith("{" + VML_NS) or el.tag in (W + "pict", W + "drawing", W + "object"):
            return True
    return False


def body_paragraphs(root, include_head=False):
    """Yield (key, paragraph) for body text paragraphs of section cells.

    Header cells (table 1 rows 1-5) and each section's first (heading)
    paragraph are intentionally excluded: they are the form skeleton and must
    stay identical to the golden sample. VML drawing paragraphs are skipped.
    """
    for table_no, row_no, tc_no, key in FIELDS:
        if key not in SECTION_KEYS:
            continue
        cell = get_cell(root, table_no, row_no, tc_no)
        ps = cell.findall(W + "p")
        for p in (ps if include_head else ps[1:]):
            if not has_drawing(p):
                yield key, p


def heading_paragraphs(root):
    """Yield (key, paragraph) for each section's first (title) paragraph.

    The title keeps its sample font / size / bold, but its paragraph spacing
    must still be 段前 0 行 / 段后 0 行: the sample's title paragraphs carry
    ``beforeAutospacing=1``, which Word shows as 「自动」 (1.3.19).
    """
    for table_no, row_no, tc_no, key in FIELDS:
        if key not in SECTION_KEYS:
            continue
        cell = get_cell(root, table_no, row_no, tc_no)
        ps = cell.findall(W + "p")
        if ps and not has_drawing(ps[0]):
            yield key, ps[0]


def apply_heading_spacing(root):
    """Normalise 段前 / 段后 to 0 行 on every section title paragraph.

    Only spacing is touched: the title keeps the sample's font, size and bold.
    """
    count = 0
    for _, p in heading_paragraphs(root):
        ppr = p.find(W + "pPr")
        if ppr is None:
            ppr = ET.Element(W + "pPr")
            p.insert(0, ppr)
        spacing = ordered_child(ppr, "spacing", PPR_ORDER)
        for key in ("before", "after", "beforeLines", "afterLines",
                    "beforeAutospacing", "afterAutospacing"):
            spacing.set(W + key, TYPO[key])
        count += 1
    return count


def apply_typography(root):
    """Force every body text paragraph to the required typography spec."""
    count = 0
    for _, p in body_paragraphs(root):
        ppr = p.find(W + "pPr")
        if ppr is None:
            ppr = ET.Element(W + "pPr")
            p.insert(0, ppr)
        spacing = ordered_child(ppr, "spacing", PPR_ORDER)
        for key in ("line", "lineRule", "before", "after", "beforeLines",
                    "afterLines", "beforeAutospacing", "afterAutospacing"):
            spacing.set(W + key, TYPO[key])
        ordered_child(ppr, "jc", PPR_ORDER).set(W + "val", TYPO["jc"])
        ordered_child(ppr, "snapToGrid", PPR_ORDER).set(W + "val", TYPO["snapToGrid"])
        ordered_child(ppr, "adjustRightInd", PPR_ORDER).set(W + "val", TYPO["adjustRightInd"])
        ordered_child(ppr, "outlineLvl", PPR_ORDER).set(W + "val", TYPO["outline_lvl"])
        ordered_child(ppr, "bidi", PPR_ORDER).set(W + "val", TYPO["bidi"])
        ind = ordered_child(ppr, "ind", PPR_ORDER)
        # 同时清掉模板自带的 twips 绝对值（如 left=420），避免 WPS 按绝对值
        # 渲染出 2 字符左边距，而 Word 按 *Chars 显示 0 的两套语义分歧。
        ind.set(W + "left", TYPO["ind_left"])
        ind.set(W + "right", TYPO["ind_right"])
        ind.set(W + "leftChars", TYPO["ind_left_chars"])
        ind.set(W + "rightChars", TYPO["ind_right_chars"])
        ind.set(W + "firstLineChars", TYPO["ind_first_line_chars"])
        ind.set(W + "firstLine", TYPO["ind_first_line"])
        set_rpr(ordered_child(ppr, "rPr", PPR_ORDER))  # paragraph mark font
        for run in p.iter(W + "r"):
            rpr = run.find(W + "rPr")
            if rpr is None:
                rpr = ET.Element(W + "rPr")
                run.insert(0, rpr)
            set_rpr(rpr)
        count += 1
    # 标题段只统一段前/段后，字体字号与加粗保持样本原样。
    count += apply_heading_spacing(root)
    return count


def check_typography(root):
    """Return (ok, checked_paragraphs, violations) for the body text spec."""
    violations = []
    checked = 0

    def gv(el, name):
        return None if el is None else el.get(W + name)

    for key, p in body_paragraphs(root):
        checked += 1
        ppr = p.find(W + "pPr")
        spacing = ppr.find(W + "spacing") if ppr is not None else None
        if gv(spacing, "line") != TYPO["line"] or gv(spacing, "lineRule") != TYPO["lineRule"]:
            violations.append(f"{key}: 行距不是固定值20磅")
        for tag, label in (("before", "段前"), ("after", "段后"),
                           ("beforeLines", "段前行数"), ("afterLines", "段后行数"),
                           ("beforeAutospacing", "段前自动间距"), ("afterAutospacing", "段后自动间距")):
            if gv(spacing, tag) not in ("0", None):
                violations.append(f"{key}: {label}不为0")
        jc = ppr.find(W + "jc") if ppr is not None else None
        if gv(jc, "val") != TYPO["jc"]:
            violations.append(f"{key}: 不是左对齐")
        ol = ppr.find(W + "outlineLvl") if ppr is not None else None
        if gv(ol, "val") != TYPO["outline_lvl"]:
            violations.append(f"{key}: 大纲级别不是正文文本")
        bd = ppr.find(W + "bidi") if ppr is not None else None
        if gv(bd, "val") != TYPO["bidi"]:
            violations.append(f"{key}: 方向不是从左向右")
        ind = ppr.find(W + "ind") if ppr is not None else None
        for tag, label, want in (("left", "文本之前缩进(twips)", TYPO["ind_left"]),
                                 ("right", "文本之后缩进(twips)", TYPO["ind_right"]),
                                 ("leftChars", "文本之前缩进(字符)", TYPO["ind_left_chars"]),
                                 ("rightChars", "文本之后缩进(字符)", TYPO["ind_right_chars"]),
                                 ("firstLineChars", "首行缩进(字符)", TYPO["ind_first_line_chars"])):
            if gv(ind, tag) != want:
                violations.append(f"{key}: {label}={gv(ind, tag)}，应为 {want}")
        for tag in ("snapToGrid", "adjustRightInd"):
            el = ppr.find(W + tag) if ppr is not None else None
            if gv(el, "val") == "0":
                violations.append(f"{key}: {tag}被关闭")
        for run in p.iter(W + "r"):
            rpr = run.find(W + "rPr")
            fonts = rpr.find(W + "rFonts") if rpr is not None else None
            for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
                if gv(fonts, attr) != TYPO[attr]:
                    violations.append(f"{key}: rFonts/{attr}={gv(fonts, attr)}")
            for tag in ("sz", "szCs"):
                el = rpr.find(W + tag) if rpr is not None else None
                if gv(el, "val") != TYPO[tag]:
                    violations.append(f"{key}: {tag}={gv(el, 'val')}")
            # 正文不得加粗：b=on 或缺失都可能继承到样本/样式的粗体（1.3.19）
            for tag in ("b", "bCs"):
                el = rpr.find(W + tag) if rpr is not None else None
                if gv(el, "val") not in ("0", "false", "off"):
                    violations.append(f"{key}: 正文被加粗（{tag}）")

    # 标题段：字体字号保持样本原样，但段前/段后必须是 0 行、无自动间距。
    for key, p in heading_paragraphs(root):
        checked += 1
        ppr = p.find(W + "pPr")
        spacing = ppr.find(W + "spacing") if ppr is not None else None
        for tag, label in (("before", "段前"), ("after", "段后"),
                           ("beforeAutospacing", "段前自动间距"),
                           ("afterAutospacing", "段后自动间距")):
            if gv(spacing, tag) not in ("0", None):
                violations.append(f"{key} 标题段: {label}不为0")
    return (not violations, checked, violations)


def atomic_write_package(docx_path, entries, backup=False):
    """Write a whole OOXML package atomically: sibling temp file -> os.replace.

    ``entries`` is an ordered list of ``(ZipInfo | str, bytes)``. Using a name
    string (or a fresh ``ZipInfo``) lets callers ADD parts, which
    ``atomic_replace_docx`` cannot do because it only rewrites existing ones --
    that gap is why ``embed_png.py`` used to write its output non-atomically.
    """
    target = Path(docx_path).resolve()
    if backup and target.exists():
        shutil.copy2(target, str(target) + ".bak")
    fd, tmp_name = tempfile.mkstemp(prefix=".dsa-rewrite-", suffix=".docx",
                                    dir=str(target.parent))
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for info, data in entries:
                zout.writestr(info, data)
        # Commit only after the temp file is proven readable and well-formed.
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:
                raise ValueError("temporary docx failed zip integrity check")
            ET.fromstring(z.read("word/document.xml"))
        os.replace(str(tmp), str(target))
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def atomic_replace_docx(docx_path, new_xml, parts, backup=False):
    """Rebuild a .docx atomically: sibling temp file -> validate -> os.replace.

    Pattern borrowed from python-atomicwrites: create the temp file in the SAME
    directory (so os.replace() stays on one filesystem and is atomic), and
    unlink it on any failure. The old code opened the target with mode "w",
    which truncated it before the replacement content was even built (D-07).
    Pass backup=True to keep a .bak copy before the first in-place rewrite.

    Adding or removing parts is not possible here; use ``atomic_write_package``
    for that (e.g. embedding a PNG also adds ``word/media/*``).
    """
    entries = [(info, new_xml if info.filename == "word/document.xml" else data)
               for info, data in parts]
    atomic_write_package(docx_path, entries, backup=backup)


def rewrite_document_xml(docx_path, root, backup=False):
    """Replace word/document.xml in-place, keeping all other parts byte-identical.

    The write is atomic and pre-validated: a failure never truncates the
    original file (D-07 / D-01).
    """
    with zipfile.ZipFile(docx_path) as zin:
        parts = [(info, zin.read(info.filename)) for info in zin.infolist()]
    orig = next((data for info, data in parts
                 if info.filename == "word/document.xml"), None)
    try:
        xml = serialize_document(root, orig)
    except (ET.ParseError, UnicodeEncodeError) as exc:
        raise ValueError(
            f"refuse to rewrite invalid word/document.xml: {type(exc).__name__}: {exc}"
        ) from exc
    atomic_replace_docx(docx_path, xml, parts, backup=backup)


def apply_typography_docx(docx_path, backup=False):
    root = read_xml(docx_path)
    count = apply_typography(root)
    rewrite_document_xml(docx_path, root, backup=backup)
    return count


def register_namespaces(xml_bytes):
    head = xml_bytes[:4000].decode("utf-8", errors="ignore")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', head):
        # ET 自己会产出 ns0 / ns1 这类前缀，register_namespace 拒绝注册它们
        # （"Prefix format reserved for internal use"）。解包重打包后的文件
        # 会带上这种前缀，直接跳过即可。
        if re.fullmatch(r"ns\d+", prefix):
            continue
        ET.register_namespace(prefix, uri)
    m = re.search(r'xmlns="([^"]+)"', head)
    if m:
        ET.register_namespace("", m.group(1))


def read_xml(docx_path):
    with zipfile.ZipFile(docx_path) as z:
        xml_bytes = z.read("word/document.xml")
    register_namespaces(xml_bytes)
    return ET.fromstring(xml_bytes)


def serialize_document(root, original_xml=None):
    """Serialize root, restoring xmlns declarations Word's mc:Ignorable needs.

    ElementTree drops namespace declarations that are not used by any element
    in the tree. Word-written templates declare many prefixes on <w:document>
    and list them in mc:Ignorable even when unused; after a plain tostring()
    those prefixes are undeclared and Word rejects the file as "corrupt".
    Re-inject the original declarations of every prefix mc:Ignorable names.
    """
    xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if original_xml:
        head = original_xml.decode("utf-8", errors="ignore")[:4000]
        declared = dict(re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', head))
        m = re.search(r'mc:Ignorable="([^"]+)"', head)
        if m:
            wanted = m.group(1).split()
            patch = []
            for prefix in wanted:
                if prefix not in declared:
                    continue
                if ('xmlns:%s="%s"' % (prefix, declared[prefix])).encode() in xml:
                    continue
                patch.append(' xmlns:%s="%s"' % (prefix, declared[prefix]))
            if patch:
                # Insert before the root tag's closing '>', not after the tag
                # name (which would split the first attribute).
                start = xml.find(b"<w:document ")
                end = xml.find(b">", start)
                if start >= 0 and end > start:
                    xml = (xml[:end] + "".join(patch).encode("utf-8")
                           + xml[end:])
    ET.fromstring(xml)  # validate after patching
    return xml


def write_xml(root, docx_path, src_docx=None):
    """Rewrite word/document.xml inside a copy of src_docx (or build a minimal zip)."""
    # ET.tostring() 不会校验控制字符，必须显式 parse 一遍再落盘；否则会把
    # XML 非法的 document.xml 静默写进一个 zip 完好的 docx（D-01）。
    orig = None
    if src_docx:
        with zipfile.ZipFile(src_docx) as zin:
            orig = zin.read("word/document.xml")
    try:
        xml = serialize_document(root, orig)
    except (ET.ParseError, UnicodeEncodeError) as exc:
        raise ValueError(
            f"refuse to write invalid word/document.xml: {type(exc).__name__}: {exc}"
        ) from exc
    if src_docx:
        with zipfile.ZipFile(src_docx) as zin, zipfile.ZipFile(docx_path, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = xml if item.filename == "word/document.xml" else zin.read(item.filename)
                zout.writestr(item, data)
    else:
        with zipfile.ZipFile(docx_path, "w", zipfile.ZIP_DEFLATED) as zout:
            zout.writestr("word/document.xml", xml)


def get_tables(root):
    return root.find(W + "body").findall(W + "tbl")


def get_cell(root, table_no, row_no, tc_no):
    tables = get_tables(root)
    if table_no < 1 or table_no > len(tables):
        raise ValueError(f"table {table_no} not found")
    rows = tables[table_no - 1].findall(W + "tr")
    if row_no < 1 or row_no > len(rows):
        raise ValueError(f"row {row_no} not found in table {table_no}")
    tcs = rows[row_no - 1].findall(W + "tc")
    if tc_no < 1 or tc_no > len(tcs):
        raise ValueError(f"tc {tc_no} not found in table {table_no} row {row_no}")
    return tcs[tc_no - 1]


def first_rpr(cell):
    for run in cell.iter(W + "r"):
        rpr = run.find(W + "rPr")
        if rpr is not None:
            return copy.deepcopy(rpr)
    return None


def make_text_element(text):
    t = ET.Element(W + "t")
    t.set(XML_SPACE, "preserve")
    t.text = sanitize_xml_text(text)
    return t


def set_cell_single(cell, text):
    """Replace a header cell's content, keeping its first run's exact formatting."""
    ps = cell.findall(W + "p")
    if not ps:
        ps = [ET.SubElement(cell, W + "p")]
    p = ps[0]
    runs = p.findall(W + "r")
    rpr = first_rpr(cell)
    if runs:
        r = runs[0]
        for child in list(r):
            if child.tag in (W + "t", W + "br", W + "tab", W + "cr"):
                r.remove(child)
    else:
        r = ET.SubElement(p, W + "r")
        if rpr is not None:
            r.append(rpr)
    for extra in runs[1:]:
        p.remove(extra)
    for extra_p in ps[1:]:
        cell.remove(extra_p)
    r.append(make_text_element(text))


def set_cell_section(cell, lines):
    """Replace a section cell by cloned heading/body paragraphs from the golden sample."""
    lines = [str(x) for x in lines]
    ps = cell.findall(W + "p")
    if not ps:
        raise ValueError("section cell has no paragraph templates")
    head_p, body_p = ps[0], (ps[1] if len(ps) > 1 else ps[0])

    def ppr_of(p):
        ppr = p.find(W + "pPr")
        return copy.deepcopy(ppr) if ppr is not None else None

    def rpr_of(p):
        for run in p.findall(W + "r"):
            rpr = run.find(W + "rPr")
            if rpr is not None:
                return copy.deepcopy(rpr)
        return None

    head_ppr, body_ppr = ppr_of(head_p), ppr_of(body_p)
    head_rpr, body_rpr = rpr_of(head_p), rpr_of(body_p)

    # 1.3.21: 章节只有标题一段时 body_p 会回退成 head_p，正文模板因此带上
    # 标题的粗体，整节正文变粗。这里在源头剥掉 body 模板的 b/bCs，不再只
    # 依赖 apply_typography 里 set_rpr 的兜底（--no-typography 时也能对）。
    if body_p is head_p:
        if body_rpr is not None:
            for tag in ("b", "bCs"):
                for el in body_rpr.findall(W + tag):
                    body_rpr.remove(el)
        if body_ppr is not None:
            prpr = body_ppr.find(W + "rPr")
            if prpr is not None:
                for tag in ("b", "bCs"):
                    for el in prpr.findall(W + tag):
                        prpr.remove(el)

    for p in ps:
        cell.remove(p)

    for idx, line in enumerate(lines):
        p = ET.SubElement(cell, W + "p")
        ppr = copy.deepcopy(head_ppr) if idx == 0 else copy.deepcopy(body_ppr)
        if ppr is not None:
            num_pr = ppr.find(W + "numPr")
            if num_pr is not None:
                ppr.remove(num_pr)
            p.append(ppr)
        r = ET.SubElement(p, W + "r")
        rpr = copy.deepcopy(head_rpr) if idx == 0 else copy.deepcopy(body_rpr)
        if rpr is not None:
            r.append(rpr)
        r.append(make_text_element(line))


def split_lines(value):
    """Split a field value into paragraphs (one w:p per line).

    ``\\r`` is stripped so a CRLF-escaped JSON value cannot smuggle a carriage
    return into the first line and defeat the section-title check.
    """
    if isinstance(value, list):
        return ["" if x is None else str(x).rstrip("\r") for x in value]
    if value is None:
        return [""]
    return [line.rstrip("\r") for line in str(value).split("\n")]


def first_paragraph_text(cell):
    """Text of the cell's first ``w:p`` -- the section-title paragraph."""
    ps = cell.findall(W + "p")
    if not ps:
        return ""
    return "".join(t.text or "" for t in ps[0].iter(W + "t")).strip()


def title_mismatches(root, titles=None):
    """Return [(key, expected, actual)] for filled sections with a wrong title.

    Only fields the skill actually writes are checked, so a base template is
    reported as ``section_titles=SKIP`` by the caller instead of failing.
    """
    bad = []
    for table_no, row_no, tc_no, key in FIELDS:
        # 1.3.26: 只对 skill 真正写入的节校验首行；三节由用户/模板决定标题。
        if key not in FILL_KEYS:
            continue
        expected = (titles or {}).get(key) or SECTION_TITLES.get(key)
        if expected is None:
            continue
        actual = first_paragraph_text(get_cell(root, table_no, row_no, tc_no))
        if actual != expected:
            bad.append((key, expected, actual))
    return bad


# 内容覆盖：只查「括号里要求的维度有没有出现」，不评价写得好不好（1.3.17）。
# 这是提示项，不算 verify 的失败项——变体与校园模板的措辞差异太大，硬判会误杀。
# 每项是 (维度关键词, 至少命中几个)。只统计正文段，**不含首行模板标题**——
# 标题里本来就写着「收获、心得体会、注意事项、存在问题及解决办法、建议」，
# 算进去等于永远满分。
CONTENT_RULES = {
    "四_实验设计方案": (["设计思想", "算法描述", "实验步骤", "开发流程"], 4),
    "五_实验结果": ([], 0),
    "六_实验小结": (["收获", "心得", "注意", "问题", "建议"], 2),
}


def check_content(root):
    """Return [(key, missing_words, empty, hits, need)] for the coverage rules."""
    report = []
    for table_no, row_no, tc_no, key in FIELDS:
        rule = CONTENT_RULES.get(key)
        if rule is None:
            continue
        words, need = rule
        cell = get_cell(root, table_no, row_no, tc_no)
        # 首段是模板标题，不计入覆盖统计。
        ps = cell.findall(W + "p")
        body = "".join("".join(t.text or "" for t in p.iter(W + "t"))
                       for p in ps[1:])
        found = [w for w in words if w in body]
        missing = [w for w in words if w not in found]
        report.append((key, missing, not body.strip(), len(found), need))
    return report


def _title_contracts(titles=None):
    """Every section heading the skill knows, longest first for matching."""
    contracts = []
    for _t, _r, _c, key in FIELDS:
        if key not in SECTION_KEYS:
            continue
        full = (titles or {}).get(key) or SECTION_TITLES.get(key)
        if not full:
            continue
        contracts.append((key, full, full.split("（")[0].strip()))
    return contracts


def split_title_text(text, titles=None, complete=False):
    """Split one cell paragraph into ``(title, body, note)``.

    Templates often glue the heading and the first sentence together, e.g.
    ``一、实验目的及要求1.能够…``. Matching against the contract titles lets us
    recover the heading without cutting a character by hand. ``note`` is
    ``exact`` (already the contract title) / ``split`` (heading found verbatim in
    the document) / ``completed`` (opt-in: rewrite to the full contract title) /
    ``unmatched``. Never invents text unless ``complete=True`` -- a school
    template whose heading lacks the sample's "（格式：…）" note must stay as-is.
    """
    text = (text or "").strip()
    contracts = _title_contracts(titles)
    for _key, full, _core in contracts:
        if text.startswith(full):
            return full, text[len(full):].strip(), "exact"
    best = None
    for _key, full, core in contracts:
        if core and text.startswith(core):
            if best is None or len(core) > len(best[1]):
                best = (full, core)
    if best:
        full, core = best
        if complete:
            return full, text[len(core):].strip(), "completed"
        return text[:len(core)].strip(), text[len(core):].strip(), "split"
    return text, "", "unmatched"


def split_title_cells(docx_path, base=None, complete=False):
    """Return one row per section cell: key, title, body, note, rest."""
    root = read_xml(docx_path)
    titles, _bodies = load_sidecar(base) if base else ({}, {})
    rows = []
    for table_no, row_no, tc_no, key in FIELDS:
        if key not in SECTION_KEYS:
            continue
        cell = get_cell(root, table_no, row_no, tc_no)
        paras = [("".join(t.text or "" for t in p.iter(W + "t"))).strip()
                 for p in cell.findall(W + "p")]
        paras = [x for x in paras if x]
        if not paras:
            continue
        if re.fullmatch(r"\{\{[^}]+\}\}", paras[0]):
            continue  # 未脱敏的模板占位符，不是标题
        title, body, note = split_title_text(paras[0], titles, complete)
        rows.append({"key": key, "title": title, "body": body,
                     "note": note, "rest": paras[1:]})
    return rows


# 附录里常见的分段标题：实验一 / 实验一 带权图…（graph.cpp） / 源程序（xxx.cpp）
HEADING_RE = re.compile(
    r"^\s*(实验[一二三四五六七八九十]+(\s|$|[（(:：])|源程序|程序清单)")

COMPILER_NAMES = ("g++", "clang++", "gcc")


def find_compiler():
    """Return ``(path, name)`` for the first C++ compiler on PATH."""
    for name in COMPILER_NAMES:
        path = shutil.which(name)
        if path:
            return path, name
    return None, ""


def split_code_units(text):
    """Split the appendix into independently compilable units.

    Units start at 实验一/实验二/源程序 headers and are kept only when they look
    like real C++ (``#include`` plus a ``main``), so prose never reaches the compiler.
    """
    units, current = [], []
    for line in text.splitlines():
        if HEADING_RE.match(line):
            if current:
                units.append("\n".join(current))
            current = []
            continue
        current.append(line)
    if current:
        units.append("\n".join(current))
    return [u.strip() for u in units
            if "#include" in u and re.search(r"\bmain\s*\(", u)]


def _run_compile(compiler, path):
    """Compile one unit with ``-fsyntax-only`` (no linking, no duplicate main)."""
    proc = subprocess.run([compiler, "-fsyntax-only", "-x", "c++", path],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return proc.returncode, (proc.stderr or "").strip()


def compile_check(docx_path):
    """Syntax-check the appendix code when a compiler exists.

    No compiler (or no code) is an explicit SKIP, not a failure: the skill never
    claims a compile it did not run.
    """
    root = read_xml(docx_path)
    coordinate = next((a, b, c) for a, b, c, k in FIELDS if k == "附录")
    cell = get_cell(root, *coordinate)
    text = "\n".join("".join(t.text or "" for t in p.iter(W + "t"))
                      for p in cell.findall(W + "p"))
    units = split_code_units(text)
    if not units:
        print("compile_check=SKIP(附录里没有找到 #include + main 的源码段)")
        return True
    compiler, name = find_compiler()
    if not compiler:
        print("compile_check=SKIP(未找到 g++/clang++；本机无编译器，未做编译验证)")
        return True
    workdir = tempfile.mkdtemp(prefix="dsa-compile-")
    # 一些受限环境（DSH 沙箱）会在 Temp 下创建不可写目录；探测失败就退回 docx 同目录。
    probe = os.path.join(workdir, ".probe")
    try:
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("")
        os.unlink(probe)
    except OSError:
        shutil.rmtree(workdir, ignore_errors=True)
        workdir = os.path.join(
            os.path.dirname(os.path.abspath(docx_path)), ".dsa-compile")
        os.makedirs(workdir, exist_ok=True)
    failures = []
    try:
        for index, code in enumerate(units, 1):
            path = os.path.join(workdir, "unit%d.cpp" % index)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(code)
            rc, stderr = _run_compile(compiler, path)
            if rc != 0:
                failures.append((index, stderr.splitlines()[:3]))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    if failures:
        print("compile_check=FAIL units=%d failed=%d" % (len(units), len(failures)))
        for index, lines in failures[:3]:
            print("  - unit %d: %s" % (index, " | ".join(lines)))
        return False
    print("compile_check=PASS units=%d (%s)" % (len(units), name))
    return True


def docx_grid(docx_path):
    """Enumerate tables/rows/cells with their text, span and built-in key.

    Read-only helper behind ``--inspect``: when a user brings a different school
    template, this prints what the file actually contains so the mapping (or the
    need for a custom base) is a fact rather than a guess.
    """
    root = read_xml(docx_path)
    tables = get_tables(root)
    builtin = {(t, r, c): key for t, r, c, key in FIELDS}
    grid = []
    for ti, table in enumerate(tables, 1):
        rows = table.findall(W + "tr")
        for ri, tr in enumerate(rows, 1):
            for ci, tc in enumerate(tr.findall(W + "tc"), 1):
                tcpr = tc.find(W + "tcPr")
                span = tcpr.find(W + "gridSpan") if tcpr is not None else None
                vmerge = tcpr.find(W + "vMerge") if tcpr is not None else None
                text = "".join(t.text or "" for t in tc.iter(W + "t")).strip()
                grid.append({
                    "table": ti, "row": ri, "tc": ci,
                    "key": builtin.get((ti, ri, ci)),
                    "text": text,
                    "chars": len(text),
                    "grid_span": int(span.get(W + "val")) if span is not None else 1,
                    "v_merge": (vmerge.get(W + "val") or "continue")
                               if vmerge is not None else None,
                })
    return {"tables": [len(t.findall(W + "tr")) for t in tables], "cells": grid}


def unpack_docx(docx_path, out_dir):
    """Extract every part of a .docx; XML parts are pretty-printed for reading.

    Same shape as the official docx skill's ``ooxml/scripts/unpack.py``: for
    debugging only -- ``--pack`` puts it back. Reindenting XML does not change
    meaning (Word ignores whitespace between elements).
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    indent = getattr(ET, "indent", None)
    count = 0
    with zipfile.ZipFile(docx_path) as z:
        for info in z.infolist():
            if info.filename.endswith("/"):
                continue
            dest = out / info.filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = z.read(info.filename)
            if info.filename.endswith((".xml", ".rels")) and indent is not None:
                try:
                    # 先按原文件的 xmlns 声明注册前缀，否则 tostring 会把
                    # w: / r: / wp: 全写成 ns0、ns1，Word 虽然能读，但人看不懂，
                    # 也让后续 register_namespaces 撞上保留前缀。
                    register_namespaces(data)
                    root = ET.fromstring(data)
                    indent(root, space="  ")
                    data = (b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                            + ET.tostring(root, encoding="utf-8"))
                except ET.ParseError:
                    pass  # 原样写出，交给 --validate 报
            dest.write_bytes(data)
            count += 1
    return count


def pack_docx(src_dir, out_path):
    """Re-zip an unpacked directory into a .docx, then prove it still parses.

    Directory entries are re-created as well: Word tolerates their absence, but
    ``--verify`` compares the part *set* against the base, and a repacked file
    without them would look like it lost six parts.
    """
    src = Path(src_dir)
    if not (src / "[Content_Types].xml").is_file():
        raise ValueError("%s 不像解包后的 docx 目录（缺 [Content_Types].xml）" % src)
    dirs = sorted({p.relative_to(src).as_posix()
                   for p in src.rglob("*") if p.is_dir()})
    files = [p for p in src.rglob("*") if p.is_file()]
    files.sort(key=lambda p: p.relative_to(src).as_posix() != "[Content_Types].xml")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d in dirs:
            z.writestr(zipfile.ZipInfo(d + "/"), b"")
        for p in files:
            z.write(p, p.relative_to(src).as_posix())
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None:
            raise ValueError("重新打包后 zip 校验失败：%s" % out)
        ET.fromstring(z.read("word/document.xml"))
    return len(files)


def fix_picture_namespace(docx_path, backup=False):
    """Retag ``a:pic`` picture containers to the picture namespace.

    Repairs documents produced before 1.3.16, where ``embed_png`` wrote
    ``a:pic`` / ``a:nvPicPr`` / ``a:cNvPr`` / ``a:cNvPicPr`` / ``a:blipFill`` /
    ``a:spPr`` instead of their ``pic:`` counterparts (Word tolerates it, WPS /
    previewers may show an empty frame). Only elements inside a
    ``graphicData[@uri=.../picture]`` subtree are touched.

    Returns ``(pictures, retagged)``; a document that is already correct
    returns ``(n, 0)`` and is not rewritten.
    """
    PIC_URI = "http://schemas.openxmlformats.org/drawingml/2006/picture"
    A_URI = "http://schemas.openxmlformats.org/drawingml/2006/main"
    PIC = "{%s}" % PIC_URI
    A = "{%s}" % A_URI
    TAGS = {"pic", "nvPicPr", "cNvPr", "cNvPicPr", "blipFill", "spPr"}
    with zipfile.ZipFile(docx_path) as z:
        parts = [(info, z.read(info.filename)) for info in z.infolist()]
    part_map = {info.filename: data for info, data in parts}
    orig = part_map["word/document.xml"]
    register_namespaces(orig)
    ET.register_namespace("pic", PIC_URI)
    root = ET.fromstring(orig)
    pictures = retagged = 0
    for gd in root.iter(A + "graphicData"):
        if not (gd.get("uri") or "").endswith("/picture"):
            continue
        pictures += 1
        for el in gd.iter():
            name = el.tag.split("}")[-1]
            if el.tag.startswith(A) and name in TAGS:
                el.tag = PIC + name
                retagged += 1
    if retagged:
        part_map["word/document.xml"] = serialize_document(root, orig)
        atomic_write_package(docx_path, [(info, part_map[info.filename])
                                         for info, _ in parts], backup=backup)
    return (pictures, retagged)


def validate_docx(docx_path):
    """Structural checks that need no base document.

    Returns ``(problems, part_count)``. Covers what ``--verify`` cannot see
    because it compares against a trusted base: XML well-formedness,
    content-type coverage, dangling relationships, duplicate drawing ids, and
    picture elements in the wrong namespace (the 1.3.16 bug: ``a:pic`` instead
    of ``pic:pic``).
    """
    problems = []
    PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
    WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    CT = "{http://schemas.openxmlformats.org/package/2006/content-types}"
    REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
    with zipfile.ZipFile(docx_path) as z:
        names = z.namelist()
        if "word/document.xml" not in names:
            return (["缺少 word/document.xml"], 0)
        parsed = {}
        for name in names:
            if name.endswith("/") or not name.endswith((".xml", ".rels")):
                continue
            try:
                parsed[name] = ET.fromstring(z.read(name))
            except ET.ParseError as exc:
                problems.append("XML 无法解析 %s: %s" % (name, exc))
        ct = parsed.get("[Content_Types].xml")
        if ct is None:
            problems.append("缺少 [Content_Types].xml")
        else:
            defaults = {e.get("Extension").lower()
                        for e in ct.findall(CT + "Default") if e.get("Extension")}
            overrides = {e.get("PartName") for e in ct.findall(CT + "Override")}
            for name in names:
                if name.endswith("/") or "/" not in name:
                    continue
                ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
                if "/" + name not in overrides and ext not in defaults:
                    problems.append("没有 content type：%s" % name)
        for name in names:
            if not name.endswith(".rels"):
                continue
            rels = parsed.get(name)
            if rels is None:
                continue
            base_dir = posixpath.dirname(posixpath.dirname(name))
            for rel in rels.findall(REL + "Relationship"):
                if rel.get("TargetMode") == "External":
                    continue
                target = posixpath.normpath(posixpath.join(base_dir, rel.get("Target") or ""))
                if target not in names:
                    problems.append("关系悬空 %s -> %s" % (name, target))
        doc = parsed.get("word/document.xml")
        if doc is not None:
            for tag in (WP + "docPr", PIC + "cNvPr", A + "cNvPr"):
                ids = [e.get("id") for e in doc.iter(tag) if e.get("id")]
                dups = sorted({i for i in ids if ids.count(i) > 1})
                if dups:
                    problems.append("%s id 重复：%s"
                                    % (tag.split("}")[1], ", ".join(dups)))
            for gd in doc.iter(A + "graphicData"):
                if not (gd.get("uri") or "").endswith("/picture"):
                    continue
                children = list(gd)
                if children and children[0].tag == A + "pic":
                    problems.append("图片写在 a:pic 命名空间（应为 pic:pic）")
                elif children and children[0].tag != PIC + "pic":
                    problems.append("graphicData(picture) 的首个子元素不是 pic:pic")
    return (problems, len(names))


TITLE_SIDECAR_SUFFIX = ".titles.json"


def title_sidecar_path(base):
    """Sidecar that remembers a custom base's original section headings."""
    return Path(str(base) + TITLE_SIDECAR_SUFFIX)


def load_sidecar(base):
    """Return ``(titles, bodies)`` recorded by ``--sanitize``.

    v2 format: ``{"version": 2, "titles": {...}, "bodies": {...}}``.
    ``bodies`` keeps the non-heading paragraphs of NO_FILL sections
    (三、实验设备与环境), which sanitize would otherwise discard.
    A v1 flat ``{key: title}`` sidecar is still understood.
    """
    if not base:
        return {}, {}
    path = title_sidecar_path(base)
    if not path.is_file():
        return {}, {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}, {}
    titles = data.get("titles") if isinstance(data.get("titles"), dict) else data
    bodies = data.get("bodies") if isinstance(data.get("bodies"), dict) else {}
    clean_t = {k: v.strip() for k, v in titles.items()
               if isinstance(v, str) and v.strip()}
    clean_b = {k: [x for x in v if isinstance(x, str) and x.strip()]
               for k, v in bodies.items() if isinstance(v, list)}
    return clean_t, {k: v for k, v in clean_b.items() if v}


def load_custom_titles(base):
    """Section titles recorded next to a custom base by ``--sanitize``.

    A school template whose headings differ from the built-in SECTION_TITLES
    used to require ``--allow-title-mismatch`` on every build *and* verify.
    ``sanitize()`` now records the original wording in ``<base>.titles.json``
    and both paths pick it up automatically. The flag stays as the escape
    hatch for hand-assembled bases without a sidecar.
    """
    return load_sidecar(base)[0]


def sanitize(sample, out):
    root = read_xml(sample)
    # Record the template's own headings before they are replaced by markers:
    # build/verify then accept a custom base without --allow-title-mismatch.
    titles = {}
    bodies = {}
    for table_no, row_no, tc_no, key in FIELDS:
        if key not in SECTION_KEYS:
            continue
        cell = get_cell(root, table_no, row_no, tc_no)
        heading = first_paragraph_text(cell)
        if heading and "{{" not in heading:
            titles[key] = heading
            if key in NO_FILL_KEYS:
                # 三 由用户自己填；sanitize 不能把它已有的内容一起丢掉。
                rest = ["".join(t.text or "" for t in p.iter(W + "t")).strip()
                        for p in cell.findall(W + "p")[1:]]
                rest = [x for x in rest if x]
                if rest:
                    bodies[key] = rest
    for table_no, row_no, tc_no, key in FIELDS:
        cell = get_cell(root, table_no, row_no, tc_no)
        placeholder = "{{" + key + "}}"
        if key in SECTION_KEYS:
            set_cell_section(cell, [placeholder, placeholder])
        else:
            set_cell_single(cell, placeholder)
    write_xml(root, out, src_docx=sample)
    if titles:
        payload = {"version": 2, "titles": titles}
        if bodies:
            payload["bodies"] = bodies
        sidecar = title_sidecar_path(out)
        sidecar.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
        print(f"section_titles_recorded={len(titles)} "
              f"preserved_bodies={len(bodies)} -> {sidecar.name}")


# 三、实验设备与环境：按附录代码推断语言，给一个合理的编程环境（1.3.25）。
# 只用于「基底里没有、data.json 也没给」的默认填充；用户填过的内容永远优先。
DEVICE_RULES = [
    ("C++", ("#include <iostream>", "using namespace std", "std::", "cout <<",
             "cin >>", "vector<", "cout<<"), "Code::Blocks"),
    ("C", ("#include <stdio.h>", "#include <stdlib.h>", "printf(", "scanf(",
           "malloc("), "Code::Blocks"),
    ("C#", ("using System;", "Console.WriteLine", "Console.ReadLine"), "Visual Studio 2022"),
    ("Java", ("public class", "System.out", "import java."), "IntelliJ IDEA"),
    ("Python", ("if __name__", "def ", "print(", "import "), "PyCharm"),
    ("Go", ("package main", "func main", "fmt.Print"), "GoLand"),
    ("JavaScript", ("console.log", "function ", "=>", "const "), "VS Code"),
]
DEFAULT_OS = "Windows 10"


def infer_language(text):
    """Return ``(language, ide)`` scored from code keywords, or ``("", "")``.

    Rules are ordered from most to least specific: C++ before C (a C++ file also
    matches ``printf`` when it includes cstdio), C# before Java (both have
    ``public class``).
    """
    best = ("", "", 0)
    for lang, patterns, ide in DEVICE_RULES:
        score = sum(1 for pat in patterns if pat in text)
        if score > best[2]:
            best = (lang, ide, score)
    return (best[0], best[1]) if best[2] else ("", "")


def autofill_devices(root, data, titles, bodies):
    """Fill 三、实验设备与环境 when the base has no content for it.

    Priority: preserved body from the sanitized template > explicit
    ``data["三_实验设备与环境"]`` > ``data["操作系统"]`` + ``data["编程环境"]`` >
    language inference from the appendix/design text > leave title only.

    Returns a label for logging (``""`` when nothing was written).
    """
    key = "三_实验设备与环境"
    if bodies.get(key):
        return ""
    coordinate = next((a, b, c) for a, b, c, k in FIELDS if k == key)
    cell = get_cell(root, *coordinate)
    heading = (titles or {}).get(key) or SECTION_TITLES.get(key)
    existing = [x.strip() for x in
                ("".join(t.text or "" for t in p.iter(W + "t"))
                 for p in cell.findall(W + "p")) if x.strip()]
    if len(existing) > 1 or (existing and existing[0] != heading):
        return ""  # 用户自己写过内容，别动

    explicit = str(data.get(key, "") or "").strip()
    if explicit:
        lines = split_lines(explicit)
        if lines and lines[0] != heading:
            lines.insert(0, heading)
        set_cell_section(cell, lines)
        return "data"

    os_name = str(data.get("操作系统", "") or "").strip() or DEFAULT_OS
    env = str(data.get("编程环境", "") or "").strip()
    if not env:
        source = " ".join(str(data.get(k, "") or "")
                          for k in ("附录", "四_实验设计方案", "五_实验结果"))
        lang, ide = infer_language(source)
        env = ide
        label = lang
    else:
        label = "data-env"
    if not env:
        return ""
    set_cell_section(cell, [heading, "%s 操作系统，%s 编程环境" % (os_name, env)])
    return "%s -> %s 操作系统，%s 编程环境" % (label or "custom", os_name, env)


def clear_form_placeholders(root, titles=None, bodies=None):
    """v1.3.4: turn sanitized-base form placeholders into truly blank cells.

    v1.3.23: a *section* cell (三_实验设备与环境) must keep its heading --
    blanking the whole cell erased "三、实验设备与环境" together with the
    user-fill scaffolding, so the delivered report had an untitled empty row.

    A form cell whose whole text is exactly ``{{键名}}`` is a marker left by
    sanitize(), not user content -- leaving it in the delivered report makes
    it look as if the skill edited the cover. Clear those to empty text while
    keeping the cell's existing run formatting. Cells holding anything else
    (e.g. the user's own "年 月 日") are NEVER touched.
    """
    cleared = []
    for table_no, row_no, tc_no, key in FIELDS:
        # v1.3.8: skip only fields the skill actually fills; form cells AND
        # 三_实验设备与环境 (NO_FILL_KEYS) get their scaffolding cleared.
        if key in FILL_KEYS:
            continue
        cell = get_cell(root, table_no, row_no, tc_no)
        txt = "".join(t.text or "" for t in cell.iter(W + "t"))
        marker = "{{" + key + "}}"
        stripped = txt.strip()
        # 整格只由 0..N 个占位符组成时视为脚手架（章节格 sanitize 会写两个
        # 占位符段落）；含任何其它真实文本则逐字保留。
        if stripped and stripped.replace(marker, "").strip() != "":
            continue  # real user text -> keep byte for byte
        if not stripped:
            continue  # already blank
        if key in SECTION_KEYS:
            # 1.3.23: keep the heading, blank only the body.
            heading = (titles or {}).get(key) or SECTION_TITLES.get(key)
            if heading:
                extra = list((bodies or {}).get(key) or [])
                set_cell_section(cell, [heading] + extra)
                cleared.append(key)
            continue
        for t in cell.iter(W + "t"):
            t.text = ""
        cleared.append(key)
    return cleared


# Load the sibling flowchart module by its own file path, not by sys.path
# (D-11). This is CPython's official "Importing a source file directly"
# recipe: spec_from_file_location -> module_from_spec -> register the module in
# sys.modules -> exec_module. The sys.modules entry must exist BEFORE
# exec_module so self-referential imports / dataclasses can resolve it while
# the module body is still running; on failure we roll the entry back.
_FLOWCHART = None


def load_flowchart():
    """Return scripts/flowchart.py loaded from Path(__file__).with_name()."""
    global _FLOWCHART
    if _FLOWCHART is None:
        path = Path(__file__).resolve().with_name("flowchart.py")
        name = "_dsa_lab_report_flowchart"
        _spec = importlib.util.spec_from_file_location(name, path)
        if _spec is None or _spec.loader is None:
            raise ImportError("cannot load flowchart module from %s" % path)
        module = importlib.util.module_from_spec(_spec)
        sys.modules[name] = module
        try:
            _spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
        _FLOWCHART = module
    return _FLOWCHART


# ---------------------------------------------------------------------------
# 末道清洗：去 AI 痕迹符号
#
# 借鉴来源（只移植思路，零第三方依赖）：
#   - clean-text  clean()：一组可独立开关的小 fixer，并用 `exceptions`
#     保护不该被改的片段；
#   - ftfy  uncurl_quotes() / fix_character_width() / remove_control_chars()：
#     定向修复。ftfy 明确说明 NFKC 会改变含义（省略号变三个点、① 变 1），
#     因此对「中文 + C++ 代码」混合文本绝不用 normalize('NFKC')；
#   - 本地 humanizer-studio / stop-slop：AI 腔特征表。措辞类套路
#     （综上所述 / 首先其次 / 赋能闭环）只提示、不自动改写——实验报告
#     含技术表述与真实代码，机械改写会破坏内容，且 AGENTS.md 红线要求
#     不编造真实运行输出。
#
# 分组：默认组只清「明确 AI 装饰符号」；strict 组含箭头 / 破折号 /
# 省略号等技术与中文常规符号，默认保留（数据结构报告用箭头串流程是
# 正常的），需要更彻底时用 --strict 一并去除。
# 红线：不动任何 ASCII 语法字符（- > * < & { } # " '、数字、字母）。
# ---------------------------------------------------------------------------
DEAI_CHARS = {
    # 中点 / 项目符号（用户点名的 U+00B7）
    "\u00b7": ("", "MIDDLE DOT"), "\u2027": ("", "HYPHENATION POINT"),
    "\u30fb": ("", "KATAKANA MIDDLE DOT"), "\uff65": ("", "HALFWIDTH DOT"),
    "\u2022": ("", "BULLET"), "\u2219": ("", "BULLET OPERATOR"),
    "\u25cf": ("", "●"), "\u25cb": ("", "○"), "\u25c6": ("", "◆"),
    "\u25aa": ("", "▪"), "\u25b8": ("", "▸"), "\u2605": ("", "★"),
    "\u2713": ("", "✓"), "\u2714": ("", "✔"), "\u2717": ("", "✗"),
    # 弯引号 -> 直引号（ftfy uncurl_quotes 思路）
    "\u201c": ('"', "“ 弯引号"), "\u201d": ('"', "” 弯引号"),
    "\u2018": ("'", "‘ 弯引号"), "\u2019": ("'", "’ 弯引号"),
    # 空白 / 零宽（ftfy fix_character_width / remove_control_chars）
    "\u00a0": (" ", "NBSP"), "\u3000": (" ", "全角空格"),
    "\u200b": ("", "零宽空格"), "\u200c": ("", "ZWNJ"),
    "\u200d": ("", "ZWJ"), "\u2060": ("", "WORD JOINER"),
    "\ufeff": ("", "BOM"),
}
DEAI_STRICT_CHARS = {
    "\u2192": ("", "→ 箭头"), "\u2190": ("", "←"),
    "\u21d2": ("", "⇒"), "\u2194": ("", "↔"),
    "\u2014": ("", "— 破折号"), "\u2013": ("", "–"),
    "\u2026": ("", "… 省略号"), "\u301c": ("", "〜"),
    "\uff5e": ("", "～"), "\uff5c": ("", "｜"),
}
DEAI_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27ff\u2b00-\u2bff\ufe0f]")
DEAI_BOX_RE = re.compile("[\u2500-\u257f]")
# 仅在「成对闭合且内容不含代码符号」时剥 Markdown 加粗：clean-text 的
# exceptions 思路，避免把 C++ 的 int **p; int **q; 误伤成 int p; int q;。
DEAI_BOLD_RE = re.compile(r"\*\*([^*\n;=]{1,60}?)\*\*")


def deai_text(s, strict=False):
    """Return (cleaned_text, [(label, count), ...]) for one <w:t> text run."""
    if not s:
        return s, []
    counts = {}
    bold_n = len(DEAI_BOLD_RE.findall(s))
    if bold_n:
        s = DEAI_BOLD_RE.sub(r"\1", s)
        counts["Markdown **加粗**"] = bold_n
    table = DEAI_CHARS if not strict else {**DEAI_CHARS, **DEAI_STRICT_CHARS}
    out = []
    for ch in s:
        if ch in table:
            rep, label = table[ch]
            counts[label] = counts.get(label, 0) + 1
            if rep:
                out.append(rep)
        elif DEAI_EMOJI_RE.match(ch) or DEAI_BOX_RE.match(ch):
            counts["emoji/装饰符号"] = counts.get("emoji/装饰符号", 0) + 1
        else:
            out.append(ch)
    return "".join(out), sorted(counts.items(), key=lambda x: -x[1])


def body_text_nodes(root):
    """Yield <w:t> nodes in writable body sections only (v1.3.3).

    Form cells, section heading paragraphs and VML flowcharts stay untouched:
    the skill only writes the 7 body fields, so cleanup follows the same scope.
    """
    for _, p in body_paragraphs(root):
        for t in p.iter(W + "t"):
            yield t


def deai_scan(docx_path, strict=False):
    """Read-only: count AI-trace symbols in body-section <w:t> nodes."""
    root = read_xml(docx_path)
    counts = {}
    for t in body_text_nodes(root):
        for label, n in deai_text(t.text or "", strict=strict)[1]:
            counts[label] = counts.get(label, 0) + n
    return counts


def deai_docx(docx_path, strict=False, backup=False):
    """Strip AI-trace symbols from every <w:t>; NO write when nothing matched.

    Only word/document.xml text nodes change; all other OPC parts stay
    byte-identical. Reuses atomic_replace_docx() (D-07), so a failure can
    never truncate the target. Returns (changed, total_hits, nodes, counts).
    """
    with zipfile.ZipFile(docx_path) as zin:
        parts = [(i, zin.read(i.filename)) for i in zin.infolist()]
    root = read_xml(docx_path)  # register_namespaces keeps VML prefixes intact
    counts, nodes = {}, 0
    for t in body_text_nodes(root):
        orig = t.text or ""
        cleaned, hits = deai_text(orig, strict=strict)
        if cleaned != orig:
            t.text = cleaned
            nodes += 1
        for label, n in hits:
            counts[label] = counts.get(label, 0) + n
    if not nodes:
        return (False, 0, 0, counts)
    xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    ET.fromstring(xml)  # D-01 式自校验，宁可抛错也不写坏文件
    atomic_replace_docx(docx_path, xml, parts, backup=backup)
    return (True, sum(counts.values()), nodes, counts)


def read_json_file(path, what):
    """Load a JSON file with messages a student can act on.

    Raw ``JSONDecodeError`` / ``FileNotFoundError`` tracebacks are the least
    useful thing to show someone who just saved data.json in Notepad; the two
    most common causes (wrong path, BOM or a stray comma) get named explicitly.
    """
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise ValueError("%s 文件不存在：%s" % (what, p))
    except IsADirectoryError:
        raise ValueError("%s 指向目录而不是文件：%s" % (what, p))
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "%s 不是合法 JSON（第 %d 行第 %d 列：%s）。若用记事本另存过，"
            "请确认编码是 UTF-8、且没有多余的逗号或中文引号。"
            % (what, exc.lineno, exc.colno, exc.msg))


def build(data_path, out, base, flowchart_spec=None, flowchart_cell=None,
          typography=True, deai=True, deai_strict=False,
          allow_title_mismatch=False, device_autofill=True):
    # Opening src and dst with ZipFile(src) + ZipFile(dst, "w") truncates the
    # source before it can be read (D-03). Refuse that combination up front.
    if Path(out).resolve() == Path(base).resolve():
        raise ValueError(
            "refuse to overwrite the base document: --out and --base point to "
            f"the same file ({Path(out).resolve()})"
        )
    # Validate the target section before generating anything (D-04).
    if flowchart_spec:
        cell = flowchart_cell or "四_实验设计方案"
        if cell not in SECTION_CELLS:
            raise ValueError(
                "unknown flowchart cell %r; choose from: %s"
                % (cell, ", ".join(SECTION_CELLS))
            )
        # VML 在 WPS / 部分预览器里显示不出来（1.3.5 起官方改成嵌 PNG 图片）。
        # 这条路径只为兼容旧命令保留，新流程请用 make_report.py --figure。
        print("[deprecated] --flowchart embeds a VML drawing; WPS may render it "
              "as a run of text. Use `make_report.py --figure <标题>=<spec>.json` "
              "to embed a real PNG instead.", file=sys.stderr)
    # utf-8-sig: Windows 记事本 / PowerShell 5.1 另存的 JSON 带 BOM，
    # 用 utf-8 读会直接 JSONDecodeError（并把 traceback 甩给用户）。
    data = read_json_file(data_path, "data.json")
    custom_titles, preserved_bodies = load_sidecar(base)
    root = read_xml(base)

    # v1.3.3: only body fields are written; form cells (姓名/学号/成绩...) are
    # left as the base has them. v1.3.8: 三_实验设备与环境 is also left blank
    # for the user to fill, so FILL_KEYS excludes it.
    for table_no, row_no, tc_no, key in FIELDS:
        if key not in FILL_KEYS:
            continue
        if key not in data:
            raise ValueError(f"missing data key: {key}")
        lines = split_lines(data[key])
        expected = custom_titles.get(key) or SECTION_TITLES.get(key)
        if expected is not None and not allow_title_mismatch:
            got = lines[0].strip() if lines else ""
            if got != expected:
                raise ValueError(
                    "section title mismatch in %r:\n"
                    "  expected first line: %s\n"
                    "  got                : %s\n"
                    "every body field must start with the template title "
                    "verbatim (references/format-spec.md). Fix the first line, "
                    "or pass --allow-title-mismatch when --base points at a "
                    "custom template whose headings differ."
                    % (key, expected, got)
                )
        cell = get_cell(root, table_no, row_no, tc_no)
        set_cell_section(cell, lines)
    # v1.3.4: a sanitized base carries {{键名}} markers in form cells. Those
    # are skill-generated scaffolding, not user content; clear them so the
    # delivered cover is blank like a fresh paper form. Real user text stays.
    clear_form_placeholders(root, custom_titles, preserved_bodies)
    if device_autofill:
        label = autofill_devices(root, data, custom_titles, preserved_bodies)
        if label:
            print(f"devices_autofill={label}")
    if typography:
        apply_typography(root)  # body text only; form skeleton stays byte-identical
    write_xml(root, out, src_docx=base)
    if flowchart_spec:
        F = load_flowchart()
        spec = read_json_file(flowchart_spec, "flowchart spec")
        F.embed(out, spec, flowchart_cell or "四_实验设计方案")
    # 末道步骤：产物定稿前自动去 AI 痕迹符号（可用 --no-deai 关闭）。
    if deai:
        deai_docx(out, strict=deai_strict)


def verify(docx_path, base=None, allow_title_mismatch=False):
    problems = []
    root = read_xml(docx_path)
    custom_titles = load_custom_titles(Path(base) if base else BUNDLED_BASE)
    tables = get_tables(root)
    rows = [len(t.findall(W + "tr")) for t in tables]
    print(f"tables={len(tables)} rows={rows}")
    if len(tables) != 3 or rows != [9, 2, 1]:
        problems.append("tables")
    placeholder_states = []
    for table_no, row_no, tc_no, key in FIELDS:
        cell = get_cell(root, table_no, row_no, tc_no)
        txt = "".join(t.text or "" for t in cell.iter(W + "t"))
        ph = "{{" + key + "}}"
        # v1.3.3: form cells are never written -- they keep the base text
        # (placeholder in the sanitized base) for the user to fill by hand.
        # v1.3.8: 三_实验设备与环境 is also left for the user; it is not part
        # of the filled-body check, so it does not affect is_base.
        if key in NO_FILL_KEYS:
            heading = (custom_titles or {}).get(key) or SECTION_TITLES.get(key)
            if ph in txt:
                print(f"[{key}] {txt[:70]!r}  (基底占位符：build 时会恢复标题)")
            elif not txt.strip() and heading:
                problems.append(key + " 标题丢失")
                print(f"[{key}] ''  (标题丢失：应为 {heading!r})")
            else:
                print(f"[{key}] {txt[:70]!r}  (标题保留，内容由用户填写)")
            continue
        if key in SECTION_KEYS:
            print(f"[{key}] {txt[:70]!r}")
            # sanitize() writes section cells as two placeholder paragraphs;
            # the cell must contain NOTHING else to count as untouched base.
            placeholder_states.append(ph in txt and txt.replace(ph, "").strip() == "")
        else:
            print(f"[{key}] {txt[:70]!r}  (表单格：skill 不填；占位符已清为空白，真实内容保留)")

    # 未改动过的基底：每个正文格仍是纯占位符。此时首行契约与排版规范都不适用。
    is_base = bool(placeholder_states) and all(placeholder_states)

    # "Keep cover / TOC / header / footer / styles, replace body only" — make it
    # a checkable fact instead of a claim by byte-comparing the non-body parts.
    ref = Path(base) if base else BUNDLED_BASE
    VML_NS = "{urn:schemas-microsoft-com:vml}"
    n_groups = len(list(root.iter(VML_NS + "group")))
    print(f"flowchart_vml_groups={n_groups}")
    preserved_ok = True
    n_images_added = 0
    if ref.exists():
        # An OPC package is the SET of all its parts (python-docx
        # OpcPackage.iter_parts / Unmarshaller._unmarshal_parts). Comparing a
        # hand-picked whitelist let any other part drift silently (D-10), so
        # byte-compare EVERY entry except word/document.xml -- the one part
        # this tool is allowed to rewrite -- and report a diff list.
        #
        # 例外：嵌 PNG 流程图必然新增 word/media/*、在 document.xml.rels 里加
        # 图片关系、并让 [Content_Types].xml 注册 png。这三类属预期变更，否则
        # 按推荐路径（PNG 流程图）产出的报告永远过不了 preserved=OK。预期变更
        # 仍逐条打印，可人工复核。
        image_parts = {"[Content_Types].xml", "word/_rels/document.xml.rels"}

        def expected_change(name):
            return name in image_parts or name.startswith("word/media/")

        with zipfile.ZipFile(docx_path) as z1, zipfile.ZipFile(ref) as z2:
            ref_names = z2.namelist()
            out_names = z1.namelist()
            targets = [n for n in ref_names if n != "word/document.xml"]

            def blob(z, name):
                # Directory entries carry no payload; some Python versions
                # raise on ZipFile.read() for them, so treat them explicitly.
                return b"" if name.endswith("/") else z.read(name)

            present = set(out_names)
            missing = [n for n in targets if n not in present]
            changed = [n for n in targets
                       if n in present and blob(z1, n) != blob(z2, n)]
            extra = [n for n in out_names if n not in ref_names]
            changed_bad = [n for n in changed if not expected_change(n)]
            changed_ok = [n for n in changed if expected_change(n)]
            extra_bad = [n for n in extra if not n.startswith("word/media/")]
            extra_ok = [n for n in extra if n.startswith("word/media/")]
            ref_media = {n for n in ref_names if n.startswith("word/media/")}
            out_media = {n for n in out_names if n.startswith("word/media/")}
            n_images_added = len(out_media - ref_media)
            preserved_ok = not (missing or changed_bad or extra_bad)
            n_files = sum(1 for n in targets if not n.endswith("/"))
            n_dirs = len(targets) - n_files
            print(f"preserved={'OK' if preserved_ok else 'CHANGED'} "
                  f"parts={len(targets)}/{len(ref_names)} "
                  f"(all entries except word/document.xml; "
                  f"{n_files} files + {n_dirs} dirs)")
            for kind, items in (("missing", missing), ("changed", changed_bad),
                                ("extra", extra_bad)):
                if items:
                    print("  - %s: %s%s" % (
                        kind, ", ".join(items[:8]),
                        " ..." if len(items) > 8 else ""))
            if changed_ok or extra_ok:
                print("  + embedded-image parts (expected): %s"
                      % ", ".join((changed_ok + extra_ok)[:8]))

        # 附录是否真的插进了图：以「比基底多出的 word/media 条目」为准，
        # 比数 VML group 可靠（PNG 路径下 VML group 恒为 0）。
        print(f"flowchart_images=+{n_images_added} "
              "(new word/media parts; expect >=1 when a figure was embedded)")

    # 首行契约：每个正文字段的第一段必须逐字等于模板标题（format-spec.md）。
    # 这项此前没有任何运行时校验，写错首行会静默产出（D-12），而标题段又正好
    # 被排版检查跳过，于是四项绿灯全过。
    #
    # --allow-title-mismatch 必须同时作用于 build 与 verify：它的用途是「换了
    # 一份标题措辞不同的自定义基底」，若 verify 不认这个开关，破例产出的文件
    # 永远过不了校验，这个开关就等于没用（1.3.16）。不带开关时仍是严格逐字比对。
    bad_titles = []
    if is_base:
        print("section_titles=SKIP(base template, section cells are placeholders)")
    elif allow_title_mismatch:
        print("section_titles=SKIP(--allow-title-mismatch, custom base titles accepted)")
    else:
        bad_titles = title_mismatches(root, custom_titles)
        print(f"section_titles={'PASS' if not bad_titles else 'FAIL'} "
              f"checked={len([k for k in SECTION_TITLES if k in FILL_KEYS])}")
        for key, expected, actual in bad_titles[:5]:
            print(f"  - {key}: expected {expected!r} got {actual!r}")

    # 内容覆盖（advisory）：括号里要求的维度有没有出现。只提示，不计入 verdict——
    # 各校措辞差异大，硬判会误杀。真正的内容质量仍由第 3/5 步自己把住。
    if not is_base:
        content = check_content(root)
        below = [(k, m, e, h, n) for k, m, e, h, n in content
                 if e or h < n]
        print(f"content_coverage={'WARN' if below else 'PASS'} "
              f"sections={len(content)} below={len(below)}")
        for key, missing, is_empty, hits, need in below:
            if is_empty:
                print(f"  - {key}: 正文为空")
            else:
                print(f"  - {key}: 只命中 {hits}/{need} 个维度"
                      f"（未出现 {'、'.join(missing)}）")

    # Body typography: 中文宋体 / 西文 TNR / 五号 / 固定 20 磅 / 段前后 0 行.
    # v1.3.3: only the 6 filled body fields decide whether this is the untouched
    # base; form cells are never written and so always look like placeholders. A
    # stray literal {{学生姓名}} in body text / C++ code cannot fake it (D-06).
    typography_ok = True
    if is_base:
        print("typography=SKIP(base template, all 6 body cells are placeholders)")
    else:
        typography_ok, checked, violations = check_typography(root)
        print(f"typography={'PASS' if typography_ok else 'FAIL'} "
              f"body_paragraphs={checked} violations={len(violations)}")
        for v in violations[:5]:
            print("  -", v)

    # 末道关卡：只读复核 AI 痕迹符号残留（默认组；箭头/破折号/省略号属
    # strict 组，默认保留，需要时用 --deai --strict 清理）。
    residual = deai_scan(docx_path)
    print(f"deai_residual={'CLEAN' if not residual else 'FOUND'} "
          f"kinds={len(residual)} hits={sum(residual.values())} "
          "(默认组)")
    for label, n in sorted(residual.items(), key=lambda x: -x[1])[:5]:
        print("  -", label, "x%d" % n)

    # 汇总：任何一项 FAIL 都不算通过，并以非零退出码结束，便于人和脚本把关。
    if not preserved_ok:
        problems.append("preserved")
    if bad_titles:
        problems.append("section_titles")
    if not typography_ok:
        problems.append("typography")
    if residual:
        problems.append("deai_residual")
    print("verdict=%s%s" % ("PASS" if not problems else "FAIL",
                            "" if not problems else " failed=" + ",".join(problems)))
    return not problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sanitize", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--list-fields", action="store_true")
    ap.add_argument("--inspect", action="store_true",
                    help="print the table/cell grid of a docx with the built-in key "
                         "mapping (read-only; use it before --sanitize on a new template)")
    ap.add_argument("--json", action="store_true", help="with --inspect, print JSON")
    ap.add_argument("--unpack", action="store_true",
                    help="extract a .docx into the --out directory (debugging)")
    ap.add_argument("--pack", action="store_true",
                    help="re-zip the --dir directory into the --out .docx")
    ap.add_argument("--dir", help="with --pack, the unpacked directory")
    ap.add_argument("--split-title", action="store_true",
                    help="with --inspect: split each section's glued heading from its body")
    ap.add_argument("--complete-titles", action="store_true",
                    help="with --split-title: rewrite short headings to the full built-in "
                         "contract title (adds the sample's 格式 note; off by default)")
    ap.add_argument("--out-data", metavar="PATH",
                    help="with --inspect --split-title: write a data.json skeleton")
    ap.add_argument("--compile-check", action="store_true",
                    help="syntax-check the appendix code with g++/clang++ (SKIP when absent)")
    ap.add_argument("--validate", action="store_true",
                    help="structural checks that need no base document (exit 1 on problems)")
    ap.add_argument("--fix-namespace", action="store_true",
                    help="repair a:pic picture containers written before 1.3.16 "
                         "(needs --docx; use --backup to keep the original)")
    ap.add_argument("--sample")
    ap.add_argument("--data")
    ap.add_argument("--docx")
    ap.add_argument("--base")
    ap.add_argument("--out")
    ap.add_argument("--flowchart",
                    help="DEPRECATED (VML): embed a vector drawing into a cell; "
                         "prefer make_report.py --figure, which embeds a PNG image")
    ap.add_argument("--flowchart-cell", default="四_实验设计方案", choices=SECTION_CELLS,
                    help="section cell that receives the drawing")
    ap.add_argument("--no-typography", action="store_true",
                    help="skip body typography; output is 100%% identical to the golden sample")
    ap.add_argument("--apply-typography", action="store_true",
                    help="apply the typography spec to an existing docx in place (requires --docx)")
    ap.add_argument("--deai", action="store_true",
                    help="final cleanup: strip AI-trace symbols from an existing docx (requires --docx)")
    ap.add_argument("--no-device-autofill", action="store_true",
                    help="do not infer 三、实验设备与环境 from the appendix language")
    ap.add_argument("--no-deai", action="store_true",
                    help="skip the automatic final de-AI cleanup during --build")
    ap.add_argument("--strict", action="store_true",
                    help="with --build/--deai, also strip strict-group symbols (arrows, dashes, ellipsis)")
    ap.add_argument("--backup", action="store_true",
                    help="with --apply-typography/--deai, keep a .bak copy before rewriting in place")
    ap.add_argument("--allow-title-mismatch", action="store_true",
                    help="accept a first line that is not the template section title, "
                         "for --build and --verify alike (only for a custom --base template)")
    args = ap.parse_args()

    if args.unpack:
        if not args.docx or not args.out:
            ap.error("--unpack requires --docx and --out")
        n = unpack_docx(args.docx, args.out)
        print(f"unpacked {n} parts -> {args.out}")
        return
    if args.pack:
        if not args.dir or not args.out:
            ap.error("--pack requires --dir and --out")
        n = pack_docx(args.dir, args.out)
        print(f"packed {n} parts -> {args.out}")
        return
    if args.fix_namespace:
        if not args.docx:
            ap.error("--fix-namespace requires --docx")
        n_pics, n_tags = fix_picture_namespace(args.docx, backup=args.backup)
        print(f"fixed_pictures={n_pics} retagged={n_tags}"
              + ("（无需修改）" if not n_tags else ""))
        problems, parts = validate_docx(args.docx)
        print(f"validate={'PASS' if not problems else 'FAIL'} "
              f"parts={parts} problems={len(problems)}")
        for item in problems[:10]:
            print("  -", item)
        raise SystemExit(0 if not problems else 1)

    if args.compile_check:
        if not args.docx:
            ap.error("--compile-check requires --docx")
        raise SystemExit(0 if compile_check(args.docx) else 1)

    if args.validate:
        if not args.docx:
            ap.error("--validate requires --docx")
        problems, parts = validate_docx(args.docx)
        print(f"validate={'PASS' if not problems else 'FAIL'} "
              f"parts={parts} problems={len(problems)}")
        for item in problems[:20]:
            print("  -", item)
        raise SystemExit(0 if not problems else 1)

    if args.inspect:
        if not args.docx:
            ap.error("--inspect requires --docx")
        info = docx_grid(args.docx)
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return
        rows = info["tables"]
        print(f"tables={len(rows)} rows={rows} "
              f"structure_matches_builtin={rows == [9, 2, 1]}")
        for cell in info["cells"]:
            key = cell["key"] or "-"
            span = "" if cell["grid_span"] == 1 else f" span={cell['grid_span']}"
            vm = f" vMerge={cell['v_merge']}" if cell["v_merge"] else ""
            print(f"[{cell['table']}/{cell['row']}/{cell['tc']}] key={key}"
                  f"{span}{vm} chars={cell['chars']} {cell['text'][:36]!r}")
        if args.split_title:
            splits = split_title_cells(args.docx, args.base,
                                       getattr(args, "complete_titles", False))
            print("\n=== split-title ===")
            for row in splits:
                print(f"[{row['key']}] {row['note']}")
                print(f"  title: {row['title']}")
                if row["body"]:
                    print(f"  body : {row['body'][:90]}")
            if args.out_data:
                data = {}
                for row in splits:
                    if row["note"] == "unmatched":
                        continue
                    if (row["key"] in NO_FILL_KEYS and not row["body"]
                            and not row["rest"]):
                        continue
                    joined = "\n".join([row["title"], row["body"]] + row["rest"])
                    data[row["key"]] = joined.strip()
                Path(args.out_data).write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
                print(f"split_data_written={args.out_data} keys={len(data)}")
        return

    if args.list_fields:
        print("# 写入：build() 会填这 6 个正文字段（缺一个就报错）")
        for _, _, _, key in FIELDS:
            if key in FILL_KEYS:
                print(key)
        print("\n# 不写：13 个表单格，由用户在 Word / WPS 里手填（data.json 给了也忽略）")
        for _, _, _, key in FIELDS:
            if key not in SECTION_KEYS:
                print(key)
        print("\n# 不写：保留模板空白，由用户手填")
        for _, _, _, key in FIELDS:
            if key in NO_FILL_KEYS:
                print(key)
        return
    if args.sanitize:
        if not args.sample or not args.out:
            ap.error("--sanitize requires --sample and --out")
        sanitize(args.sample, args.out)
        return
    if args.build:
        if not args.data or not args.out:
            ap.error("--build requires --data and --out")
        base = args.base or str(BUNDLED_BASE)
        build(args.data, args.out, base, args.flowchart, args.flowchart_cell,
              typography=not args.no_typography,
              deai=not args.no_deai, deai_strict=args.strict,
              allow_title_mismatch=args.allow_title_mismatch,
              device_autofill=not args.no_device_autofill)
        print(f"saved {args.out} ({Path(args.out).stat().st_size} bytes)")
        return
    if args.apply_typography:
        if not args.docx:
            ap.error("--apply-typography requires --docx")
        count = apply_typography_docx(args.docx, backup=args.backup)
        print(f"applied_typography_paragraphs={count}")
        return
    if args.deai:
        if not args.docx:
            ap.error("--deai requires --docx")
        changed, total, nodes, counts = deai_docx(
            args.docx, strict=args.strict, backup=args.backup)
        print(f"deai={'CLEANED' if changed else 'ALREADY_CLEAN'} "
              f"hits={total} text_nodes={nodes}")
        for label, n in sorted(counts.items(), key=lambda x: -x[1]):
            print(f"  - {label}: x{n}")
        return
    if args.verify:
        if not args.docx:
            ap.error("--verify requires --docx")
        raise SystemExit(0 if verify(args.docx, args.base,
                                     allow_title_mismatch=args.allow_title_mismatch) else 1)
    ap.print_help()


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        # 已知的输入类错误：给一行能照着改的提示，不甩 traceback。
        print("错误:", exc, file=sys.stderr)
        raise SystemExit(2)

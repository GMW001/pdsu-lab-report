# -*- coding: utf-8 -*-
"""把 PNG 流程图作为真正图片嵌入 docx 的指定表格单元格（附录节）。

纯 zipfile + OOXML，不依赖 python-docx。VML 可编辑图在 WPS / 部分预览器里
渲染不出来会退化成文字；PNG 图片 Word / WPS 100% 显示。

图片用嵌入型（inline）段落插入，图独占一行、居中，位置稳定不重叠；
每张图插在对应小节标题之后、下一个「实验」标题之前（即该小节代码之后）。

用法::

    python embed_png.py --docx report.docx --cell 附录 \
        --image 实验一=fig1.png --image 实验二=fig2.png \
        [--width 280] [--in-place] [--backup]

``--image`` 格式： ``小节标题前缀=PNG路径[:宽度pt]``。同一标题下多张图按给出
顺序依次插入。未写宽度时用 ``--width``。默认写出 ``<name>_withfig.docx``，
``--in-place`` 则覆盖输入（``--backup`` 会先留一份 ``.bak``）。

作为模块使用时调 :func:`embed_images`，``make_report.py`` 就是这样串联的。
"""
import argparse
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as B

W = B.W
NS_WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
NS_A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
NS_PIC = 'http://schemas.openxmlformats.org/drawingml/2006/picture'
NS_R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NS_REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
ET.register_namespace('wp', NS_WP)
ET.register_namespace('a', NS_A)
ET.register_namespace('pic', NS_PIC)
ET.register_namespace('r', NS_R)


def png_size(path):
    b = Path(path).read_bytes()
    if b[:8] != bytes.fromhex('89504e470d0a1a0a'):
        raise ValueError('not a PNG: %s' % path)
    return int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')


def make_image_paragraph(rid, docpr_id, cnvpr_id, name, width_pt, px_w, px_h):
    """生成嵌入型（inline）图片段落，图独占一行、水平居中。

    用 <wp:inline> 而非 <wp:anchor>：嵌入型图随文字流排列，在表格单元格里
    位置稳定、不会像浮动图那样锚点塌缩到单元格顶部而互相重叠。

    命名空间按 ISO/IEC 29500 分开（1.3.16 修正）：`graphicData/@uri` 声明的是
    picture，其子元素 `<pic:pic>` / `pic:nvPicPr` / `pic:cNvPr` / `pic:blipFill`
    / `pic:spPr` 必须落在 picture 命名空间；只有 `a:blip` / `a:stretch` /
    `a:xfrm` / `a:prstGeom` / `a:avLst` 才是 drawingml main。此前全部写成了
    `a:*`，Word 宽容但 WPS / 预览器可能当成无法识别的图形（空白框）。"""
    h_pt = width_pt * px_h / px_w
    emu = lambda pt: int(pt * 12700)
    p = ET.Element(W + 'p')
    ppr = ET.SubElement(p, W + 'pPr')
    ET.SubElement(ppr, W + 'jc').set(W + 'val', 'center')
    r = ET.SubElement(p, W + 'r')
    drawing = ET.SubElement(r, W + 'drawing')
    inline = ET.SubElement(drawing, '{%s}inline' % NS_WP,
                           {'distT': '0', 'distB': '0', 'distL': '0', 'distR': '0'})
    ET.SubElement(inline, '{%s}extent' % NS_WP,
                  {'cx': str(emu(width_pt)), 'cy': str(emu(h_pt))})
    ET.SubElement(inline, '{%s}effectExtent' % NS_WP,
                  {'l': '0', 't': '0', 'r': '0', 'b': '0'})
    ET.SubElement(inline, '{%s}docPr' % NS_WP,
                  {'id': str(docpr_id), 'name': name})
    ET.SubElement(inline, '{%s}cNvGraphicFramePr' % NS_WP)
    graphic = ET.SubElement(inline, '{%s}graphic' % NS_A)
    gdata = ET.SubElement(graphic, '{%s}graphicData' % NS_A,
                          {'uri': 'http://schemas.openxmlformats.org/drawingml/2006/picture'})
    pic = ET.SubElement(gdata, '{%s}pic' % NS_PIC)
    nv = ET.SubElement(pic, '{%s}nvPicPr' % NS_PIC)
    ET.SubElement(nv, '{%s}cNvPr' % NS_PIC, {'id': str(cnvpr_id), 'name': name})
    ET.SubElement(nv, '{%s}cNvPicPr' % NS_PIC)
    bf = ET.SubElement(pic, '{%s}blipFill' % NS_PIC)
    ET.SubElement(bf, '{%s}blip' % NS_A).set('{%s}embed' % NS_R, rid)
    stretch = ET.SubElement(bf, '{%s}stretch' % NS_A)
    ET.SubElement(stretch, '{%s}fillRect' % NS_A)
    spPr = ET.SubElement(pic, '{%s}spPr' % NS_PIC)
    xfrm = ET.SubElement(spPr, '{%s}xfrm' % NS_A)
    ET.SubElement(xfrm, '{%s}off' % NS_A, {'x': '0', 'y': '0'})
    ET.SubElement(xfrm, '{%s}ext' % NS_A,
                  {'cx': str(emu(width_pt)), 'cy': str(emu(h_pt))})
    geom = ET.SubElement(spPr, '{%s}prstGeom' % NS_A, {'prst': 'rect'})
    ET.SubElement(geom, '{%s}avLst' % NS_A)
    return p


def embed_images(docx, images, cell_key='附录', width=280.0,
                 in_place=False, backup=False):
    """Embed PNG figures into one section cell.

    ``images`` is an iterable of ``(heading_prefix, png_path, width_pt | None)``;
    a ``None`` width falls back to ``width``. Returns ``(out_path, count)``.

    The package is rebuilt through :func:`build_report.atomic_write_package`, so
    adding ``word/media/*`` is atomic too and a failure never truncates the
    target (D-07 applies to this script as well since 1.3.13).
    """
    docx = Path(docx)
    images = list(images)
    if not images:
        raise ValueError('no images given')
    root = B.read_xml(docx)
    cell = None
    for ti, ri, ci, key in B.FIELDS:
        if key == cell_key:
            cell = B.get_cell(root, ti, ri, ci)
            break
    if cell is None:
        raise ValueError('unknown cell: %s' % cell_key)

    with zipfile.ZipFile(docx) as z:
        parts = [(info, z.read(info.filename)) for info in z.infolist()]
    part_map = {info.filename: data for info, data in parts}
    orig_doc = part_map['word/document.xml']

    media_nums = [int(m.group(1)) for n in part_map
                  if (m := re.search(r'image(\d+)\.', n))]
    next_media = max(media_nums) + 1 if media_nums else 1

    # wp:docPr / pic:cNvPr 的 id 在整份文档里必须唯一；不能拿 media 序号凑，
    # 否则遇到既有 id 相同的基底（换模板时很常见）会产生重复 id，Word 打开时
    # 会提示「需要修复」。从文档里已有的最大 id 之后接着排（1.3.16）。
    WP_NS = '{%s}' % NS_WP
    A_NS = '{%s}' % NS_A
    PIC_NS = '{%s}' % NS_PIC

    def max_id(*tags):
        values = [int(e.get('id')) for tag in tags for e in root.iter(tag)
                  if (e.get('id') or '').strip().isdigit()]
        return max(values, default=0)

    next_docpr = max_id(WP_NS + 'docPr') + 1
    # pic:cNvPr 是 picture 命名空间里的（基底自带的图都用它），a:cNvPr 是
    # drawingml main 里的；两者共用同一套 id 空间，必须一起算最大值。
    next_cnvpr = max_id(PIC_NS + 'cNvPr', A_NS + 'cNvPr') + 1

    rels = ET.fromstring(part_map['word/_rels/document.xml.rels'])
    rids = [int(m.group(1)) for e in rels
            if (m := re.match(r'rId(\d+)', e.get('Id') or ''))]
    next_rid = max(rids) + 1

    ct = ET.fromstring(part_map['[Content_Types].xml'])
    CT_NS = 'http://schemas.openxmlformats.org/package/2006/content-types'
    if not any(e.get('Extension') == 'png' for e in ct.findall('{%s}Default' % CT_NS)):
        ET.SubElement(ct, '{%s}Default' % CT_NS,
                      {'Extension': 'png', 'ContentType': 'image/png'})

    # 用 cell 的直接子元素列表定位，避免 tcPr 等非段落子元素造成索引偏移。
    base = list(cell)

    def child_text(c):
        return ''.join(t.text or '' for t in c.iter(W + 't')).strip()

    def is_para(c):
        return c.tag == W + 'p'

    def find_heading(ch, prefix):
        for i, c in enumerate(ch):
            if is_para(c) and child_text(c).startswith(prefix):
                return i
        return None

    def next_section(ch, start):
        """返回下一个「实验」标题的索引；没有则返回末尾。"""
        for j in range(start + 1, len(ch)):
            if is_para(ch[j]) and child_text(ch[j]).startswith('实验'):
                return j
        return len(ch)

    offsets = 0
    for item in images:
        heading, png_path = item[0], item[1]
        item_width = item[2] if len(item) > 2 and item[2] else width
        png = Path(png_path)
        pw, ph = png_size(png)
        rid = 'rId%d' % next_rid
        media_name = 'image%d.png' % next_media
        ET.SubElement(rels, '{%s}Relationship' % NS_REL, {
            'Id': rid,
            'Type': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image',
            'Target': 'media/' + media_name})
        part_map['word/media/' + media_name] = png.read_bytes()
        para = make_image_paragraph(rid, next_docpr, next_cnvpr,
                                    'flowchart_' + png.stem, item_width, pw, ph)
        # 锚点用初始快照 base 计算（固定），实际插入索引 = base 锚点 + 已插入图数：
        # 每插入一张图，其后的元素索引都 +1，故用全局累计 offsets 补偿，同一
        # 标题多张图也自然依次排在下一小节标题之前。
        head_idx = find_heading(base, heading)
        if head_idx is None:
            raise ValueError('heading not found: %s (cell=%s)' % (heading, cell_key))
        anchor = next_section(base, head_idx)
        insert_pos = anchor + offsets
        cell.insert(insert_pos, para)
        offsets += 1
        print('embedded %s after code of %s as %s' % (png.name, heading, media_name))
        next_media += 1
        next_rid += 1
        next_docpr += 1
        next_cnvpr += 1

    part_map['word/document.xml'] = B.serialize_document(root, orig_doc)
    # 默认命名空间必须注册：否则 ElementTree 会写成 <ns0:Relationships> /
    # <ns0:Types>，Word 宽容能打开，但很多 OOXML 预览器按标签名匹配，
    # 找不到 Relationship 就解析不到图片 -> 图片显示为空框（1.3.9 修复）。
    ET.register_namespace('', NS_REL)
    part_map['word/_rels/document.xml.rels'] = ET.tostring(
        rels, encoding='utf-8', xml_declaration=True)
    ET.register_namespace('', CT_NS)
    part_map['[Content_Types].xml'] = ET.tostring(
        ct, encoding='utf-8', xml_declaration=True)

    out = docx if in_place else docx.with_name(docx.stem + '_withfig.docx')
    entries = [(info, part_map[info.filename]) for info, _ in parts]
    known = {i.filename for i, _ in parts}
    for name, data in part_map.items():
        if name not in known:
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            entries.append((info, data))
    B.atomic_write_package(out, entries, backup=backup)
    return out, len(images)


def parse_image_spec(spec, default_width):
    """``标题=路径[:宽度pt]`` -> ``(标题, 路径, 宽度)``。

    只把末尾的 ":数字" 当宽度，Windows 路径的盘符冒号（C:\\...）不会误拆。
    """
    if '=' not in spec:
        raise ValueError('bad image spec: %s (expect 标题前缀=路径[:宽度pt])' % spec)
    heading, png_path = spec.split('=', 1)
    width = default_width
    m = re.search(r':(\d+(?:\.\d+)?)$', png_path)
    if m:
        width = float(m.group(1))
        png_path = png_path[:m.start()]
    return heading, png_path, width


def main(argv=None):
    ap = argparse.ArgumentParser(description="PNG 流程图嵌入 docx 附录")
    ap.add_argument('--docx', required=True)
    ap.add_argument('--cell', default='附录', help='目标字段名，默认附录')
    ap.add_argument('--image', action='append', required=True,
                    help='小节标题前缀=PNG路径[:宽度pt]，可重复')
    ap.add_argument('--width', type=float, default=280, help='图片宽度 pt，默认 280')
    ap.add_argument('--in-place', action='store_true', help='覆盖输入文件')
    ap.add_argument('--backup', action='store_true',
                    help='with --in-place, keep a .bak copy before rewriting')
    args = ap.parse_args(argv)

    images = [parse_image_spec(spec, args.width) for spec in args.image]
    out, count = embed_images(Path(args.docx), images, args.cell, args.width,
                              args.in_place, args.backup)
    print('saved', out, out.stat().st_size, '(%d figure(s))' % count)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

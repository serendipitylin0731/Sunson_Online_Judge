# -*- coding: utf-8 -*-
"""星火 OJ — 极简 XLSX 读写（纯标准库：zipfile + xml.etree）

只做两件事：
1. build_xlsx(sheets)  生成带样式、多工作表的 .xlsx（下载导入模板用）
2. read_table(data)    把 .xlsx / .csv 的第一个工作表读成二维字符串表

没有第三方依赖，也不需要 Office 环境。
"""
import io
import re
import csv
import zipfile
import xml.etree.ElementTree as ET

NS_MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
NS_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL_SHEET = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet'

_BAD_XML = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f]')


# ------------------------------------------------------------------ 工具
def _local(tag):
    return tag.rsplit('}', 1)[-1]


def _esc(text):
    text = _BAD_XML.sub('', str(text))
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _col_letter(n):
    """1 -> A, 27 -> AA"""
    out = ''
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def _col_index(ref):
    """A1 -> 0, AB12 -> 27"""
    n = 0
    for ch in ref:
        if ch.isalpha():
            n = n * 26 + (ord(ch.upper()) - 64)
        else:
            break
    return max(n - 1, 0)


# ------------------------------------------------------------------ 写出
_STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="%s">
<fonts count="3">
<font><sz val="11"/><color rgb="FF1F2430"/><name val="等线"/><charset val="134"/></font>
<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="等线"/><charset val="134"/></font>
<font><sz val="11"/><color rgb="FF4F46E5"/><name val="等线"/><charset val="134"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF4F46E5"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border>
<left style="thin"><color rgb="FFD5D9E4"/></left>
<right style="thin"><color rgb="FFD5D9E4"/></right>
<top style="thin"><color rgb="FFD5D9E4"/></top>
<bottom style="thin"><color rgb="FFD5D9E4"/></bottom>
<diagonal/>
</border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="5">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1"><alignment vertical="center" wrapText="0"/></xf>
<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="常规" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>''' % NS_MAIN

_CONTENT_TYPES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
%s
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>'''

_ROOT_RELS = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>'''


def _cell_xml(ref, value, style):
    if value is None or value == '':
        return '<c r="%s" s="%d"/>' % (ref, style)
    if isinstance(value, bool):
        return '<c r="%s" s="%d" t="inlineStr"><is><t>%s</t></is></c>' % (
            ref, style, '是' if value else '否')
    if isinstance(value, (int, float)):
        return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, value)
    return '<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (
        ref, style, _esc(value))


def _sheet_xml(sheet, tab_selected):
    rows = sheet.get('rows') or [[]]
    widths = sheet.get('widths') or []
    header = sheet.get('header', True)
    note_rows = set(sheet.get('note_rows') or ())
    text_columns = set(sheet.get('text_columns') or ())
    max_col = max([len(r) for r in rows] + [1])

    parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="%s">' % NS_MAIN,
             '<dimension ref="A1:%s%d"/>' % (_col_letter(max_col), max(len(rows), 1))]

    view = '<sheetView workbookViewId="0"%s>' % (' tabSelected="1"' if tab_selected else '')
    if header:
        view += ('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
                 '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>')
    view += '</sheetView>'
    parts.append('<sheetViews>%s</sheetViews>' % view)
    parts.append('<sheetFormatPr defaultRowHeight="17"/>')

    cols = ['<cols>']
    for i in range(max_col):
        w = widths[i] if i < len(widths) else 14
        style = ' style="4"' if i + 1 in text_columns else ''
        cols.append('<col min="%d" max="%d" width="%s" customWidth="1"%s/>' % (i + 1, i + 1, w, style))
    cols.append('</cols>')
    parts.append(''.join(cols))

    parts.append('<sheetData>')
    for ri, row in enumerate(rows, start=1):
        if ri == 1 and header:
            style, ht = 1, 26
        elif ri in note_rows:
            style, ht = 3, None
        else:
            style, ht = 2, 20
        attr = ' r="%d"' % ri
        if ht:
            attr += ' ht="%s" customHeight="1"' % ht
        parts.append('<row%s>' % attr)
        for ci, val in enumerate(row, start=1):
            parts.append(_cell_xml('%s%d' % (_col_letter(ci), ri), val, style))
        parts.append('</row>')
    parts.append('</sheetData>')
    parts.append('</worksheet>')
    return ''.join(parts)


def build_xlsx(sheets):
    """sheets: [{'name': 工作表名, 'rows': [[值,...],...], 'widths': [列宽], 'header': True, 'note_rows': [1-based行号]}]"""
    sheets = sheets or [{'name': 'Sheet1', 'rows': [[]]}]
    buf = io.BytesIO()
    overrides, wb_sheets, wb_rels, files = [], [], [], {}
    for i, sh in enumerate(sheets, start=1):
        name = (sh.get('name') or ('Sheet%d' % i))[:31]
        overrides.append('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/'
                         'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i)
        wb_sheets.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (_esc(name), i, i))
        wb_rels.append('<Relationship Id="rId%d" Type="%s" Target="worksheets/sheet%d.xml"/>'
                       % (i, REL_SHEET, i))
        files['xl/worksheets/sheet%d.xml' % i] = _sheet_xml(sh, tab_selected=(i == 1))

    wb_rels.append('<Relationship Id="rIdS" Type="http://schemas.openxmlformats.org/officeDocument/'
                   '2006/relationships/styles" Target="styles.xml"/>')

    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="%s" xmlns:r="%s"><sheets>%s</sheets></workbook>'
                % (NS_MAIN, NS_REL, ''.join(wb_sheets)))
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s'
            '</Relationships>' % ''.join(wb_rels))

    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', _CONTENT_TYPES % '\n'.join(overrides))
        z.writestr('_rels/.rels', _ROOT_RELS)
        z.writestr('xl/workbook.xml', workbook)
        z.writestr('xl/_rels/workbook.xml.rels', rels)
        z.writestr('xl/styles.xml', _STYLES)
        for path, text in files.items():
            z.writestr(path, text)
    return buf.getvalue()


# ------------------------------------------------------------------ 读取
def _shared_strings(xml_bytes):
    out = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return out
    for si in root:
        if _local(si.tag) != 'si':
            continue
        out.append(''.join((t.text or '') for t in si.iter() if _local(t.tag) == 't'))
    return out


def _first_sheet_path(z, names):
    default = 'xl/worksheets/sheet1.xml'
    try:
        if 'xl/workbook.xml' in names:
            root = ET.fromstring(z.read('xl/workbook.xml'))
            rid = None
            for el in root.iter():
                if _local(el.tag) == 'sheet':
                    rid = el.get('{%s}id' % NS_REL)
                    break
            if rid and 'xl/_rels/workbook.xml.rels' in names:
                rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
                for el in rels.iter():
                    if _local(el.tag) == 'Relationship' and el.get('Id') == rid:
                        target = (el.get('Target') or '').replace('\\', '/')
                        if target.startswith('/'):
                            return target.lstrip('/')
                        return 'xl/' + target.lstrip('./')
    except Exception:
        pass
    cands = sorted(n for n in names
                   if n.startswith('xl/worksheets/') and n.endswith('.xml'))
    return cands[0] if cands else default


def _cell_value(cell, sst):
    t = cell.get('t')
    if t == 'inlineStr':
        return ''.join((x.text or '') for x in cell.iter() if _local(x.tag) == 't')
    v = None
    for child in cell:
        if _local(child.tag) == 'v':
            v = child
            break
    if v is None or v.text is None:
        return ''
    text = v.text
    if t == 's':
        try:
            return sst[int(text)]
        except (ValueError, IndexError):
            return ''
    if t == 'b':
        return '是' if text.strip() in ('1', 'true', 'TRUE') else '否'
    if t in (None, 'n'):
        # 纯数字：把 10.0 还原成 10，避免密码/用户名带 ".0"
        try:
            num = float(text)
            if num == int(num) and abs(num) < 1e15:
                return str(int(num))
        except (TypeError, ValueError):
            pass
    return text


def _read_sheet_xml(xml_bytes, sst):
    root = ET.fromstring(xml_bytes)
    rows = []
    for row in root.iter():
        if _local(row.tag) != 'row':
            continue
        cells, idx = {}, 0
        for cell in row:
            if _local(cell.tag) != 'c':
                continue
            ref = cell.get('r')
            if ref:
                idx = _col_index(ref)
            cells[idx] = _cell_value(cell, sst)
            idx += 1
        if not cells:
            rows.append([])
            continue
        width = max(cells) + 1
        rows.append([cells.get(i, '') for i in range(width)])
    return rows


def _sheet_targets(z, names):
    """按工作簿里的顺序返回 [(工作表名, zip 内路径)]。"""
    out = []
    try:
        rels = {}
        if 'xl/_rels/workbook.xml.rels' in names:
            root = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
            for el in root.iter():
                if _local(el.tag) == 'Relationship':
                    rels[el.get('Id')] = (el.get('Target') or '').replace('\\', '/')
        wb = ET.fromstring(z.read('xl/workbook.xml'))
        for el in wb.iter():
            if _local(el.tag) != 'sheet':
                continue
            rid = el.get('{%s}id' % NS_REL)
            target = rels.get(rid, '')
            if not target:
                continue
            if target.startswith('/'):
                path = target.lstrip('/')
            else:
                path = 'xl/' + target.lstrip('./')
            if path in names:
                out.append((el.get('name') or '', path))
    except Exception:
        out = []
    if not out:
        cands = sorted(n for n in names
                       if n.startswith('xl/worksheets/') and n.endswith('.xml'))
        out = [('Sheet%d' % (i + 1), p) for i, p in enumerate(cands)]
    return out


def _read_xlsx(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = set(z.namelist())
        sst = _shared_strings(z.read('xl/sharedStrings.xml')) \
            if 'xl/sharedStrings.xml' in names else []
        path = _first_sheet_path(z, names)
        xml_bytes = z.read(path)
    return _read_sheet_xml(xml_bytes, sst)


def _read_delimited(data):
    text = None
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = data.decode('utf-8', 'replace')
    if not text.strip():
        return []
    sample = text[:4000]
    delim = ','
    if sample.count('\t') > sample.count(','):
        delim = '\t'
    elif sample.count(';') > sample.count(',') and sample.count(',') == 0:
        delim = ';'
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    return [[(c or '').strip() for c in row] for row in reader]


def read_table(data):
    """返回二维字符串表（第一个工作表）。xlsx 依据 zip 魔数判断，其余按纯文本解析。"""
    if not data:
        return []
    if data[:2] == b'PK':
        return _read_xlsx(data)
    return _read_delimited(data)


def read_sheets(data):
    """读全部工作表：返回 [{'name': 工作表名, 'rows': 二维表}, ...]。

    CSV / TSV 只有一张工作表，名字固定为 Sheet1。
    """
    if not data:
        return []
    if data[:2] != b'PK':
        return [{'name': 'Sheet1', 'rows': _read_delimited(data)}]
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = set(z.namelist())
            sst = _shared_strings(z.read('xl/sharedStrings.xml')) \
                if 'xl/sharedStrings.xml' in names else []
            out = []
            for name, path in _sheet_targets(z, names):
                try:
                    out.append({'name': name, 'rows': _read_sheet_xml(z.read(path), sst)})
                except Exception:
                    out.append({'name': name, 'rows': []})
            return out
    except zipfile.BadZipFile:
        raise ValueError('不是有效的 xlsx 文件')


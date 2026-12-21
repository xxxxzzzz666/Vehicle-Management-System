"""Build the single-sheet vehicle usage Excel export with explicit column widths."""

from datetime import date
from io import BytesIO
import re
from xml.etree.ElementTree import Element, SubElement, tostring
from zipfile import ZIP_DEFLATED, ZipFile


MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT = "http://schemas.openxmlformats.org/package/2006/content-types"
INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def element(parent, name, **attributes):
    return SubElement(parent, name, {key: str(value) for key, value in attributes.items()})


def add_row(sheet, index, values):
    row = element(sheet, "row", r=index)
    for col, value in enumerate(values):
        cell = element(row, "c", r=f"{chr(65 + col)}{index}")
        if isinstance(value, date) and value >= date(1900, 1, 1):
            cell.set("s", "1")
            serial = (value - date(1899, 12, 31)).days + (value >= date(1900, 3, 1))
            element(cell, "v").text = str(serial)
        elif isinstance(value, (int, float)):
            if col == 6:
                cell.set("s", "2")
            element(cell, "v").text = str(value)
        else:
            cell.set("t", "inlineStr")
            element(element(cell, "is"), "t").text = INVALID_XML.sub("", str(value))


def usage_workbook(start, end, usage):
    sheet = Element("worksheet", xmlns=MAIN)
    columns = element(sheet, "cols")
    for index, width in enumerate((16, 16, 13, 20, 13, 15, 13), 1):
        element(columns, "col", min=index, max=index, width=width, customWidth=1)
    rows = element(sheet, "sheetData")
    add_row(rows, 1, ("开始日期", "结束日期", "车辆编号", "车牌号", "使用次数", "同期总次数", "占比"))
    for index, item in enumerate(usage["vehicles"], 2):
        add_row(rows, index, (start, end, item["vehicle_id"], item["plate_no"],
                              item["count"], usage["total"], item["share_percent"] / 100))

    files = {
        "[Content_Types].xml": f'''<Types xmlns="{CONTENT}">
            <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
            <Default Extension="xml" ContentType="application/xml"/>
            <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
            <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
            <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
        </Types>''',
        "_rels/.rels": f'''<Relationships xmlns="{PACKAGE_REL}">
            <Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>
        </Relationships>''',
        "xl/workbook.xml": f'''<workbook xmlns="{MAIN}" xmlns:r="{REL}">
            <sheets><sheet name="车辆使用报表" sheetId="1" r:id="rId1"/></sheets>
        </workbook>''',
        "xl/_rels/workbook.xml.rels": f'''<Relationships xmlns="{PACKAGE_REL}">
            <Relationship Id="rId1" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/>
            <Relationship Id="rId2" Type="{REL}/styles" Target="styles.xml"/>
        </Relationships>''',
        "xl/styles.xml": f'''<styleSheet xmlns="{MAIN}">
            <numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy-mm-dd"/></numFmts>
            <fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
            <fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
            <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
            <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
            <cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
                <xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
                <xf numFmtId="10" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>
            <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
        </styleSheet>''',
        "xl/worksheets/sheet1.xml": tostring(sheet, encoding="utf-8", xml_declaration=True),
    }
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return output.getvalue()

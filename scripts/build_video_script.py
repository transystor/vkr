"""Сборка сценария видеозащиты в DOCX для последующего экспорта в PDF."""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "Сценарий видеозащиты.md"
OUTPUT = ROOT / "docs" / "Сценарий видеозащиты.docx"

BLUE = "1F4E79"
LIGHT_BLUE = "D9EAF7"
LIGHT_GRAY = "F2F2F2"
WHITE = "FFFFFF"


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=120, start=140, bottom=120, end=140) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, instruction, end))


def add_labelled_block(doc: Document, label: str, text: str, fill: str) -> None:
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    table.columns[0].width = Cm(4.1)
    table.columns[1].width = Cm(12.7)
    left, right = table.rows[0].cells
    left.width = Cm(4.1)
    right.width = Cm(12.7)
    left.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    right.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    shade(left, fill)
    shade(right, "FFFFFF")
    for cell in (left, right):
        set_cell_margins(cell)
    p = left.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(label)
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor.from_string(BLUE)
    p = right.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.12
    p.add_run(text)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def configure_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.08

    for name, size, color in (
        ("Title", 24, BLUE),
        ("Heading 1", 16, BLUE),
        ("Heading 2", 13, BLUE),
    ):
        style = styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")


def parse_segments(lines: list[str]):
    intro = []
    segments = []
    checklist = []
    current = None
    mode = "intro"

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("# "):
            continue
        if line == "## Монтажный чек-лист":
            if current:
                segments.append(current)
                current = None
            mode = "checklist"
            continue
        if line.startswith("## "):
            if current:
                segments.append(current)
            current = {"title": line[3:], "visual": "", "speech": ""}
            mode = "segment"
            continue
        if mode == "intro":
            intro.append(line)
        elif mode == "checklist" and line.startswith("- "):
            checklist.append(line[2:])
        elif mode == "segment" and current is not None:
            if line.startswith("Видеоряд:"):
                current["visual"] = line.removeprefix("Видеоряд:").strip()
            elif line.startswith("Текст:"):
                speech = line.removeprefix("Текст:").strip()
                if speech.startswith("«"):
                    speech = speech[1:]
                if speech.endswith("»."):
                    speech = speech[:-2] + "."
                elif speech.endswith("»"):
                    speech = speech[:-1]
                current["speech"] = speech

    if current:
        segments.append(current)
    return intro, segments, checklist


def build() -> None:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    intro, segments, checklist = parse_segments(lines)

    doc = Document()
    configure_styles(doc)
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21)
    section.top_margin = Cm(1.7)
    section.bottom_margin = Cm(1.6)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.6)
    add_page_number(section.footer.paragraphs[0])

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(115)
    r = p.add_run("СЦЕНАРИЙ ВИДЕОЗАЩИТЫ")
    r.bold = True
    r.font.name = "Arial"
    r.font.size = Pt(24)
    r.font.color.rgb = RGBColor.from_string(BLUE)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    r = p.add_run("Прогнозирование конечных свойств\nкомпозиционных материалов")
    r.font.name = "Arial"
    r.font.size = Pt(16)
    r.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(44)
    r = p.add_run("Автор: Геннадий Круглов")
    r.font.name = "Arial"
    r.font.size = Pt(13)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(50)
    r = p.add_run("Целевая длительность: 8 минут 30 секунд")
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor.from_string("555555")

    doc.add_page_break()
    doc.add_heading("Как пользоваться сценарием", level=1)
    for text in intro:
        doc.add_paragraph(text)
    tips = (
        "Запишите речь отдельно от экрана: так проще перезаписать неудачный фрагмент.",
        "Держите темп 105–115 слов в минуту и делайте короткую паузу при смене слайда.",
        "Не запускайте обучение моделей в ролике: покажите готовые метрики, код и работу приложения.",
    )
    for tip in tips:
        doc.add_paragraph(tip, style="List Bullet")

    doc.add_page_break()
    doc.add_heading("Поминутный сценарий", level=1)
    for i, segment in enumerate(segments, start=1):
        heading = doc.add_heading(segment["title"], level=2)
        heading.paragraph_format.keep_with_next = True
        add_labelled_block(doc, "ЧТО ПОКАЗЫВАТЬ", segment["visual"], LIGHT_BLUE)
        add_labelled_block(doc, "ЧТО ГОВОРИТЬ", segment["speech"], LIGHT_GRAY)

    doc.add_page_break()
    doc.add_heading("Монтажный чек-лист", level=1)
    for item in checklist:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("Финальная проверка", level=2)
    for item in (
        "В кадре нет личных данных, токенов, уведомлений и лишних вкладок.",
        "Ссылка github.com/transystor/vkr читается на экране.",
        "Приложение запускается заранее; медианный пример проверен до записи.",
        "Итоговая длительность находится в пределах 7–10 минут.",
        "Видео экспортировано в MP4, H.264, 1920×1080, 30 кадров в секунду.",
    ):
        doc.add_paragraph(item, style="List Bullet")

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()

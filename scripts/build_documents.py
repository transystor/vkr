#!/usr/bin/env python3
"""Сборка пояснительной записки и презентации из результатов проекта."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor as DocxRGBColor
from pptx.dml.color import RGBColor as PptRGBColor
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches as PptInches, Pt as PptPt

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FIGURES = ROOT / "artifacts" / "figures"
REPORTS = ROOT / "artifacts" / "reports"
SOURCE = DOCS / "explanatory_note.md"
OUTPUT_DOCX = DOCS / "Пояснительная записка ВКР.docx"
OUTPUT_PPTX = DOCS / "Презентация ВКР.pptx"
TEMPLATE = Path("/home/nestor/ВКР/ДАТАСАЙНС-ПРО/Шаблон презентации ЦДО МГТУ им. Н.Э.Баумана\u00a0.pptx")


def set_cell_text(cell, text: str, size: float = 10.0, bold: bool = False) -> None:
    cell.text = str(text)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for paragraph in cell.paragraphs:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
            run.font.size = Pt(size)
            run.font.bold = bold


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def add_descriptive_table(doc: Document) -> None:
    data = pd.read_csv(REPORTS / "descriptive_statistics.csv", index_col=0)
    table = doc.add_table(rows=1, cols=7)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    headers = ["Переменная", "Среднее", "Медиана", "Ст. откл.", "Минимум", "Максимум", "Пропуски"]
    for cell, header in zip(table.rows[0].cells, headers):
        set_cell_text(cell, header, 9, True)
    set_repeat_table_header(table.rows[0])
    for name, row in data.iterrows():
        values = [name, f"{row['mean']:.3f}", f"{row['median']:.3f}", f"{row['std']:.3f}", f"{row['min']:.3f}", f"{row['max']:.3f}", str(int(row['missing']))]
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            set_cell_text(cell, value, 8.5)
    caption = doc.add_paragraph("Таблица 1 – Описательные статистики объединённого набора данных")
    table._tbl.addprevious(caption._p)


def add_outlier_table(doc: Document) -> None:
    data = pd.read_csv(REPORTS / "outliers_iqr.csv", index_col=0)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, header in zip(table.rows[0].cells, ["Переменная", "Число выбросов", "Доля, процентов"]):
        set_cell_text(cell, header, 10, True)
    set_repeat_table_header(table.rows[0])
    for name, row in data.iterrows():
        cells = table.add_row().cells
        values = [name, int(row["outlier_count"]), f"{100 * row['outlier_share']:.2f}"]
        for cell, value in zip(cells, values):
            set_cell_text(cell, value, 9.5)
    caption = doc.add_paragraph("Таблица 2 – Результаты анализа выбросов методом IQR")
    table._tbl.addprevious(caption._p)


def add_metrics_table(doc: Document) -> None:
    data = pd.read_csv(REPORTS / "model_metrics.csv")
    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Цель", "Модель", "CV RMSE", "Train RMSE", "Test RMSE", "Test R²"]
    for cell, header in zip(table.rows[0].cells, headers):
        set_cell_text(cell, header, 9, True)
    set_repeat_table_header(table.rows[0])
    for _, row in data.iterrows():
        target = str(row["target"]).replace("Модуль упругости при растяжении, ГПа", "Модуль").replace("Прочность при растяжении, МПа", "Прочность").replace("Соотношение матрица-наполнитель", "Соотношение")
        values = [target, row["model"], f"{row['cv_RMSE']:.3f}", f"{row['train_RMSE']:.3f}", f"{row['test_RMSE']:.3f}", f"{row['test_R2']:.3f}"]
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            set_cell_text(cell, value, 8.5)
    caption = doc.add_paragraph("Таблица 3 – Результаты обучения и тестирования моделей")
    table._tbl.addprevious(caption._p)


def add_page_number(section, start: int = 3) -> None:
    section.footer.is_linked_to_previous = False
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_char1, instr_text, fld_char2])
    pg_num_type = OxmlElement("w:pgNumType")
    pg_num_type.set(qn("w:start"), str(start))
    section._sectPr.append(pg_num_type)


def configure_section(section) -> None:
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1)


def set_doc_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(14)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, alignment in [
        ("Heading 1", 16, WD_ALIGN_PARAGRAPH.CENTER),
        ("Heading 2", 14, WD_ALIGN_PARAGRAPH.LEFT),
    ]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = DocxRGBColor(0, 0, 0)
        style.paragraph_format.alignment = alignment
        style.paragraph_format.space_before = Pt(15)
        style.paragraph_format.space_after = Pt(15)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.first_line_indent = Cm(0 if name == "Heading 1" else 1.25)

    caption = doc.styles["Caption"]
    caption.font.name = "Times New Roman"
    caption._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    caption.font.size = Pt(14)
    caption.font.italic = False
    caption.font.color.rgb = DocxRGBColor(0, 0, 0)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_after = Pt(12)


def add_title_page(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ\nРОССИЙСКОЙ ФЕДЕРАЦИИ\n").bold = True
    p.add_run("Федеральное государственное автономное образовательное учреждение\nвысшего образования\n«Московский государственный технический университет имени Н. Э. Баумана\n(национальный исследовательский университет)»")
    doc.add_paragraph("\n\n\n")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run("ВЫПУСКНАЯ КВАЛИФИКАЦИОННАЯ РАБОТА")
    run.bold = True
    run.font.size = Pt(16)
    p.add_run("\nпо курсу\n«Наука о данных: профессиональный уровень (Data Science PRO)»")
    doc.add_paragraph("\n\n")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run("Прогнозирование конечных свойств новых материалов\n(композиционных материалов)")
    run.bold = True
    run.font.size = Pt(16)
    doc.add_paragraph("\n\n\n")
    p = doc.add_paragraph("Слушатель ____________________ Геннадий Круглов")
    p.paragraph_format.first_line_indent = Cm(0)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    doc.add_paragraph("\n\n")
    p = doc.add_paragraph("Москва, 2026")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)


def add_toc(doc: Document) -> None:
    heading = doc.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.first_line_indent = Cm(0)
    heading.paragraph_format.space_before = Pt(15)
    heading.paragraph_format.space_after = Pt(15)
    run = heading.add_run("Содержание")
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(16)
    run.font.bold = True
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run()
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Обновите оглавление в Microsoft Word: выделите поле и нажмите F9."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_char, instr, separate, placeholder, end])


def build_docx() -> None:
    doc = Document()
    set_doc_styles(doc)
    configure_section(doc.sections[0])
    doc.sections[0].footer.is_linked_to_previous = False
    add_title_page(doc)

    toc_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(toc_section)
    toc_section.footer.is_linked_to_previous = False
    add_toc(doc)

    main_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section(main_section)
    add_page_number(main_section, 3)

    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    first_top_heading = True
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            paragraph = doc.add_paragraph(line[2:], style="Heading 1")
            paragraph.paragraph_format.page_break_before = not first_top_heading
            first_top_heading = False
        elif line.startswith("## "):
            doc.add_paragraph(line[3:], style="Heading 2")
        elif line.startswith("- "):
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.left_indent = Cm(1.25)
            p.paragraph_format.first_line_indent = Cm(-0.63)
            p.add_run("– " + line[2:])
        elif line == "[[DESCRIPTIVE_TABLE]]":
            add_descriptive_table(doc)
        elif line == "[[OUTLIERS_TABLE]]":
            add_outlier_table(doc)
        elif line == "[[METRICS_TABLE]]":
            add_metrics_table(doc)
        elif line.startswith("[[FIGURE:"):
            match = re.fullmatch(r"\[\[FIGURE:([^|]+)\|(.+)\]\]", line)
            if not match:
                raise ValueError(f"Некорректный маркер рисунка: {line}")
            filename, caption = match.groups()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            image_path = FIGURES / filename
            width = Cm(16.5)
            if "pairwise" in filename:
                width = Cm(17)
            p.add_run().add_picture(str(image_path), width=width)
            doc.add_paragraph(caption, style="Caption")
        else:
            doc.add_paragraph(line)

    props = doc.core_properties
    props.title = "Прогнозирование конечных свойств композиционных материалов"
    props.author = "Геннадий Круглов"
    props.subject = "Выпускная квалификационная работа Data Science PRO"
    doc.save(OUTPUT_DOCX)


def delete_all_slides(prs: Presentation) -> None:
    slide_ids = list(prs.slides._sldIdLst)
    for slide_id in slide_ids:
        rel_id = slide_id.rId
        prs.part.drop_rel(rel_id)
        prs.slides._sldIdLst.remove(slide_id)


def style_text_frame(text_frame, size=22, color=PptRGBColor(31, 50, 73), bold=False):
    for paragraph in text_frame.paragraphs:
        paragraph.alignment = PP_ALIGN.LEFT
        for run in paragraph.runs:
            run.font.name = "Arial"
            run.font.size = PptPt(size)
            run.font.bold = bold
            run.font.color.rgb = color


def add_title_only(prs: Presentation, title: str):
    slide = prs.slides.add_slide(prs.slide_layouts[3])
    title_shape = slide.shapes.title
    if title_shape is None:
        title_shape = slide.shapes.add_textbox(
            PptInches(0.75), PptInches(0.35), PptInches(11.8), PptInches(0.7)
        )
    title_shape.text = title
    style_text_frame(title_shape.text_frame, 26, bold=True)
    return slide


def add_bullets(slide, bullets: list[str], left=0.8, top=1.65, width=11.2, height=5.1, font=22):
    box = slide.shapes.add_textbox(PptInches(left), PptInches(top), PptInches(width), PptInches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.clear()
    for index, text in enumerate(bullets):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = text
        paragraph.level = 0
        paragraph.space_after = PptPt(12)
        paragraph.font.name = "Arial"
        paragraph.font.size = PptPt(font)
        paragraph.font.color.rgb = PptRGBColor(31, 50, 73)
    return box


def add_picture_slide(prs: Presentation, title: str, image: Path, caption: str = "", width=10.5):
    slide = add_title_only(prs, title)
    slide.shapes.add_picture(str(image), PptInches((13.333 - width) / 2), PptInches(1.35), width=PptInches(width))
    if caption:
        box = slide.shapes.add_textbox(PptInches(0.8), PptInches(6.6), PptInches(11.7), PptInches(0.45))
        box.text_frame.text = caption
        style_text_frame(box.text_frame, 14)
    return slide


def build_presentation() -> None:
    prs = Presentation(TEMPLATE)
    delete_all_slides(prs)

    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.placeholders[0].text = "Прогнозирование свойств композиционных материалов"
    slide.placeholders[1].text = "Выпускная квалификационная работа\nГеннадий Круглов, 2026"

    slide = add_title_only(prs, "Задача и исходные данные")
    add_bullets(slide, [
        "X_bp: 1023 наблюдения и 10 характеристик",
        "X_nup: 1040 наблюдений и 3 характеристики",
        "INNER JOIN по индексу: 1023 × 13, пропусков нет",
        "Цели: модуль упругости, прочность, соотношение матрица–наполнитель",
    ])

    add_picture_slide(prs, "Конвейер решения", FIGURES / "00_pipeline_diagram.png", width=11.7)
    add_picture_slide(prs, "Разведочный анализ: распределения", FIGURES / "01_distributions_before_cleaning.png", width=10.6)
    add_picture_slide(prs, "Разведочный анализ: корреляции", FIGURES / "05_correlation_heatmap.png", "Большинство связей с целевыми переменными слабо выражено", width=8.5)

    slide = add_title_only(prs, "Предобработка")
    add_bullets(slide, [
        "Уникальные индексы, числовые типы, отсутствие пропусков",
        "IQR-правило: удалено 87 строк, осталось 936",
        "Разделение: 70 процентов обучение, 30 процентов тест",
        "StandardScaler внутри Pipeline — без утечки данных",
        "GridSearchCV, десять блоков, критерий выбора RMSE",
    ])

    slide = add_title_only(prs, "Сравниваемые модели")
    add_bullets(slide, [
        "Линейная и гребневая регрессия — базовые интерпретируемые модели",
        "Случайный лес и градиентный бустинг — нелинейные ансамбли",
        "SVR с RBF-ядром — нелинейная регрессия в масштабированном пространстве",
        "MLP — отдельная нейронная сеть для обратной задачи",
    ], font=20)

    add_picture_slide(prs, "Прогноз модуля упругости", FIGURES / "07_prediction_elastic_modulus.png", "Выбран SVR: Test RMSE = 2,945 ГПа; Test R² = 0,005", width=6.8)
    add_picture_slide(prs, "Прогноз прочности", FIGURES / "07_prediction_tensile_strength.png", "Выбран SVR: Test RMSE = 462,024 МПа; Test R² = −0,046", width=6.8)
    add_picture_slide(prs, "Нейронная сеть для соотношения", FIGURES / "09_prediction_matrix_filler_ratio.png", "MLP 128–64, tanh: Test RMSE = 0,908; Test R² = −0,083", width=6.8)

    app_image = FIGURES / "10_streamlit_app.png"
    if app_image.exists():
        add_picture_slide(prs, "Приложение Streamlit", app_image, "Два прямых прогноза, обратная задача и контроль экстраполяции", width=10.7)
    else:
        slide = add_title_only(prs, "Приложение Streamlit")
        add_bullets(slide, ["Прогноз двух механических свойств", "Рекомендация соотношения матрица–наполнитель", "Контроль выхода за обучающие диапазоны", "Воспроизводимая загрузка Pipeline и метаданных"])

    slide = add_title_only(prs, "Основной результат")
    add_bullets(slide, [
        "Все алгоритмы дают тестовый R² около нуля или ниже",
        "Сложные модели не превосходят устойчиво прогноз среднего",
        "Случайный лес переобучается: качество растёт только на train",
        "Причина — слабый сигнал и недостающие технологические факторы",
        "Прототип нельзя использовать вместо физических испытаний",
    ], font=20)

    slide = add_title_only(prs, "Воспроизводимость и развитие")
    add_bullets(slide, [
        "github.com/transystor/vkr",
        "Единый скрипт: данные → EDA → GridSearchCV → модели",
        "CSV с метриками, JSON с параметрами, joblib-модели",
        "Следующий шаг: расширить факторы, объём данных и внешнюю валидацию",
    ], font=20)

    prs.slides.add_slide(prs.slide_layouts[8])
    prs.core_properties.title = "Прогнозирование свойств композиционных материалов"
    prs.core_properties.author = "Геннадий Круглов"
    prs.save(OUTPUT_PPTX)


if __name__ == "__main__":
    build_docx()
    build_presentation()
    print(OUTPUT_DOCX)
    print(OUTPUT_PPTX)

#!/usr/bin/env python3
"""Обновить оглавление DOCX через LibreOffice UNO и экспортировать PDF."""

from __future__ import annotations

import sys
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue


def prop(name: str, value):
    item = PropertyValue()
    item.Name = name
    item.Value = value
    return item


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Использование: update_toc_and_export.py INPUT.docx OUTPUT.pdf")
    docx = Path(sys.argv[1]).resolve()
    pdf = Path(sys.argv[2]).resolve()

    local_context = uno.getComponentContext()
    resolver = local_context.ServiceManager.createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", local_context
    )
    context = resolver.resolve(
        "uno:socket,host=127.0.0.1,port=2002;urp;StarOffice.ComponentContext"
    )
    desktop = context.ServiceManager.createInstanceWithContext(
        "com.sun.star.frame.Desktop", context
    )
    document = desktop.loadComponentFromURL(
        uno.systemPathToFileUrl(str(docx)), "_blank", 0, (prop("Hidden", True),)
    )
    try:
        indexes = document.getDocumentIndexes()
        for index in range(indexes.getCount()):
            indexes.getByIndex(index).update()
        document.getTextFields().refresh()
        document.store()
        document.storeToURL(
            uno.systemPathToFileUrl(str(pdf)),
            (prop("FilterName", "writer_pdf_Export"), prop("Overwrite", True)),
        )
    finally:
        document.close(True)


if __name__ == "__main__":
    main()



import pymupdf
import pdfplumber


def extract_pdf_text(file_path: str):
    extracted_pages = []

    pdf_document = pymupdf.open(file_path)

    try:
        with pdfplumber.open(file_path) as table_document:

            for page_number, page in enumerate(pdf_document, start=1):

                table_page = table_document.pages[page_number - 1]
                found_tables = table_page.find_tables()
                table_areas = [pymupdf.Rect(t.bbox) for t in found_tables]

                # Skip text inside tables, so it isn't stored twice.
                text = "".join(
                    block[4]
                    for block in page.get_text("blocks")
                    if not any(
                        area.contains(
                            pymupdf.Point(
                                (block[0] + block[2]) / 2,
                                (block[1] + block[3]) / 2,
                            )
                        )
                        for area in table_areas
                    )
                )

                extracted_pages.append({
                    "page_number": page_number,
                    "content": text,
                    "tables": [t.extract() for t in found_tables]
                })

    finally:
        pdf_document.close()

    return extracted_pages

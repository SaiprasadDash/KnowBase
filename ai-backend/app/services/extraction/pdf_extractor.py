
import pymupdf
import pdfplumber


def extract_pdf_text(file_path: str):
    extracted_pages = []

    pdf_document = pymupdf.open(file_path)

    try:
        with pdfplumber.open(file_path) as table_document:

            for page_number, page in enumerate(pdf_document, start=1):

                text = page.get_text()

                table_page = table_document.pages[page_number - 1]
                tables = table_page.extract_tables()

                extracted_pages.append({
                    "page_number": page_number,
                    "content": text,
                    "tables": tables
                })

    finally:
        pdf_document.close()

    return extracted_pages

import pymupdf

def extract_pdf_text(file_path: str):
    extracted_pages = []

    document = pymupdf.open(file_path)

    for page_number, page in enumerate(document, start=1):
        text = page.get_text()

        extracted_pages.append({
            "page_number": page_number,
            "content": text
        })

    document.close()

    return extracted_pages
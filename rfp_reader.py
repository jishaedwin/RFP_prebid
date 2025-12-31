from PyPDF2 import PdfReader
from typing import List
from tqdm import tqdm

def read_rfp_pdf(pdf_path: str) -> List[str]:
    reader = PdfReader(pdf_path)
    pages_text = []

    for i, page in enumerate(tqdm(reader.pages, desc="Reading RFP pages")):
        text = page.extract_text()
        if text:
            pages_text.append(f"\n--- Page {i+1} ---\n{text}")

    return pages_text

from typing import List
from models import ClarificationQuestion

def chunk_text(text: str, chunk_size: int) -> List[dict]:
    """
    Splits text strictly by character count.
    Returns list of dicts: {'text': str, 'range': str}
    Range format: "1-1000", "1001-2000", etc.
    """
    chunks = []
    total_len = len(text)
    
    for i in range(0, total_len, chunk_size):
        chunk_content = text[i:i + chunk_size]
        start = i + 1
        end = min(i + chunk_size, total_len)
        range_str = f"{start}-{end}"
        chunks.append({
            "text": chunk_content,
            "range": range_str
        })
        
    return chunks

def write_full_markdown(text: str, path: str):
    """
    Saves the full verbatim text to a markdown file.
    """
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def write_markdown(questions: List[ClarificationQuestion], path: str):
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Pre-Bid Clarification Questions\n\n")

        for q in questions:
            f.write(f"## Question\n")
            f.write(f"- **Question:** {q.question}\n")
            f.write(f"- **Reference:** {q.reference}\n")
            f.write(f"- **Priority:** {q.priority}\n\n")

from openpyxl import Workbook
from typing import List
from models import ClarificationQuestion
import os

def write_excel(questions: List[ClarificationQuestion], output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Clarifications"

    # Header row
    ws.append(["Pre-Bid Question", "Reference", "Priority"])

    # Data rows
    for q in questions:
        ws.append([
            q.question,
            q.reference,
            q.priority
        ])

    wb.save(output_path)

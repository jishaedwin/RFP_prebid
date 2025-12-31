"""
FastAPI Backend for RFP Pre-Bid Clarification Generator

This backend provides endpoints for:
- File upload (PDF RFP documents)
- RFP analysis execution
- Result download (Markdown and Excel formats)
"""

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pathlib import Path
import shutil
import sys
from typing import Dict, Any

# Add parent directory to path to import existing modules
sys.path.append(str(Path(__file__).parent.parent))

from rfp_reader import read_rfp_pdf
from rfp_analyzer import analyze_rfp_chunk
from clarification_generator import generate_clarifications, generate_questions_from_chunk
from utils import chunk_text, write_markdown, write_excel, write_full_markdown
from config import MAX_CHARS_PER_CHUNK

app = FastAPI(title="RFP Pre-Bid Clarification API")

# Configure CORS to allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Define paths
UPLOAD_DIR = Path(__file__).parent.parent / "uploads"
OUTPUT_DIR = Path(__file__).parent.parent / "output"

# Ensure directories exist
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


@app.get("/")
def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "message": "RFP Analysis API is running"}


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Upload an RFP PDF file.
    
    Args:
        file: The uploaded PDF file
        
    Returns:
        Dictionary with upload status and file information
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Save the uploaded file
    file_path = UPLOAD_DIR / file.filename
    
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    return {
        "message": "File uploaded successfully",
        "filename": file.filename,
        "size": file_path.stat().st_size
    }


@app.post("/analyze")
async def analyze_rfp(filename: str) -> Dict[str, Any]:
    """
    Analyze an uploaded RFP file and generate clarification questions.
    
    Args:
        filename: Name of the uploaded PDF file
        
    Returns:
        Dictionary with analysis results and output file paths
    """
    pdf_path = UPLOAD_DIR / filename
    
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="File not found. Please upload the file first.")
    
    try:
        # 1. Read PDF
        pages = read_rfp_pdf(str(pdf_path))
        full_text = "\n".join(pages)
        
        # 2. Convert and store as Single Markdown Source of Truth
        md_source_path = OUTPUT_DIR / "full_rfp_source.md"
        write_full_markdown(full_text, str(md_source_path))
        
        # Read back to ensure we use the file as source of truth
        with open(md_source_path, "r", encoding="utf-8") as f:
             source_content = f.read()

        # 3. Process strictly in 1000-char chunks
        chunks = chunk_text(source_content, MAX_CHARS_PER_CHUNK)
        
        all_questions = []
        seen_questions = set()

        print(f"Processing {len(chunks)} chunks...")

        for chunk in chunks:
            chunk_content = chunk['text']
            chunk_range = chunk['range']
            
            # Generate questions for this chunk
            questions = generate_questions_from_chunk(chunk_content, chunk_range)
            
            for q in questions:
                # Deduplication (Basic string matching)
                q_sig = q.question.strip().lower()
                if q_sig not in seen_questions:
                    all_questions.append(q)
                    seen_questions.add(q_sig)
            
            # Optional: Add small delay if hitting rate limits, though generator handles retries
            import time
            time.sleep(1) # Polite delay
            
        # Post-Processing: Limit to 50 Max, Sort by Document Order (Ascending)
        # First, ensure we pick the best 50 if there are more (prioritize High)
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        all_questions.sort(key=lambda x: priority_order.get(x.priority, 3))
        
        top_50 = all_questions[:50]
        
        # Now, sort the top 50 by document order (source_range)
        def get_range_start(q):
            try:
                # source_range is "start-end"
                return int(q.source_range.split('-')[0])
            except:
                return 0

        top_50.sort(key=get_range_start)
        
        final_questions = top_50
        print(f"Sorted and filtered to {len(final_questions)} questions in document order.")
        
        # 4. Save outputs
        md_output = OUTPUT_DIR / "clarifications.md"
        excel_output = OUTPUT_DIR / "clarifications.xlsx"
        
        write_markdown(final_questions, str(md_output))
        write_excel(final_questions, str(excel_output))
        
        return {
            "message": "RFP analysis completed successfully",
            "questions_generated": len(final_questions),
            "outputs": {
                "markdown": "clarifications.md",
                "excel": "clarifications.xlsx",
                "source_md": "full_rfp_source.md"
            }
        }
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.get("/download/{format}")
async def download_results(format: str) -> FileResponse:
    """
    Download the generated clarification questions.
    
    Args:
        format: Either 'markdown' or 'excel'
        
    Returns:
        The requested file
    """
    if format == "markdown":
        file_path = OUTPUT_DIR / "clarifications.md"
        media_type = "text/markdown"
        filename = "clarifications.md"
    elif format == "excel":
        file_path = OUTPUT_DIR / "clarifications.xlsx"
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = "clarifications.xlsx"
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'markdown' or 'excel'")
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found. Please run analysis first.")
    
    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=filename
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

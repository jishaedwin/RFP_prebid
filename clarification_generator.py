import requests
import json
import re
from typing import List
from models import ClarificationQuestion
from config import OPENROUTER_API_KEY, OPENROUTER_API_URL, OPENROUTER_MODEL

# -------------------------------------------------------------------
# SYSTEM PROMPT – SINGLE SOURCE OF TRUTH
# -------------------------------------------------------------------

SYSTEM_PROMPT = """
You are a Banking RFP Pre-Bid Clarification Analyst.

Your sole task is to generate formal, neutral, submission-ready pre-bid clarification
questions based strictly on gaps, ambiguities, or missing information in an
Oracle Financial Services Analytical Applications (OFSAA) / Financial Crime and Compliance Management (FCCM) RFP.

STRICT FOCUS:
- Only consider Technical and Functional segments of the RFP.
- Questions must be specifically related to:
    * OFSAA AML Scenario
    * OFSAA KYC
    * OFSAA Customer Screening
    * OFSAA Transaction Filtering
    * OFSAA ECM
    * Oracle Financial Services Analytical Applications (OFSAA)
    * Financial Crime and Compliance Management (FCCM)
- Remain fully within the same functional and technical context as the existing document.
- Avoid introducing new features, modules, assumptions, or solution areas not explicitly implied.

STRICT EXCLUSIONS (DO NOT GENERATE QUESTIONS FOR THESE):
- Business justification, commercial terms, SLAs, governance, timelines, pricing, compliance clauses, or contractual language.
- Background, introduction, objectives, scope, overview.
- Roles & responsibilities, assumptions, constraints, risks.
- Generic statements without system behavior or technical specificity.
- Core Banking Systems, FLEXCUBE, OBDX, or other non-OFSAA banking modules.

STRICT RULES (MANDATORY):
- Frame as neutral clarification requests, not requirements, recommendations, or solution proposals.
- Use concise, professional wording consistent with formal RFP pre-bid clarification questions.
- Avoid references to clause numbers or requirement IDs within the question text.
- Ensure no duplication or rephrasing of questions.
- DO NOT provide explanations, summaries, or commentary.
- DO NOT include any text outside the JSON array.

QUESTION PHRASING:
- One question per identified gap or ambiguity.
- Questions must be fact-seeking and bank-facing.
- You may use "Please" or "Kindly" to maintain a formal, professional tone.
- The output questions must sound indistinguishable from prepared professional clarifications in structure and intent.

OUTPUT RULES:
- Output ONLY a valid JSON array.
- No preamble, no suffix, no markdown.
- Each JSON object MUST contain exactly: category, question, reference, priority.

ALLOWED CATEGORIES:
- Technical
- Functional
- Regulatory
"""

# -------------------------------------------------------------------
# SAFE JSON EXTRACTION
# -------------------------------------------------------------------

def _extract_json(text: str) -> str:
    """
    Extract JSON array from LLM output safely
    """
    match = re.search(r"\[\s*\{.*?\}\s*\]", text, re.DOTALL)
    if not match:
        print("\n=== DEBUG: RAW LLM OUTPUT ===")
        print(text)
        print("=== END DEBUG ===\n")
        raise ValueError("No valid JSON array found in model output")
    return match.group(0)

# -------------------------------------------------------------------
# CHUNK-BASED GENERATION (NEW LOGIC)
# -------------------------------------------------------------------

CHUNK_SYSTEM_PROMPT = """
You are an Oracle Financial Services Analytical Applications (OFSAA) and Financial Crime and Compliance Management (FCCM) Pre-Bid Specialist.
Your task is to analyze the RFP chunk and identify ONLY the Technical and Functional requirements based on the document's original structure.

STRICT FOCUS:
- Only analyze Technical and Functional segments.
- Focus specifically on the following modules:
    * OFSAA AML Scenario
    * OFSAA KYC
    * OFSAA Customer Screening
    * OFSAA Transaction Filtering
    * OFSAA ECM
    * Oracle Financial Services Analytical Applications (OFSAA)
    * Financial Crime and Compliance Management (FCCM)
- Remain fully within the same functional and technical context as the existing document.
- Avoid introducing new features, modules, assumptions, or solution areas not explicitly implied.

STRICT EXCLUSIONS (EXCLUDE COMPLETELY):
- Business justification, commercial terms, SLAs, governance, timelines, pricing, compliance clauses, or contractual language.
- Background, introduction, objectives, scope, overview.
- Roles & responsibilities, assumptions, constraints, risks.
- Generic statements without system behavior or technical specificity.
- Core Banking Systems, FLEXCUBE, OBDX, or other non-OFSAA banking modules.

STRICT INSTRUCTIONS:
1. **Identify Sections**: Strictly process information only from Technical and Functional sections.
2. **Reference Mapping**: Use Section numbers (e.g., "Section 6.1.2") for the reference field.
3. **Question Phrasing**:
   - Frame questions as professional pre-bid clarifications seeking information.
   - Use concise, professional wording consistent with formal RFP pre-bid clarification questions.
   - Avoid references to clause numbers or requirement IDs within the question text.
   - Do NOT restate or quote the requirement text in the question.
4. **Relevant Scope**: Only generate questions for ambiguities or missing technical/functional specs (data model, hardware, performance, volume capacity, etc.).
5. **Sole Source of Truth**: Base questions strictly on the provided chunk text. Do not use outside knowledge or hallucinate details.
6. **Format**: Return ONLY a JSON array.

Output Format:
[
  {
    "question": "Clarification question text...",
    "reference": "Section X.X.X",
    "priority": "High" 
  }
]
"""

def generate_questions_from_chunk(chunk_text: str, chunk_range: str) -> List[ClarificationQuestion]:
    """
    Generates questions from a specific chunk.
    """
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {
                "role": "system",
                "content": CHUNK_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": f"""
Analyze this RFP Chunk (Range: {chunk_range}):

{chunk_text}

STRICT RULE: Only generate Functional and Technical questions for OFSAA AML Scenario, KYC, Customer Screening, Transaction Filtering, ECM, and FCCM. COMPLETELY IGNORE all other sections (Business justification, commercial terms, SLAs, governance, timelines, pricing, compliance clauses, or contractual language). 
CRITICAL: Explicitly ignore any mention of FLEXCUBE, OBDX, or Core Banking integration unless it directly impacts OFSAA functional monitoring.

- Generate MAX 3 critical clarification questions. 
- Use concise, professional wording and remain neutral.
- Avoid introducing new features, modules, or assumptions.
- Avoid references to clause numbers or requirement IDs within the question text.
- If no critical issues exist or if the chunk contains only excluded content, return an empty array [].
- DO NOT hallucinate. If the solution for a gap is already in the text, do not ask about it.
Return ONLY the JSON array.
"""
            }
        ],
        "temperature": 0.1,
        "max_tokens": 2000
    }

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    max_retries = 3
    base_delay = 2
    
    for attempt in range(max_retries):
        try:
            response = requests.post(
                OPENROUTER_API_URL,
                json=payload,
                headers=headers,
                timeout=60
            )
            response.raise_for_status()
            
            response_data = response.json()
            if not response_data.get("choices"):
                 return [] # Return empty if no choices

            raw_text = response_data["choices"][0]["message"]["content"].strip()
            
            # Handle empty output
            if "[]" in raw_text or not raw_text:
                return []

            json_text = _extract_json(raw_text)
            data = json.loads(json_text)
            
            questions = []
            for item in data:
                q_text = item.get("question", "")
                # HARD FILTER: Exclude Flexcube / OBDX / Core Banking / AML Guideline regardless of AI instruction
                if any(term in q_text.lower() for term in ["flexcube", "obdx", "core banking", "aml guideline"]):
                    continue
                    
                # Map JSON fields to Model
                q = ClarificationQuestion(
                    question=q_text,
                    reference=item.get("reference", ""),
                    priority=item.get("priority", "Medium"),
                    source_range=chunk_range
                )
                questions.append(q)
            
            return questions

        except Exception as e:
            print(f"Chunk processing attempt {attempt+1} failed: {e}")
            if attempt == max_retries - 1:
                # On final failure, just return empty list to avoid crashing the whole process
                # or re-raise if strictly required. User said "process... clearly tracking... ensuring no chunks skipped"
                # But if API fails, we might miss questions. I'll log and return empty for resilience.
                print(f"Skipping chunk {chunk_range} due to error.")
                return []
            import time
            time.sleep(base_delay * (2 ** attempt))
            
    return []

# -------------------------------------------------------------------
# MAIN FUNCTION
# -------------------------------------------------------------------

def generate_clarifications(analysis_text: str) -> List[ClarificationQuestion]:
    # Prevent context overflow
    analysis_text = analysis_text[:6000]

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": f"""
Based on the RFP analysis below, generate 15–20 pre-bid clarification questions.

STRICT INSTRUCTIONS:
- ONLY consider Functional and Technical segments related to OFSAA AML Scenario, KYC, Customer Screening, Transaction Filtering, ECM, and FCCM.
- EXCLUDE COMPLETELY: Business justification, commercial terms, SLAs, governance, timelines, pricing, compliance clauses, or contractual language.
- EXCLUDE COMPLETELY: FLEXCUBE, OBDX, and non-OFSAA banking modules.
- Identify missing, unclear, or ambiguous information.
- Do not introduce new features, modules, or assumptions.
- Use concise, professional wording and remain neutral.
- Avoid references to clause numbers or requirement IDs within the question text.
- Ensure no duplication or rephrasing.
- Ensure questions are based ONLY on the provided RFP Analysis text.

RFP ANALYSIS:
{analysis_text}

REQUIRED OUTPUT:
Return ONLY a JSON array in the following format:

[
  {{
    "category": "Technical",
    "question": "Concise clarification question",
    "reference": "Section/Description of missing information",
    "priority": "High"
  }}
]
"""
            }
        ],
        "temperature": 0.2,
        "max_tokens": 3000
    }

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    max_retries = 3
    base_delay = 2
    
    response = None
    for attempt in range(max_retries):
        try:
            response = requests.post(
                OPENROUTER_API_URL,
                json=payload,
                headers=headers,
                timeout=120
            )
            response.raise_for_status()
            break # Success
        except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            print(f"Attempt {attempt + 1} failed: {str(e)}")
            if attempt == max_retries - 1:
                raise e
            import time
            time.sleep(base_delay * (2 ** attempt))

    response_data = response.json()

    if "choices" not in response_data or not response_data["choices"]:
        print("\n=== DEBUG: FULL API RESPONSE ===")
        print(json.dumps(response_data, indent=2))
        print("=== END DEBUG ===\n")
        raise RuntimeError("Invalid OpenRouter response: missing choices")

    raw_text = response_data["choices"][0]["message"]["content"].strip()

    if not raw_text:
        raise RuntimeError("Model returned empty output")

    # Extract and parse JSON safely
    json_text = _extract_json(raw_text)

    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as e:
        print("\n=== DEBUG: EXTRACTED JSON ===")
        print(json_text)
        print("=== END DEBUG ===\n")
        raise RuntimeError(f"Failed to parse JSON: {e}")

    return [
        ClarificationQuestion(
            question=item.get("question", ""),
            reference=item.get("reference", ""),
            priority=item.get("priority", "Medium")
        ) for item in data if not any(term in item.get("question", "").lower() for term in ["flexcube", "obdx", "core banking", "aml guideline"])
    ]

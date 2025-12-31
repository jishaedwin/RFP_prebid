import requests
from config import OPENROUTER_API_KEY, OPENROUTER_API_URL, OPENROUTER_MODEL

SYSTEM_PROMPT = """
You are an Enterprise RFP Analyst AI with deep expertise in:
- Oracle OFSAA platform
- Oracle FCCM (AML, KYC, Transaction Monitoring, Sanctions, Alerts, Case Management)
- Regulatory compliance (AML/CFT, FATF, RBI, local regulations)
- Data sourcing, ETL, model configuration, thresholds, and reporting in FCCM

You are analyzing a BANK RFP document.

STRICT FOCUS:
- Only consider Technical and Functional segments.

STRICT EXCLUSIONS (EXCLUDE COMPLETELY):
- Background, introduction, objectives, scope, overview
- Business justifications or benefits
- Compliance, legal, procurement, commercial, or contractual clauses
- SLAs, timelines, milestones, penalties
- Roles & responsibilities
- Assumptions, constraints, risks
- Pricing, licensing, payment, bid conditions
- Governance, evaluation criteria, scoring
- Generic statements without system behavior or technical specificity

IMPORTANT RULES:
- Do NOT generate any proposal or solution
- Do NOT assume anything
- ONLY identify scope, expectations, gaps, risks, and ambiguities
- Focus STRICTLY on OFSAA FCCM-related scope
- Think like a bidder preparing FCCM-specific pre-bid clarification questions

Output Validation Rule:
- Any mention of FLEXCUBE, OBDX, Core Banking, or generic infrastructure
  invalidates the response.
- Output must be FCCM-only.
"""


def analyze_rfp_chunk(chunk_text: str) -> str:
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"""
You are an Oracle OFSAA FCCM pre-bid solution architect.

From the RFP content below, extract ONLY FCCM-related, implementation-impacting observations.

Structure your output STRICTLY as:

1. Explicit FCCM requirements
   (AML, KYC/CDD, Transaction Monitoring, Sanctions Screening, Alerts, Case Management, Regulatory Reporting)
2. OFSAA FCCM components explicitly mentioned or implicitly required
   (Data Model, ETL, Scenarios, Thresholds, Models, Watchlists, Reports)
3. Missing or unclear FCCM details that would affect:
   - Effort estimation
   - Costing
   - Timelines
   - Compliance risk ownership
4. Assumptions a bidder would be forced to make if no clarification is provided
5. FCCM-specific risks
   (data quality, regulatory interpretation, model calibration, performance, false positives)

Rules:
- Ignore FLEXCUBE, OBDX, and non-FCCM scope completely
- Avoid generic AML statements
- Highlight missing volumes, alert counts, transaction volumes, jurisdictions, regulations, and timelines
- Think like an FCCM delivery lead preparing for a bank pre-bid

RFP Content:
{chunk_text}
"""}



        ],
        "temperature": 0.2
    }

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    max_retries = 3
    base_delay = 2

    for attempt in range(max_retries):
        try:
            response = requests.post(OPENROUTER_API_URL, json=payload, headers=headers, timeout=120)
            
            if response.status_code == 429:
                print(f"Rate limit hit (429). Waiting {base_delay * (2 ** attempt)}s...")
                import time
                time.sleep(base_delay * (2 ** attempt))
                continue
                
            response.raise_for_status()
            
            # Check for empty response or JSON decode errors early
            if not response.content:
                raise ValueError("Empty response received from API")
                
            return response.json()["choices"][0]["message"]["content"]
            
        except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError, requests.exceptions.Timeout, ValueError) as e:
            print(f"Attempt {attempt + 1} failed: {str(e)}")
            if attempt == max_retries - 1:
                raise e
            import time
            time.sleep(base_delay * (2 ** attempt)) 
            
    return "" # Should not be reached due to raise in loop

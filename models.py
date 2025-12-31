from dataclasses import dataclass
from typing import List

@dataclass
class ClarificationQuestion:
    question: str
    reference: str
    priority: str
    source_range: str = ""

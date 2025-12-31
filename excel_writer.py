import pandas as pd
from typing import List, Dict

def write_to_excel(questions: List[Dict], output_file: str):
    df = pd.DataFrame(questions)
    df.to_excel(output_file, index=False)

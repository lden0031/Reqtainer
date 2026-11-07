import pandas as pd
from pipeline.db import get_connection

# Conditional/fallback import pattern common in legacy repositories
try:
    import ujson as json_lib
except ImportError:
    import json as json_lib


def run_extraction():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM metrics", conn)
    summary = df.describe().to_json()
    parsed_summary = json_lib.loads(summary)
    print(f"Extracted {len(df)} rows.")
    return parsed_summary
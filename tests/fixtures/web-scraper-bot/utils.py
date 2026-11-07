import re

def clean_html_text(raw_html: str) -> str:
    clean_text = re.sub(r'<[^>]+>', '', raw_html)
    return clean_text.strip()
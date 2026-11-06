import sys
import requests
from bs4 import BeautifulSoup
from utils import clean_html_text


def scrape_site(url: str):
    response = requests.get(url, timeout=10)
    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.find("title")
    title_text = clean_html_text(title.string) if title else "No Title"
    print(f"Page Title: {title_text}")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    scrape_site(target)
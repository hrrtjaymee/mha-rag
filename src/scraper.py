import os
import re
import json
import argparse
import requests
from bs4 import BeautifulSoup
from pathlib import Path
from utils.logger import get_logger
from src.config.config import CHUNKS_PATH

HEADERS = {"User-Agent": "LoreBot/1.0 (educational RAG project)"}
logger = get_logger(__name__)

def fetch_wiki_page(wiki: str, title: str) -> str:
    url = f'https://{wiki}.fandom.com/api.php'
    params = {
        'action': 'query',
        'titles': title,
        'prop': 'revisions',
        'redirects': True,
        'rvprop': 'content',
        'rvslot': 'main',
        'format': 'json',
        'rvlimit': 1,
        'formatversion': '2',
    }

    resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    pages = data.get('query', {}).get('pages', [])
    if not pages or pages[0].get('missing'):
        raise ValueError(f'Page {title} not found on {wiki}.fandom.com')
    
    raw = pages[0]['revisions'][0]['content']
    return clean_wikitext(raw)

def clean_wikitext(raw: str) -> str:
    # Remove templates {{...}}
    while re.search(r"\{\{[^{}]*\}\}", text):
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    # Remove [[File:...]] and [[Image:...]]
    text = re.sub(r"\[\[(File|Image):[^\]]*\]\]", "", text, flags=re.IGNORECASE)
    # Unwrap [[link|display]] → display
    text = re.sub(r"\[\[[^\]|]*\|([^\]]+)\]\]", r"\1", text)
    # Unwrap [[link]] → link
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)
    # Remove bold/italic markup
    text = re.sub(r"'{2,3}", "", text)
    # Remove section headers markup but keep the text
    text = re.sub(r"={2,6}(.+?)={2,6}", r"\n\n## \1\n", text)
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Remove reference markers
    text = re.sub(r"<ref[^/]*/?>.*?</ref>", "", text, flags=re.DOTALL)
    # Collapse whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()

def chunk_text(text: str, title: str, wiki: str, chunk_size: int = 500, overlap: int = 50) -> list[dict]:
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunk_text = ' '.join(chunk_words)

        chunks.append({
            'id': f'{wiki}_{title}_{len(chunks)}'.replace(' ', '_'),
            'text': chunk_text,
            'source_title': title,
            'source_url': f'https://{wiki}.fandom.com/wiki/{title.replace(" ", "_")}',
            'wiki': wiki,
        })

        start += chunk_size - overlap
    return chunks

def scrape_and_save(wiki: str, pages: list[str], output_dir: str = CHUNKS_PATH):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    all_chunks = []

    for title in pages:
        try:
            logger.info(f'Fetching {title}...')
            text = fetch_wiki_page(wiki, title)
            chunks = chunk_text(text, title, wiki)
            all_chunks.extend(chunks)
            logger.info(f'  -> {len(chunks)} chunks')
        except Exception as e:
            logger.error(f'Failed: {e}')

    output_path = Path(output_dir) / f'{wiki}_chunks.json'

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(all_chunks, f, indent=2, ensure_ascii=False)
    return 

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Fandom wiki pages for RAG")
    parser.add_argument("--wiki", required=True, help="Wiki subdomain e.g. 'onepiece', 'naruto'")
    parser.add_argument("--pages", nargs="+", required=True, help="Page titles to scrape")
    parser.add_argument("--output", default=CHUNKS_PATH, help="Output directory")
    args = parser.parse_args()
 
    logger.info(f"🔍 Scraping {args.wiki}.fandom.com...")
    scrape_and_save(args.wiki, args.pages, args.output)
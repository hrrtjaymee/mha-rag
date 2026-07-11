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

def fetch_pages(cmtitle: str) -> list:
    url = f'https://myheroacademia.fandom.com/api.php'
    pages_params = {
        'action': 'query',
        'list': 'categorymembers',
        'cmtitle': cmtitle,
        'format': 'json',
        'climit': 500,
    }

    titles = []

    while True:
        response = requests.get(url, params=pages_params, headers=HEADERS, timeout=15)
        response = response.json()

        titles.extend([page['title'] for page in response['query']['categorymembers']])

        if 'continue' in response:
            pages_params['cmcontinue'] = response['continue']['cmcontinue']
        else:
            break

    if not titles:
        raise ValueError(f'No pages collected')

    return titles

def fetch_wiki_page(page: str) -> str:
    url = f'https://myheroacademia.fandom.com/api.php'
    title = page

    content_params = {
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
        
    resp = requests.get(url, params=content_params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    pages = data.get('query', {}).get('pages', [])
    if not pages or pages[0].get('missing'):
        raise ValueError(f'Page {title} not found on myheroacademia.fandom.com')
    
    raw = pages[0]['revisions'][0]['content']
    return clean_wikitext(raw)

def clean_wikitext(text: str) -> str:                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    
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

def chunk_text(text: str, page: str, chunk_size: int = 500, overlap: int = 50) -> list[dict]:
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunk_text = ' '.join(chunk_words)

        chunks.append({
            'id': f'MyHeroAcademia_{page}_{len(chunks)}'.replace(' ', '_'),
            'text': chunk_text,
            'source_title': page,
            'source_url': f'https://myheroacademia.fandom.com/wiki/{page.replace(" ", "_")}',
            'wiki': 'My Hero Academia',
        })

        start += chunk_size - overlap
    return chunks

def scrape_and_save(output_dir: str = CHUNKS_PATH):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    all_chunks = []

    categories = ['Category:Quirks'] #Quirks, World, Characters

    try:
        logger.info('Fetching all relevant pages')
        for category in categories:
            response = fetch_pages(cmtitle=category)

            while True:
                for page in response:
                    logger.info(f'Fetching {page}...')
                    clean_text = fetch_wiki_page(page=page)
                    chunks = chunk_text(clean_text, page=page)
                    all_chunks.extend(chunks)
                    logger.info(f'  -> {len(chunks)} chunks')

                    output_path = Path(output_dir) / f'{page}_chunks.json'

                    with open(output_path, 'w', encoding='utf-8') as f:
                        json.dump(all_chunks, f, indent=2, ensure_ascii=False)
                
    except Exception as e:
        logger.error(f'Failed: {e}')
    
    return 

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Fandom wiki pages for My Hero Academia")
    logger.info(f"🔍 Scraping myheroacademia.fandom.com...")
    scrape_and_save()
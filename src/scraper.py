import os
import re
import json
import argparse
import requests
from bs4 import BeautifulSoup
from pathlib import Path

HEADERS = {"User-Agent": "LoreBot/1.0 (educational RAG project)"}
 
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
        'rvlimit': 2,
        'formatversion': '2',
    }

    resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    pages = data.get('query', {}).get('pages', [])
    if not pages or pages[0].get('missing'):
        raise ValueError(f'Page {title} not found on {wiki}.fandom.com')
    
    raw = pages[0]['revisions'][0]['content']
    # return clean_wikitext(raw)
    return raw


print(fetch_wiki_page(wiki='myheroacademia', title='All Might'))

def clean_wikitext(raw: str) -> str:
    # Remove templates {{...}}
    text = re.sub(r"\{\{[^}]*\}\}", "", raw, flags=re.DOTALL)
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


def chunk_text():
    return

def scrape_and_save():
    return
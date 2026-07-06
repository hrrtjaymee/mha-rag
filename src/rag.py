import json
import os
from pathlib import Path
from typing import Optional
from utils.logger import get_logger
from src.clients.chroma_db import get_chromadb_client
from src.config.config import CHROMA_PATH, COLLECTION, EMBED_MODEL, TOP_K, CHUNKS_PATH

logger = get_logger(__name__)

def index_chunks(chunks_path: str) -> int:
    #load chuniks from json and uspert into chroma db

    collection = get_chromadb_client()

    with open(chunks_path, encoding='utf-8') as f:
            chunks = json.load()

    if not chunks:
         return 0
    
    existing_ids = set(collection.get(ids=[c['id'] for c in chunks])['ids'])
    new_chunks = [c for c in chunks if c['id'] not in existing_ids]

    if new_chunks is None:
        logger.info('No new chunks to be indexed found')
        return 0
    
    try:
        collection.uspert(
            ids=[c['id'] for c in new_chunks],
            documents=[c['text'] for c in new_chunks],
            metadatas=[{
                    'source_title': c['title'],
                    'source_url': c['source_url'],
                    'wiki': c['wiki']
            } for c in new_chunks]
        )

        logger.info(f'{len(new_chunks)} new chunks successfully indexed')
    except RuntimeError as e:
         raise RuntimeError('Error in indexing new chunks') from e
    
    return len(new_chunks)

def index_all_in_dir():
    paths = list(Path(CHUNKS_PATH).glob('_chunks.json'))
    if not paths:
         logger.info(f'No chunk files found in {CHUNKS_PATH}')
         return
    
    for path in paths:
         logger.info(f'Indexing {path}')
         index_chunks(str(path))

import json
import os
from pathlib import Path
from typing import Optional
from utils.logger import get_logger
from src.clients.chroma_db import get_chromadb_client
from src.clients.gemini import get_gemini_client, get_interaction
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

def search_collection(prompt: str, k: int = TOP_K) -> list[dict]:
     try:
          collection = get_chromadb_client()
     except Exception as e:
         logger.fatal(f'Error in making ChromaDB client: {e}')
         return {
              'answer': '',
              'sources': '',
              'chunks_used': 0
         }

     try:
          results = collection.query(
          query_texts=[prompt],
          n_results=min(k, collection.count()),
          include=['documents', 'metadatas', 'distances']
          )
     except RuntimeError as e:
          raise RuntimeError('Error in queryig for context') from e

     chunks = []
     for doc, meta, dist in zip(
         results['documents'][0],
         results['metadatas'][0],
         results['distances'][0]
     ):
          chunks.append({
              'text': doc,
              'source_title': meta['source_title'],
              'source_url': meta['source_url'],
              'wiki': meta['wiki'],
              'score': round(1 - dist, 3)
          })
     logger.info('Retrieved relevant chunks to prompt')
     return chunks

def ask(prompt: str, chat_history: list[dict] | None) -> dict:
     chunks = search_collection(prompt)

     if not chunks:
          return {
               'answer': 'I don\'t have information on this! Use the sidebar to index some wiki pages first.',
               'sources': [],
               'chunks_used': []
          }

     context_parts = []
     for i, c in enumerate(chunks, 1):
          context_parts.append(
               f'[Excerpt {i} - {c['source_title']}]\n{c['text']}'
          )
     context = '\n\n---\n\n'.join(context_parts)

     messages = chat_history or []
     messages = messages + [{
          'role': 'user',
          'context': f'Wiki excerpts:"\n\n{context}\n\n---\n\nQuestion: {prompt}'
     }]

     try:
          client = get_gemini_client()
          interaction = get_interaction(client=client, input=messages)
     except Exception as e:
          logger.fatal(f'Error in getting Geminie client: {e}')
          return {
              'answer': '',
              'sources': '',
              'chunks_used': 0
         }     
     
     output =  interaction.output_text
     sources = list({c['source_title']: c for c in chunks}.values())

     logger.info('Retreived answer from model')
     return {
          'answer': output,
          'sources': sources,
          'chunks_used': chunks
     } 


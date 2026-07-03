import chromadb
from chromadb.utils import embedding_functions
from pathlib import Path
from typing import Optional
from utils.logger import get_logger
from src.config.config import CHROMA_PATH, COLLECTION, EMBED_MODEL

logger = get_logger(__name__)

_chroma_client: Optional[chromadb.PersistentClient] = None
_collection = None

def get_chromadb_client():
  global _chroma_client, _collection
  if _chroma_client is None:
    try:
      Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)
      _chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
      logger.info('ChromaDB client connected')
      ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBED_MODEL)
      _collection = _chroma_client.get_or_create_collection(
        name=COLLECTION,
        embedding_function=ef,
        metadata={'hnsw:space': 'cosine'}
        )
      logger.info('Collection retrived')

    except Exception as e:
      raise RuntimeError('Error in  ChromaDB client: ') from e
    
  return _collection

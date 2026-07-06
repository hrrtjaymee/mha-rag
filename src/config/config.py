##chromadbn
CHROMA_PATH = 'data/chroma_db'
CHUNKS_PATH = 'data/chunks'
COLLECTION='lore'
EMBED_MODEL = 'all_MiniLM-L6-v2'
TOP_K = 5

#gemini
GEMINI_MODEL = 'gemini-3.5-flash-lite'
SYSTEM_PROMPT = ''' You are a lore expert. Answer the user's questions ONLY using the provided wiki excerpts.
If the answer isn't in the excerpts, say: 'I couldn't find that in my knowledge base - try adding more wiki pages!'
Be concise but thorough. Mention which article(s) your answer comes from.

Format your answer like this:
Answer - Article name
'''


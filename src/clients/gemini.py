from dotenv import load_dotenv
from google import genai
import os
from utils.logger import get_logger
from src.config.config import GEMINI_MODEL, SYSTEM_PROMPT

logger = get_logger(__name__)

load_dotenv()

def get_gemini_client():
    try:
        client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
        logger.info('Connected to Gemini Client')
    except Exception as e:
        logger.error('Error when connecting to Gemini client')
        raise RuntimeError(f'Failed to connect to Gemini API: {e}')
    return client

def get_interaction(client: genai.Client, input: str) -> dict:
    try:
        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            input=input,
            system_instruction=SYSTEM_PROMPT,
            max_output_tokens=1024
        )
        logger.info('Processed prompt with Gemini model: ', GEMINI_MODEL)
    except:
        raise RuntimeError(f'Failed to process prompt')
    return interaction.output_text

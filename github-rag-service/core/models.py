from pathlib import Path

from core.config import settings
from sentence_transformers import CrossEncoder, SentenceTransformer

MODEL_DIR = Path("models")


async def load_embedding_model():
    local_path = MODEL_DIR / "all-MiniLM-L6-v2"
    return SentenceTransformer(
        str(local_path) if local_path.is_dir() else settings.embedding_model
    )


async def load_cross_encoder_model():
    local_path = MODEL_DIR / "ms-marco-MiniLM-L-6-v2"
    return CrossEncoder(
        str(local_path) if local_path.is_dir() else settings.cross_encoder_model
    )

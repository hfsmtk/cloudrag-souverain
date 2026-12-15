import json
import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    minio_endpoint: str = field(default_factory=lambda: os.getenv('MINIO_ENDPOINT', 'minio:9000'))
    minio_access: str = field(default_factory=lambda: os.getenv('MINIO_ROOT_USER', ''))
    minio_secret: str = field(default_factory=lambda: os.getenv('MINIO_ROOT_PASSWORD', ''))
    bucket: str = 'documents'
    qdrant_url: str = field(default_factory=lambda: os.getenv('QDRANT_URL', 'http://qdrant:6333'))
    ollama_url: str = field(default_factory=lambda: os.getenv('OLLAMA_URL', 'http://ollama:11434'))
    embed_model: str = field(default_factory=lambda: os.getenv('EMBED_MODEL', 'bge-m3'))
    chat_model: str = field(default_factory=lambda: os.getenv('CHAT_MODEL', 'qwen2.5:3b'))
    chunk_size: int = field(default_factory=lambda: int(os.getenv('CHUNK_SIZE', '1200')))
    chunk_overlap: int = field(default_factory=lambda: int(os.getenv('CHUNK_OVERLAP', '200')))
    min_score: float = field(default_factory=lambda: float(os.getenv('MIN_SCORE', '0.45')))
    poll_seconds: int = field(default_factory=lambda: int(os.getenv('POLL_SECONDS', '15')))
    max_bytes: int = 20 * 1024 * 1024
    max_text_chars: int = 2_000_000
    vector_collection: str = 'cloudrag'
    collections: tuple = ('cloud', 'enseignants')
    users: dict = field(default_factory=lambda: json.loads(os.getenv('AUTH_USERS_JSON', '{}')))

    def __post_init__(self):
        if not 0 <= self.chunk_overlap < self.chunk_size or self.chunk_size < 100:
            raise ValueError('Découpage invalide : 0 <= chevauchement < taille, taille >= 100')
        if not 0 <= self.min_score <= 1 or self.poll_seconds < 1:
            raise ValueError('Seuil ou intervalle invalide')

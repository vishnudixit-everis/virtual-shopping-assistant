"""
Text Embedder Module

Text embeddings using Sentence Transformers and CLIP.
"""
import numpy as np
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass
import hashlib

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings
from app.ml.embeddings.clip_embedder import get_clip_embedder

logger = get_logger(__name__)


@dataclass
class TextEmbeddingResult:
    """Text embedding result."""
    embedding: np.ndarray
    model: str
    embedding_dim: int
    text_hash: str
    
    def to_bytes(self) -> bytes:
        """Convert embedding to bytes."""
        return self.embedding.tobytes()
    
    @classmethod
    def from_bytes(cls, data: bytes, embedding_dim: int, model: str, text_hash: str) -> "TextEmbeddingResult":
        """Create from bytes."""
        embedding = np.frombuffer(data, dtype=np.float32)
        return cls(
            embedding=embedding,
            model=model,
            embedding_dim=embedding_dim,
            text_hash=text_hash
        )


class TextEmbedder:
    """
    Text embedder using multiple models.
    
    Supports Sentence Transformers for semantic search and
    CLIP for image-text alignment.
    """
    
    DEFAULT_MODEL = "all-MiniLM-L6-v2"
    
    def __init__(
        self,
        model_name: Optional[str] = None,
        device: str = "auto",
        use_clip: bool = False,
    ):
        """
        Initialize text embedder.
        
        Args:
            model_name: Sentence Transformer model name
            device: Device to run on
            use_clip: Also use CLIP for text embeddings
        """
        self.model_name = model_name or self.DEFAULT_MODEL
        self.use_clip = use_clip
        
        if device == "auto":
            self.device = "cuda" if (TORCH_AVAILABLE and torch.cuda.is_available()) else "cpu"
        else:
            self.device = device
        
        self._model = None
        self._clip_embedder = None
        self._initialized = False
        
        self._initialize()
    
    def _initialize(self) -> None:
        """Initialize embedding models."""
        try:
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                logger.info(f"Loading text model: {self.model_name}")
                self._model = SentenceTransformer(self.model_name, device=self.device)
                self._initialized = True
            else:
                logger.warning("Sentence Transformers not available")
            
            if self.use_clip:
                self._clip_embedder = get_clip_embedder()
            
            logger.info("Text embedder initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize text embedder: {e}")
            self._initialized = False
    
    @property
    def embedding_dim(self) -> int:
        """Get embedding dimension."""
        if self._model is not None:
            return self._model.get_sentence_embedding_dimension()
        return 384  # Default dimension
    
    def embed(
        self,
        text: str,
        normalize: bool = True
    ) -> Optional[TextEmbeddingResult]:
        """
        Generate embedding for text.
        
        Args:
            text: Input text
            normalize: Whether to normalize embedding
            
        Returns:
            TextEmbeddingResult
        """
        if not self._initialized:
            return self._fallback_embedding(text)
        
        try:
            # Generate embedding
            embedding = self._model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=normalize
            )
            
            return TextEmbeddingResult(
                embedding=embedding.astype(np.float32),
                model=self.model_name,
                embedding_dim=len(embedding),
                text_hash=self._hash_text(text)
            )
            
        except Exception as e:
            logger.error(f"Text embedding failed: {e}")
            return self._fallback_embedding(text)
    
    def embed_batch(
        self,
        texts: List[str],
        normalize: bool = True,
        show_progress: bool = False
    ) -> List[TextEmbeddingResult]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of input texts
            normalize: Whether to normalize embeddings
            show_progress: Show progress bar
            
        Returns:
            List of TextEmbeddingResult
        """
        if not self._initialized:
            return [self._fallback_embedding(t) for t in texts]
        
        try:
            embeddings = self._model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=normalize,
                show_progress_bar=show_progress
            )
            
            results = []
            for text, embedding in zip(texts, embeddings):
                results.append(TextEmbeddingResult(
                    embedding=embedding.astype(np.float32),
                    model=self.model_name,
                    embedding_dim=len(embedding),
                    text_hash=self._hash_text(text)
                ))
            
            return results
            
        except Exception as e:
            logger.error(f"Batch text embedding failed: {e}")
            return [self._fallback_embedding(t) for t in texts]
    
    def embed_for_visual_search(
        self,
        text: str,
        normalize: bool = True
    ) -> Optional[np.ndarray]:
        """
        Generate CLIP-aligned text embedding for visual search.
        
        Args:
            text: Search query
            normalize: Whether to normalize
            
        Returns:
            CLIP text embedding
        """
        if self._clip_embedder is None:
            self._clip_embedder = get_clip_embedder()
        
        return self._clip_embedder.embed_text(text, normalize)
    
    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """Compute cosine similarity between embeddings."""
        e1 = embedding1 / np.linalg.norm(embedding1)
        e2 = embedding2 / np.linalg.norm(embedding2)
        return float(np.dot(e1, e2))
    
    def semantic_search(
        self,
        query: str,
        corpus: List[str],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search over a corpus.
        
        Args:
            query: Search query
            corpus: List of texts to search
            top_k: Number of results
            
        Returns:
            List of {text, score, index} dicts
        """
        # Embed query
        query_embedding = self.embed(query)
        if query_embedding is None:
            return []
        
        # Embed corpus
        corpus_embeddings = self.embed_batch(corpus)
        if not corpus_embeddings:
            return []
        
        # Compute similarities
        corpus_matrix = np.array([e.embedding for e in corpus_embeddings])
        similarities = np.dot(corpus_matrix, query_embedding.embedding)
        
        # Get top-k
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append({
                "text": corpus[idx],
                "score": float(similarities[idx]),
                "index": int(idx)
            })
        
        return results
    
    def _hash_text(self, text: str) -> str:
        """Generate hash for text."""
        return hashlib.md5(text.encode()).hexdigest()[:16]
    
    def _fallback_embedding(self, text: str) -> TextEmbeddingResult:
        """Generate fallback embedding when model unavailable."""
        np.random.seed(hash(text) % (2**32))
        embedding = np.random.randn(self.embedding_dim).astype(np.float32)
        embedding = embedding / np.linalg.norm(embedding)
        
        return TextEmbeddingResult(
            embedding=embedding,
            model="fallback",
            embedding_dim=len(embedding),
            text_hash=self._hash_text(text)
        )
    
    def close(self) -> None:
        """Release resources."""
        self._model = None
        self._initialized = False
        
        if TORCH_AVAILABLE and torch.cuda.is_available():
            torch.cuda.empty_cache()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Singleton instance
_text_embedder: Optional[TextEmbedder] = None


def get_text_embedder() -> TextEmbedder:
    """Get shared text embedder instance."""
    global _text_embedder
    if _text_embedder is None:
        _text_embedder = TextEmbedder()
    return _text_embedder

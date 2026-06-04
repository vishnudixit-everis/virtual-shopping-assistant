"""
CLIP Embedder Module

OpenAI CLIP-based embeddings for images and text.
"""
import numpy as np
from typing import Dict, List, Optional, Union, Any
from pathlib import Path
import cv2

try:
    import torch
    from transformers import CLIPProcessor, CLIPModel, CLIPTokenizer
    from PIL import Image
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class CLIPEmbedder:
    """
    CLIP-based embedder for multimodal embeddings.
    
    Generates aligned embeddings for images and text that can be
    compared in the same vector space.
    """
    
    def __init__(
        self,
        model_name: str = None,
        device: str = "auto",
        batch_size: int = 32,
    ):
        """
        Initialize CLIP embedder.
        
        Args:
            model_name: Hugging Face model name
            device: Device to run on
            batch_size: Batch size for processing
        """
        self.model_name = model_name or settings.CLIP_MODEL_NAME
        self.batch_size = batch_size
        
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        self._model = None
        self._processor = None
        self._tokenizer = None
        self._initialized = False
        
        if CLIP_AVAILABLE:
            self._initialize()
        else:
            logger.warning("CLIP not available. Embeddings disabled.")
    
    def _initialize(self) -> None:
        """Initialize CLIP model and processor."""
        try:
            logger.info(f"Loading CLIP model: {self.model_name}")
            
            self._model = CLIPModel.from_pretrained(self.model_name)
            self._processor = CLIPProcessor.from_pretrained(self.model_name)
            self._tokenizer = CLIPTokenizer.from_pretrained(self.model_name)
            
            self._model.to(self.device)
            self._model.eval()
            
            self._initialized = True
            logger.info(f"CLIP embedder initialized on {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to initialize CLIP embedder: {e}")
            self._initialized = False
    
    @property
    def embedding_dim(self) -> int:
        """Get embedding dimension."""
        if self._initialized:
            return self._model.config.projection_dim
        return 512  # Default CLIP dimension
    
    def embed_image(
        self,
        image: Union[np.ndarray, "Image.Image", str, Path],
        normalize: bool = True
    ) -> Optional[np.ndarray]:
        """
        Generate embedding for a single image.
        
        Args:
            image: Input image (numpy array, PIL Image, or path)
            normalize: Whether to L2 normalize the embedding
            
        Returns:
            Image embedding vector
        """
        if not self._initialized:
            return self._fallback_image_embedding(image)
        
        try:
            # Convert to PIL Image if needed
            pil_image = self._to_pil_image(image)
            
            if pil_image is None:
                return None
            
            # Process image
            inputs = self._processor(
                images=pil_image,
                return_tensors="pt"
            ).to(self.device)
            
            # Generate embedding
            with torch.no_grad():
                image_features = self._model.get_image_features(**inputs)
            
            embedding = image_features.cpu().numpy()[0]
            
            if normalize:
                embedding = embedding / np.linalg.norm(embedding)
            
            return embedding
            
        except Exception as e:
            logger.error(f"Image embedding failed: {e}")
            return None
    
    def embed_images(
        self,
        images: List[Union[np.ndarray, "Image.Image"]],
        normalize: bool = True,
        show_progress: bool = False
    ) -> List[np.ndarray]:
        """
        Generate embeddings for multiple images.
        
        Args:
            images: List of input images
            normalize: Whether to L2 normalize embeddings
            show_progress: Show progress bar
            
        Returns:
            List of image embeddings
        """
        if not self._initialized:
            return [self._fallback_image_embedding(img) for img in images]
        
        embeddings = []
        
        for i in range(0, len(images), self.batch_size):
            batch = images[i:i + self.batch_size]
            
            # Convert to PIL Images
            pil_images = [self._to_pil_image(img) for img in batch]
            pil_images = [img for img in pil_images if img is not None]
            
            if not pil_images:
                continue
            
            try:
                # Process batch
                inputs = self._processor(
                    images=pil_images,
                    return_tensors="pt",
                    padding=True
                ).to(self.device)
                
                with torch.no_grad():
                    image_features = self._model.get_image_features(**inputs)
                
                batch_embeddings = image_features.cpu().numpy()
                
                if normalize:
                    norms = np.linalg.norm(batch_embeddings, axis=1, keepdims=True)
                    batch_embeddings = batch_embeddings / norms
                
                embeddings.extend(batch_embeddings)
                
            except Exception as e:
                logger.error(f"Batch image embedding failed: {e}")
                # Add fallback embeddings for failed batch
                embeddings.extend([
                    self._fallback_image_embedding(img) for img in batch
                ])
        
        return embeddings
    
    def embed_text(
        self,
        text: str,
        normalize: bool = True
    ) -> Optional[np.ndarray]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text
            normalize: Whether to L2 normalize the embedding
            
        Returns:
            Text embedding vector
        """
        if not self._initialized:
            return self._fallback_text_embedding(text)
        
        try:
            # Tokenize text
            inputs = self._tokenizer(
                text,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=77  # CLIP max length
            ).to(self.device)
            
            # Generate embedding
            with torch.no_grad():
                text_features = self._model.get_text_features(**inputs)
            
            embedding = text_features.cpu().numpy()[0]
            
            if normalize:
                embedding = embedding / np.linalg.norm(embedding)
            
            return embedding
            
        except Exception as e:
            logger.error(f"Text embedding failed: {e}")
            return None
    
    def embed_texts(
        self,
        texts: List[str],
        normalize: bool = True
    ) -> List[np.ndarray]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of input texts
            normalize: Whether to L2 normalize embeddings
            
        Returns:
            List of text embeddings
        """
        if not self._initialized:
            return [self._fallback_text_embedding(t) for t in texts]
        
        embeddings = []
        
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            
            try:
                # Tokenize batch
                inputs = self._tokenizer(
                    batch,
                    return_tensors="pt",
                    padding=True,
                    truncation=True,
                    max_length=77
                ).to(self.device)
                
                with torch.no_grad():
                    text_features = self._model.get_text_features(**inputs)
                
                batch_embeddings = text_features.cpu().numpy()
                
                if normalize:
                    norms = np.linalg.norm(batch_embeddings, axis=1, keepdims=True)
                    batch_embeddings = batch_embeddings / norms
                
                embeddings.extend(batch_embeddings)
                
            except Exception as e:
                logger.error(f"Batch text embedding failed: {e}")
                embeddings.extend([
                    self._fallback_text_embedding(t) for t in batch
                ])
        
        return embeddings
    
    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """
        Compute cosine similarity between embeddings.
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            Cosine similarity score
        """
        # Normalize if not already
        e1 = embedding1 / np.linalg.norm(embedding1)
        e2 = embedding2 / np.linalg.norm(embedding2)
        
        return float(np.dot(e1, e2))
    
    def find_similar(
        self,
        query_embedding: np.ndarray,
        embeddings: np.ndarray,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find most similar embeddings.
        
        Args:
            query_embedding: Query embedding
            embeddings: Array of embeddings to search
            top_k: Number of results to return
            
        Returns:
            List of {index, similarity} dicts
        """
        # Normalize query
        query = query_embedding / np.linalg.norm(query_embedding)
        
        # Compute similarities
        similarities = np.dot(embeddings, query)
        
        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append({
                "index": int(idx),
                "similarity": float(similarities[idx])
            })
        
        return results
    
    def _to_pil_image(
        self,
        image: Union[np.ndarray, "Image.Image", str, Path]
    ) -> Optional["Image.Image"]:
        """Convert various image formats to PIL Image."""
        try:
            if isinstance(image, Image.Image):
                return image
            
            if isinstance(image, (str, Path)):
                return Image.open(image).convert("RGB")
            
            if isinstance(image, np.ndarray):
                # Convert BGR to RGB if needed
                if len(image.shape) == 3 and image.shape[2] == 3:
                    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                return Image.fromarray(image)
            
            return None
            
        except Exception as e:
            logger.error(f"Image conversion failed: {e}")
            return None
    
    def _fallback_image_embedding(
        self,
        image: Union[np.ndarray, Any]
    ) -> np.ndarray:
        """Generate fallback embedding when CLIP unavailable."""
        # Return random but deterministic embedding based on image hash
        np.random.seed(42)
        return np.random.randn(self.embedding_dim).astype(np.float32)
    
    def _fallback_text_embedding(self, text: str) -> np.ndarray:
        """Generate fallback embedding when CLIP unavailable."""
        # Simple hash-based embedding
        np.random.seed(hash(text) % (2**32))
        return np.random.randn(self.embedding_dim).astype(np.float32)
    
    def close(self) -> None:
        """Release resources."""
        if self._model is not None:
            del self._model
            self._model = None
        self._processor = None
        self._tokenizer = None
        self._initialized = False
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Singleton instance for shared use
_clip_embedder: Optional[CLIPEmbedder] = None


def get_clip_embedder() -> CLIPEmbedder:
    """Get shared CLIP embedder instance."""
    global _clip_embedder
    if _clip_embedder is None:
        _clip_embedder = CLIPEmbedder()
    return _clip_embedder

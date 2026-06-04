"""
Image Embedder Module

Multi-model image embedding with CLIP, BLIP, and custom models.
"""
import numpy as np
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass
from enum import Enum
import cv2

try:
    import torch
    from PIL import Image
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings
from app.ml.embeddings.clip_embedder import CLIPEmbedder, get_clip_embedder

logger = get_logger(__name__)


class EmbeddingModel(str, Enum):
    """Available embedding models."""
    CLIP = "clip"
    BLIP = "blip"
    COMBINED = "combined"


@dataclass
class ImageEmbeddingResult:
    """Image embedding result with metadata."""
    embedding: np.ndarray
    model: str
    embedding_dim: int
    image_features: Optional[Dict[str, Any]] = None
    
    def to_bytes(self) -> bytes:
        """Convert embedding to bytes for storage."""
        return self.embedding.tobytes()
    
    @classmethod
    def from_bytes(cls, data: bytes, embedding_dim: int, model: str) -> "ImageEmbeddingResult":
        """Create from bytes."""
        embedding = np.frombuffer(data, dtype=np.float32)
        return cls(embedding=embedding, model=model, embedding_dim=embedding_dim)


class ImageEmbedder:
    """
    Multi-model image embedder.
    
    Supports CLIP, BLIP, and combined embeddings for visual search
    and recommendation systems.
    """
    
    def __init__(
        self,
        default_model: EmbeddingModel = EmbeddingModel.CLIP,
        device: str = "auto",
    ):
        """
        Initialize image embedder.
        
        Args:
            default_model: Default embedding model to use
            device: Device to run on
        """
        self.default_model = default_model
        
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        self._clip_embedder: Optional[CLIPEmbedder] = None
        self._blip_model = None
        self._blip_processor = None
        
        self._initialized = False
        self._initialize()
    
    def _initialize(self) -> None:
        """Initialize embedding models."""
        try:
            # Initialize CLIP
            self._clip_embedder = get_clip_embedder()
            
            # Initialize BLIP for combined embeddings
            if self.default_model in [EmbeddingModel.BLIP, EmbeddingModel.COMBINED]:
                self._initialize_blip()
            
            self._initialized = True
            logger.info("Image embedder initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize image embedder: {e}")
            self._initialized = False
    
    def _initialize_blip(self) -> None:
        """Initialize BLIP model."""
        try:
            from transformers import BlipProcessor, BlipModel
            
            model_name = settings.BLIP_MODEL_NAME
            self._blip_processor = BlipProcessor.from_pretrained(model_name)
            self._blip_model = BlipModel.from_pretrained(model_name)
            self._blip_model.to(self.device)
            self._blip_model.eval()
            
            logger.info("BLIP model initialized")
            
        except Exception as e:
            logger.warning(f"BLIP initialization failed: {e}")
            self._blip_model = None
    
    def embed(
        self,
        image: Union[np.ndarray, "Image.Image", str],
        model: Optional[EmbeddingModel] = None,
        extract_features: bool = False
    ) -> Optional[ImageEmbeddingResult]:
        """
        Generate embedding for an image.
        
        Args:
            image: Input image
            model: Embedding model to use
            extract_features: Extract additional image features
            
        Returns:
            ImageEmbeddingResult containing embedding and metadata
        """
        model = model or self.default_model
        
        if model == EmbeddingModel.CLIP:
            return self._embed_clip(image, extract_features)
        elif model == EmbeddingModel.BLIP:
            return self._embed_blip(image, extract_features)
        elif model == EmbeddingModel.COMBINED:
            return self._embed_combined(image, extract_features)
        
        return None
    
    def embed_batch(
        self,
        images: List[Union[np.ndarray, "Image.Image"]],
        model: Optional[EmbeddingModel] = None
    ) -> List[ImageEmbeddingResult]:
        """
        Generate embeddings for multiple images.
        
        Args:
            images: List of input images
            model: Embedding model to use
            
        Returns:
            List of ImageEmbeddingResult
        """
        model = model or self.default_model
        
        if model == EmbeddingModel.CLIP:
            embeddings = self._clip_embedder.embed_images(images)
            return [
                ImageEmbeddingResult(
                    embedding=emb,
                    model="clip",
                    embedding_dim=len(emb)
                )
                for emb in embeddings
            ]
        
        # For other models, process individually
        return [self.embed(img, model) for img in images]
    
    def _embed_clip(
        self,
        image: Union[np.ndarray, "Image.Image", str],
        extract_features: bool = False
    ) -> Optional[ImageEmbeddingResult]:
        """Generate CLIP embedding."""
        embedding = self._clip_embedder.embed_image(image)
        
        if embedding is None:
            return None
        
        features = None
        if extract_features:
            features = self._extract_image_features(image)
        
        return ImageEmbeddingResult(
            embedding=embedding,
            model="clip",
            embedding_dim=len(embedding),
            image_features=features
        )
    
    def _embed_blip(
        self,
        image: Union[np.ndarray, "Image.Image", str],
        extract_features: bool = False
    ) -> Optional[ImageEmbeddingResult]:
        """Generate BLIP embedding."""
        if self._blip_model is None:
            logger.warning("BLIP not available, falling back to CLIP")
            return self._embed_clip(image, extract_features)
        
        try:
            # Convert to PIL
            pil_image = self._to_pil_image(image)
            
            if pil_image is None:
                return None
            
            # Process image
            inputs = self._blip_processor(
                images=pil_image,
                return_tensors="pt"
            ).to(self.device)
            
            with torch.no_grad():
                outputs = self._blip_model.get_image_features(**inputs)
            
            embedding = outputs.cpu().numpy()[0]
            embedding = embedding / np.linalg.norm(embedding)
            
            features = None
            if extract_features:
                features = self._extract_image_features(image)
            
            return ImageEmbeddingResult(
                embedding=embedding,
                model="blip",
                embedding_dim=len(embedding),
                image_features=features
            )
            
        except Exception as e:
            logger.error(f"BLIP embedding failed: {e}")
            return self._embed_clip(image, extract_features)
    
    def _embed_combined(
        self,
        image: Union[np.ndarray, "Image.Image", str],
        extract_features: bool = False
    ) -> Optional[ImageEmbeddingResult]:
        """Generate combined CLIP + BLIP embedding."""
        clip_result = self._embed_clip(image, False)
        blip_result = self._embed_blip(image, False)
        
        if clip_result is None:
            return blip_result
        if blip_result is None:
            return clip_result
        
        # Concatenate embeddings
        combined = np.concatenate([
            clip_result.embedding,
            blip_result.embedding
        ])
        
        # Normalize combined embedding
        combined = combined / np.linalg.norm(combined)
        
        features = None
        if extract_features:
            features = self._extract_image_features(image)
        
        return ImageEmbeddingResult(
            embedding=combined,
            model="combined",
            embedding_dim=len(combined),
            image_features=features
        )
    
    def _extract_image_features(
        self,
        image: Union[np.ndarray, "Image.Image", str]
    ) -> Dict[str, Any]:
        """Extract visual features from image."""
        try:
            # Convert to numpy if needed
            if isinstance(image, Image.Image):
                image = np.array(image)
                if len(image.shape) == 3 and image.shape[2] == 3:
                    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            elif isinstance(image, str):
                image = cv2.imread(image)
            
            if image is None:
                return {}
            
            features = {}
            
            # Dominant color
            small = cv2.resize(image, (50, 50))
            pixels = small.reshape(-1, 3).astype(np.float32)
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            _, _, centers = cv2.kmeans(
                pixels, 3, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
            )
            
            # Convert to RGB hex
            colors = []
            for center in centers:
                r, g, b = int(center[2]), int(center[1]), int(center[0])
                colors.append(f"#{r:02x}{g:02x}{b:02x}")
            features["dominant_colors"] = colors
            
            # Brightness
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            features["brightness"] = float(np.mean(gray) / 255)
            
            # Contrast
            features["contrast"] = float(np.std(gray) / 127.5)
            
            # Colorfulness
            b, g, r = cv2.split(image.astype(np.float32))
            rg = np.abs(r - g)
            yb = np.abs(0.5 * (r + g) - b)
            features["colorfulness"] = float(
                (np.std(rg) + np.std(yb)) / 255 * 2
            )
            
            return features
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return {}
    
    def _to_pil_image(
        self,
        image: Union[np.ndarray, "Image.Image", str]
    ) -> Optional["Image.Image"]:
        """Convert to PIL Image."""
        try:
            if isinstance(image, Image.Image):
                return image
            
            if isinstance(image, str):
                return Image.open(image).convert("RGB")
            
            if isinstance(image, np.ndarray):
                if len(image.shape) == 3 and image.shape[2] == 3:
                    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                return Image.fromarray(image)
            
            return None
            
        except Exception as e:
            logger.error(f"PIL conversion failed: {e}")
            return None
    
    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """Compute cosine similarity between embeddings."""
        e1 = embedding1 / np.linalg.norm(embedding1)
        e2 = embedding2 / np.linalg.norm(embedding2)
        return float(np.dot(e1, e2))
    
    def close(self) -> None:
        """Release resources."""
        if self._blip_model is not None:
            del self._blip_model
            self._blip_model = None
        self._blip_processor = None
        
        if TORCH_AVAILABLE and torch.cuda.is_available():
            torch.cuda.empty_cache()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Singleton instance
_image_embedder: Optional[ImageEmbedder] = None


def get_image_embedder() -> ImageEmbedder:
    """Get shared image embedder instance."""
    global _image_embedder
    if _image_embedder is None:
        _image_embedder = ImageEmbedder()
    return _image_embedder

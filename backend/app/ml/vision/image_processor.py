"""
Image Processor Module

Common image processing utilities for the ML pipeline.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
import io
import base64
import cv2

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class ImageProcessor:
    """
    Image processing utilities for the ML pipeline.
    
    Handles image loading, resizing, color correction, and format conversion.
    """
    
    SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
    
    def __init__(
        self,
        max_size: int = 1920,
        quality: int = 90,
    ):
        """
        Initialize image processor.
        
        Args:
            max_size: Maximum image dimension
            quality: JPEG quality for saving
        """
        self.max_size = max_size
        self.quality = quality
    
    # ============== Loading ==============
    
    def load_from_path(self, path: Union[str, Path]) -> Optional[np.ndarray]:
        """Load image from file path."""
        try:
            path = Path(path)
            
            if not path.exists():
                logger.error(f"Image not found: {path}")
                return None
            
            if path.suffix.lower() not in self.SUPPORTED_FORMATS:
                logger.error(f"Unsupported format: {path.suffix}")
                return None
            
            image = cv2.imread(str(path))
            
            if image is None:
                logger.error(f"Failed to load image: {path}")
                return None
            
            return image
            
        except Exception as e:
            logger.error(f"Error loading image: {e}")
            return None
    
    def load_from_base64(self, base64_string: str) -> Optional[np.ndarray]:
        """Load image from base64 string."""
        try:
            # Remove data URL prefix if present
            if "," in base64_string:
                base64_string = base64_string.split(",")[1]
            
            # Decode base64
            image_bytes = base64.b64decode(base64_string)
            
            return self.load_from_bytes(image_bytes)
            
        except Exception as e:
            logger.error(f"Error loading base64 image: {e}")
            return None
    
    def load_from_bytes(self, image_bytes: bytes) -> Optional[np.ndarray]:
        """Load image from bytes."""
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            
            # Decode image
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                logger.error("Failed to decode image bytes")
                return None
            
            return image
            
        except Exception as e:
            logger.error(f"Error loading image from bytes: {e}")
            return None
    
    def load_from_url(self, url: str) -> Optional[np.ndarray]:
        """Load image from URL (placeholder - requires httpx)."""
        # This would use httpx to fetch the image
        # Implementation depends on async context
        logger.warning("URL loading not implemented in sync context")
        return None
    
    # ============== Saving ==============
    
    def save_to_path(
        self,
        image: np.ndarray,
        path: Union[str, Path],
        quality: Optional[int] = None
    ) -> bool:
        """Save image to file path."""
        try:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            quality = quality or self.quality
            
            if path.suffix.lower() in {".jpg", ".jpeg"}:
                cv2.imwrite(
                    str(path),
                    image,
                    [cv2.IMWRITE_JPEG_QUALITY, quality]
                )
            elif path.suffix.lower() == ".png":
                cv2.imwrite(
                    str(path),
                    image,
                    [cv2.IMWRITE_PNG_COMPRESSION, 9 - quality // 11]
                )
            else:
                cv2.imwrite(str(path), image)
            
            return True
            
        except Exception as e:
            logger.error(f"Error saving image: {e}")
            return False
    
    def to_base64(
        self,
        image: np.ndarray,
        format: str = "jpeg",
        quality: Optional[int] = None
    ) -> str:
        """Convert image to base64 string."""
        try:
            quality = quality or self.quality
            
            if format.lower() in ["jpg", "jpeg"]:
                _, buffer = cv2.imencode(
                    ".jpg",
                    image,
                    [cv2.IMWRITE_JPEG_QUALITY, quality]
                )
                mime_type = "image/jpeg"
            elif format.lower() == "png":
                _, buffer = cv2.imencode(".png", image)
                mime_type = "image/png"
            else:
                _, buffer = cv2.imencode(f".{format}", image)
                mime_type = f"image/{format}"
            
            base64_string = base64.b64encode(buffer).decode("utf-8")
            
            return f"data:{mime_type};base64,{base64_string}"
            
        except Exception as e:
            logger.error(f"Error converting to base64: {e}")
            return ""
    
    def to_bytes(
        self,
        image: np.ndarray,
        format: str = "jpeg",
        quality: Optional[int] = None
    ) -> bytes:
        """Convert image to bytes."""
        try:
            quality = quality or self.quality
            
            if format.lower() in ["jpg", "jpeg"]:
                _, buffer = cv2.imencode(
                    ".jpg",
                    image,
                    [cv2.IMWRITE_JPEG_QUALITY, quality]
                )
            else:
                _, buffer = cv2.imencode(f".{format}", image)
            
            return buffer.tobytes()
            
        except Exception as e:
            logger.error(f"Error converting to bytes: {e}")
            return b""
    
    # ============== Transformation ==============
    
    def resize(
        self,
        image: np.ndarray,
        width: Optional[int] = None,
        height: Optional[int] = None,
        max_size: Optional[int] = None,
        keep_aspect_ratio: bool = True,
        interpolation: int = cv2.INTER_AREA
    ) -> np.ndarray:
        """
        Resize image.
        
        Args:
            image: Input image
            width: Target width
            height: Target height
            max_size: Maximum dimension
            keep_aspect_ratio: Maintain aspect ratio
            interpolation: OpenCV interpolation method
            
        Returns:
            Resized image
        """
        h, w = image.shape[:2]
        
        if max_size:
            if max(h, w) <= max_size:
                return image
            
            if w > h:
                width = max_size
                height = int(h * max_size / w)
            else:
                height = max_size
                width = int(w * max_size / h)
        
        elif width and height and not keep_aspect_ratio:
            pass  # Use provided dimensions
        
        elif width and not height:
            height = int(h * width / w)
        
        elif height and not width:
            width = int(w * height / h)
        
        elif width and height and keep_aspect_ratio:
            # Fit within bounds while maintaining aspect ratio
            scale = min(width / w, height / h)
            width = int(w * scale)
            height = int(h * scale)
        
        else:
            return image
        
        return cv2.resize(image, (width, height), interpolation=interpolation)
    
    def crop(
        self,
        image: np.ndarray,
        x: int,
        y: int,
        width: int,
        height: int
    ) -> np.ndarray:
        """Crop image to specified region."""
        h, w = image.shape[:2]
        
        # Clamp coordinates
        x = max(0, min(x, w))
        y = max(0, min(y, h))
        x2 = max(0, min(x + width, w))
        y2 = max(0, min(y + height, h))
        
        return image[y:y2, x:x2]
    
    def center_crop(
        self,
        image: np.ndarray,
        width: int,
        height: int
    ) -> np.ndarray:
        """Crop image from center."""
        h, w = image.shape[:2]
        
        x = max(0, (w - width) // 2)
        y = max(0, (h - height) // 2)
        
        return self.crop(image, x, y, width, height)
    
    def pad(
        self,
        image: np.ndarray,
        target_width: int,
        target_height: int,
        color: Tuple[int, int, int] = (255, 255, 255),
        position: str = "center"
    ) -> np.ndarray:
        """Pad image to target size."""
        h, w = image.shape[:2]
        
        if w >= target_width and h >= target_height:
            return image
        
        # Calculate padding
        pad_w = max(0, target_width - w)
        pad_h = max(0, target_height - h)
        
        if position == "center":
            top = pad_h // 2
            bottom = pad_h - top
            left = pad_w // 2
            right = pad_w - left
        elif position == "top_left":
            top, left = 0, 0
            bottom, right = pad_h, pad_w
        else:  # bottom_right
            top, left = pad_h, pad_w
            bottom, right = 0, 0
        
        return cv2.copyMakeBorder(
            image,
            top, bottom, left, right,
            cv2.BORDER_CONSTANT,
            value=color
        )
    
    def rotate(
        self,
        image: np.ndarray,
        angle: float,
        center: Optional[Tuple[int, int]] = None,
        scale: float = 1.0,
        border_color: Tuple[int, int, int] = (0, 0, 0)
    ) -> np.ndarray:
        """Rotate image by angle."""
        h, w = image.shape[:2]
        
        if center is None:
            center = (w // 2, h // 2)
        
        matrix = cv2.getRotationMatrix2D(center, angle, scale)
        
        return cv2.warpAffine(
            image,
            matrix,
            (w, h),
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=border_color
        )
    
    def flip(
        self,
        image: np.ndarray,
        horizontal: bool = True,
        vertical: bool = False
    ) -> np.ndarray:
        """Flip image horizontally and/or vertically."""
        if horizontal and vertical:
            return cv2.flip(image, -1)
        elif horizontal:
            return cv2.flip(image, 1)
        elif vertical:
            return cv2.flip(image, 0)
        return image
    
    # ============== Color Processing ==============
    
    def adjust_brightness(
        self,
        image: np.ndarray,
        factor: float
    ) -> np.ndarray:
        """Adjust image brightness."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float32)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * factor, 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    def adjust_contrast(
        self,
        image: np.ndarray,
        factor: float
    ) -> np.ndarray:
        """Adjust image contrast."""
        mean = np.mean(image)
        adjusted = np.clip((image - mean) * factor + mean, 0, 255)
        return adjusted.astype(np.uint8)
    
    def adjust_saturation(
        self,
        image: np.ndarray,
        factor: float
    ) -> np.ndarray:
        """Adjust image saturation."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * factor, 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    def color_correction(
        self,
        image: np.ndarray,
        auto_levels: bool = True
    ) -> np.ndarray:
        """Apply automatic color correction."""
        if auto_levels:
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            lab[:, :, 0] = clahe.apply(lab[:, :, 0])
            return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        
        return image
    
    def get_dominant_color(
        self,
        image: np.ndarray,
        k: int = 1
    ) -> List[Tuple[int, int, int]]:
        """Get dominant color(s) from image."""
        # Resize for faster processing
        small = cv2.resize(image, (50, 50))
        pixels = small.reshape(-1, 3).astype(np.float32)
        
        # K-means clustering
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(
            pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
        )
        
        # Sort by frequency
        label_counts = np.bincount(labels.flatten())
        sorted_indices = np.argsort(-label_counts)
        
        colors = []
        for idx in sorted_indices[:k]:
            color = tuple(map(int, centers[idx]))
            colors.append(color)
        
        return colors
    
    # ============== Validation ==============
    
    def validate_image(
        self,
        image: np.ndarray,
        min_size: int = 100,
        max_size: int = 10000,
    ) -> Tuple[bool, str]:
        """
        Validate image for processing.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if image is None:
            return False, "Image is None"
        
        if len(image.shape) < 2:
            return False, "Invalid image dimensions"
        
        h, w = image.shape[:2]
        
        if w < min_size or h < min_size:
            return False, f"Image too small: {w}x{h} (min: {min_size})"
        
        if w > max_size or h > max_size:
            return False, f"Image too large: {w}x{h} (max: {max_size})"
        
        return True, ""
    
    def get_image_info(
        self,
        image: np.ndarray
    ) -> Dict[str, Any]:
        """Get image information."""
        h, w = image.shape[:2]
        channels = image.shape[2] if len(image.shape) > 2 else 1
        
        return {
            "width": w,
            "height": h,
            "channels": channels,
            "dtype": str(image.dtype),
            "size_bytes": image.nbytes,
            "aspect_ratio": round(w / h, 2),
        }


# Singleton instance
image_processor = ImageProcessor()

"""
Clothing Segmenter Module

SAM-based clothing segmentation for virtual try-on.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import cv2

try:
    import torch
    from segment_anything import SamPredictor, sam_model_registry
    SAM_AVAILABLE = True
except ImportError:
    SAM_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


@dataclass
class SegmentationMask:
    """Segmentation mask result."""
    mask: np.ndarray
    score: float
    label: str
    bounding_box: Tuple[int, int, int, int]  # x, y, width, height
    area: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "label": self.label,
            "score": self.score,
            "bounding_box": self.bounding_box,
            "area": self.area,
        }


@dataclass
class ClothingSegmentationResult:
    """Clothing segmentation result."""
    upper_body: Optional[SegmentationMask] = None
    lower_body: Optional[SegmentationMask] = None
    full_body: Optional[SegmentationMask] = None
    person_mask: Optional[np.ndarray] = None
    background_mask: Optional[np.ndarray] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {}
        if self.upper_body:
            result["upper_body"] = self.upper_body.to_dict()
        if self.lower_body:
            result["lower_body"] = self.lower_body.to_dict()
        if self.full_body:
            result["full_body"] = self.full_body.to_dict()
        return result


class ClothingSegmenter:
    """
    SAM-based clothing segmentation for virtual try-on.
    
    Uses Segment Anything Model for precise clothing region extraction.
    """
    
    def __init__(
        self,
        model_type: str = "vit_h",
        model_path: Optional[str] = None,
        device: str = "auto",
    ):
        """
        Initialize clothing segmenter.
        
        Args:
            model_type: SAM model type (vit_h, vit_l, vit_b)
            model_path: Path to model checkpoint
            device: Device to run on ("auto", "cuda", "cpu")
        """
        self.model_type = model_type
        self.model_path = model_path or settings.SAM_MODEL_PATH
        
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        self._predictor = None
        self._initialized = False
        
        if SAM_AVAILABLE:
            self._initialize()
        else:
            logger.warning("SAM not available. Clothing segmentation disabled.")
    
    def _initialize(self) -> None:
        """Initialize SAM model."""
        try:
            model_path = Path(self.model_path)
            
            if not model_path.exists():
                logger.warning(f"SAM model not found at {model_path}")
                # Use placeholder for development
                self._initialized = False
                return
            
            sam = sam_model_registry[self.model_type](checkpoint=str(model_path))
            sam.to(device=self.device)
            
            self._predictor = SamPredictor(sam)
            self._initialized = True
            
            logger.info(f"Clothing segmenter initialized on {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to initialize clothing segmenter: {e}")
            self._initialized = False
    
    def segment_clothing(
        self,
        image: np.ndarray,
        body_landmarks: Optional[Dict[str, Any]] = None,
        clothing_type: str = "all"
    ) -> Optional[ClothingSegmentationResult]:
        """
        Segment clothing regions in image.
        
        Args:
            image: Input image (BGR format)
            body_landmarks: Body pose landmarks for guidance
            clothing_type: Type to segment ("upper", "lower", "full", "all")
            
        Returns:
            ClothingSegmentationResult if successful
        """
        if not self._initialized:
            # Fallback to simple color-based segmentation
            return self._fallback_segmentation(image, body_landmarks, clothing_type)
        
        try:
            # Set image for predictor
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            self._predictor.set_image(image_rgb)
            
            result = ClothingSegmentationResult()
            
            # Get prompt points from body landmarks
            if body_landmarks:
                prompts = self._get_segmentation_prompts(
                    body_landmarks, image.shape, clothing_type
                )
            else:
                prompts = self._get_default_prompts(image.shape, clothing_type)
            
            # Segment upper body
            if clothing_type in ["upper", "all"] and "upper_body" in prompts:
                upper_mask = self._segment_region(
                    prompts["upper_body"]["points"],
                    prompts["upper_body"]["labels"]
                )
                if upper_mask is not None:
                    result.upper_body = upper_mask
            
            # Segment lower body
            if clothing_type in ["lower", "all"] and "lower_body" in prompts:
                lower_mask = self._segment_region(
                    prompts["lower_body"]["points"],
                    prompts["lower_body"]["labels"]
                )
                if lower_mask is not None:
                    result.lower_body = lower_mask
            
            # Full body (dress)
            if clothing_type in ["full", "all"] and "full_body" in prompts:
                full_mask = self._segment_region(
                    prompts["full_body"]["points"],
                    prompts["full_body"]["labels"]
                )
                if full_mask is not None:
                    result.full_body = full_mask
            
            # Person mask
            person_mask = self._segment_person(image, body_landmarks)
            result.person_mask = person_mask
            
            # Background mask (inverse of person)
            if person_mask is not None:
                result.background_mask = ~person_mask
            
            return result
            
        except Exception as e:
            logger.error(f"Clothing segmentation failed: {e}")
            return self._fallback_segmentation(image, body_landmarks, clothing_type)
    
    def _segment_region(
        self,
        points: np.ndarray,
        labels: np.ndarray
    ) -> Optional[SegmentationMask]:
        """Segment a region using point prompts."""
        try:
            masks, scores, _ = self._predictor.predict(
                point_coords=points,
                point_labels=labels,
                multimask_output=True
            )
            
            # Get best mask
            best_idx = np.argmax(scores)
            mask = masks[best_idx]
            score = scores[best_idx]
            
            # Calculate bounding box and area
            bbox = self._mask_to_bbox(mask)
            area = int(np.sum(mask))
            
            return SegmentationMask(
                mask=mask,
                score=float(score),
                label="clothing",
                bounding_box=bbox,
                area=area
            )
            
        except Exception as e:
            logger.error(f"Region segmentation failed: {e}")
            return None
    
    def _get_segmentation_prompts(
        self,
        body_landmarks: Dict[str, Any],
        image_shape: Tuple[int, ...],
        clothing_type: str
    ) -> Dict[str, Dict[str, np.ndarray]]:
        """Generate segmentation prompts from body landmarks."""
        prompts = {}
        height, width = image_shape[:2]
        
        # Extract key points
        landmarks = body_landmarks.get("landmarks", {})
        
        # Upper body prompts
        if clothing_type in ["upper", "all"]:
            upper_points = []
            upper_labels = []
            
            # Chest area (positive point)
            if "LEFT_SHOULDER" in landmarks and "RIGHT_SHOULDER" in landmarks:
                left = landmarks["LEFT_SHOULDER"]
                right = landmarks["RIGHT_SHOULDER"]
                chest_x = (left.get("x", 0) + right.get("x", 0)) / 2
                chest_y = (left.get("y", 0) + right.get("y", 0)) / 2 + 50
                upper_points.append([chest_x, chest_y])
                upper_labels.append(1)
            
            # Negative points (head, hands)
            if "NOSE" in landmarks:
                nose = landmarks["NOSE"]
                upper_points.append([nose.get("x", 0), nose.get("y", 0)])
                upper_labels.append(0)
            
            if upper_points:
                prompts["upper_body"] = {
                    "points": np.array(upper_points),
                    "labels": np.array(upper_labels)
                }
        
        # Lower body prompts
        if clothing_type in ["lower", "all"]:
            lower_points = []
            lower_labels = []
            
            # Hip/thigh area
            if "LEFT_HIP" in landmarks and "RIGHT_HIP" in landmarks:
                left = landmarks["LEFT_HIP"]
                right = landmarks["RIGHT_HIP"]
                hip_x = (left.get("x", 0) + right.get("x", 0)) / 2
                hip_y = (left.get("y", 0) + right.get("y", 0)) / 2 + 50
                lower_points.append([hip_x, hip_y])
                lower_labels.append(1)
            
            if lower_points:
                prompts["lower_body"] = {
                    "points": np.array(lower_points),
                    "labels": np.array(lower_labels)
                }
        
        # Full body prompts
        if clothing_type in ["full", "all"]:
            full_points = []
            full_labels = []
            
            # Multiple torso points
            if "LEFT_SHOULDER" in landmarks and "LEFT_HIP" in landmarks:
                shoulder = landmarks["LEFT_SHOULDER"]
                hip = landmarks["LEFT_HIP"]
                
                # Mid-torso
                mid_x = (shoulder.get("x", 0) + hip.get("x", 0)) / 2
                mid_y = (shoulder.get("y", 0) + hip.get("y", 0)) / 2
                full_points.append([mid_x, mid_y])
                full_labels.append(1)
            
            if full_points:
                prompts["full_body"] = {
                    "points": np.array(full_points),
                    "labels": np.array(full_labels)
                }
        
        return prompts
    
    def _get_default_prompts(
        self,
        image_shape: Tuple[int, ...],
        clothing_type: str
    ) -> Dict[str, Dict[str, np.ndarray]]:
        """Get default prompts when no landmarks available."""
        height, width = image_shape[:2]
        prompts = {}
        
        # Default center-based prompts
        center_x = width // 2
        
        if clothing_type in ["upper", "all"]:
            prompts["upper_body"] = {
                "points": np.array([[center_x, height * 0.35]]),
                "labels": np.array([1])
            }
        
        if clothing_type in ["lower", "all"]:
            prompts["lower_body"] = {
                "points": np.array([[center_x, height * 0.65]]),
                "labels": np.array([1])
            }
        
        if clothing_type in ["full", "all"]:
            prompts["full_body"] = {
                "points": np.array([[center_x, height * 0.5]]),
                "labels": np.array([1])
            }
        
        return prompts
    
    def _segment_person(
        self,
        image: np.ndarray,
        body_landmarks: Optional[Dict[str, Any]] = None
    ) -> Optional[np.ndarray]:
        """Segment the full person."""
        try:
            height, width = image.shape[:2]
            
            # Use center point for person segmentation
            points = np.array([[width // 2, height // 2]])
            labels = np.array([1])
            
            masks, scores, _ = self._predictor.predict(
                point_coords=points,
                point_labels=labels,
                multimask_output=True
            )
            
            # Get largest mask (likely the full person)
            areas = [np.sum(m) for m in masks]
            best_idx = np.argmax(areas)
            
            return masks[best_idx]
            
        except Exception as e:
            logger.error(f"Person segmentation failed: {e}")
            return None
    
    def _mask_to_bbox(self, mask: np.ndarray) -> Tuple[int, int, int, int]:
        """Convert mask to bounding box."""
        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        
        if not np.any(rows) or not np.any(cols):
            return (0, 0, 0, 0)
        
        y_min, y_max = np.where(rows)[0][[0, -1]]
        x_min, x_max = np.where(cols)[0][[0, -1]]
        
        return (int(x_min), int(y_min), int(x_max - x_min), int(y_max - y_min))
    
    def _fallback_segmentation(
        self,
        image: np.ndarray,
        body_landmarks: Optional[Dict[str, Any]],
        clothing_type: str
    ) -> ClothingSegmentationResult:
        """Fallback segmentation using GrabCut."""
        result = ClothingSegmentationResult()
        
        try:
            height, width = image.shape[:2]
            
            # Simple rectangular mask based on image proportions
            mask = np.zeros((height, width), dtype=np.uint8)
            
            if clothing_type in ["upper", "all"]:
                # Upper body region
                x1, y1 = int(width * 0.2), int(height * 0.1)
                x2, y2 = int(width * 0.8), int(height * 0.5)
                mask[y1:y2, x1:x2] = 255
                
                result.upper_body = SegmentationMask(
                    mask=mask > 0,
                    score=0.5,
                    label="upper_body",
                    bounding_box=(x1, y1, x2 - x1, y2 - y1),
                    area=int(np.sum(mask > 0))
                )
            
            if clothing_type in ["lower", "all"]:
                # Lower body region
                mask_lower = np.zeros((height, width), dtype=np.uint8)
                x1, y1 = int(width * 0.2), int(height * 0.45)
                x2, y2 = int(width * 0.8), int(height * 0.9)
                mask_lower[y1:y2, x1:x2] = 255
                
                result.lower_body = SegmentationMask(
                    mask=mask_lower > 0,
                    score=0.5,
                    label="lower_body",
                    bounding_box=(x1, y1, x2 - x1, y2 - y1),
                    area=int(np.sum(mask_lower > 0))
                )
            
        except Exception as e:
            logger.error(f"Fallback segmentation failed: {e}")
        
        return result
    
    def refine_mask(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        iterations: int = 3
    ) -> np.ndarray:
        """Refine mask edges using morphological operations."""
        # Close small holes
        kernel = np.ones((5, 5), np.uint8)
        refined = cv2.morphologyEx(
            mask.astype(np.uint8),
            cv2.MORPH_CLOSE,
            kernel,
            iterations=iterations
        )
        
        # Smooth edges
        refined = cv2.GaussianBlur(refined, (3, 3), 0)
        
        return refined > 127
    
    def extract_clothing(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        with_alpha: bool = True
    ) -> np.ndarray:
        """Extract clothing region from image using mask."""
        if with_alpha:
            # Create RGBA image
            if len(image.shape) == 3:
                rgba = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
            else:
                rgba = cv2.cvtColor(image, cv2.COLOR_GRAY2BGRA)
            
            rgba[:, :, 3] = (mask * 255).astype(np.uint8)
            return rgba
        else:
            # Apply mask directly
            result = image.copy()
            result[~mask] = 0
            return result
    
    def close(self) -> None:
        """Release resources."""
        self._predictor = None
        self._initialized = False
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

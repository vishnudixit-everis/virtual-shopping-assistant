"""
Virtual Try-On Engine

Core engine for virtual clothing try-on using pose estimation,
segmentation, and image warping.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from pathlib import Path
import uuid
import cv2

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings
from app.ml.vision import BodyDetector, ClothingSegmenter, ImageProcessor
from app.ml.tryon.warping import GarmentWarper
from app.ml.tryon.blending import ImageBlender

logger = get_logger(__name__)


@dataclass
class TryOnInput:
    """Input for virtual try-on."""
    person_image: np.ndarray
    garment_image: np.ndarray
    garment_mask: Optional[np.ndarray] = None
    clothing_type: str = "upper_body"  # upper_body, lower_body, full_body
    selected_size: Optional[str] = None


@dataclass
class TryOnOutput:
    """Output from virtual try-on."""
    result_image: np.ndarray
    confidence_score: float
    fit_score: float
    alignment_score: float
    size_recommendation: Optional[str] = None
    processing_time_ms: int = 0
    debug_images: Optional[Dict[str, np.ndarray]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "confidence_score": self.confidence_score,
            "fit_score": self.fit_score,
            "alignment_score": self.alignment_score,
            "size_recommendation": self.size_recommendation,
            "processing_time_ms": self.processing_time_ms,
        }


class VirtualTryOnEngine:
    """
    Virtual Try-On Engine.
    
    Processes person images and garment images to create realistic
    virtual try-on visualizations.
    """
    
    def __init__(
        self,
        use_gpu: bool = True,
        max_resolution: int = 1024,
        debug_mode: bool = False,
    ):
        """
        Initialize try-on engine.
        
        Args:
            use_gpu: Use GPU acceleration
            max_resolution: Maximum image resolution
            debug_mode: Enable debug output images
        """
        self.use_gpu = use_gpu and TORCH_AVAILABLE and torch.cuda.is_available()
        self.max_resolution = max_resolution
        self.debug_mode = debug_mode
        
        self.device = "cuda" if self.use_gpu else "cpu"
        
        # Initialize components
        self._body_detector: Optional[BodyDetector] = None
        self._segmenter: Optional[ClothingSegmenter] = None
        self._warper: Optional[GarmentWarper] = None
        self._blender: Optional[ImageBlender] = None
        self._image_processor = ImageProcessor(max_size=max_resolution)
        
        self._initialized = False
        self._initialize()
    
    def _initialize(self) -> None:
        """Initialize all components."""
        try:
            logger.info("Initializing Virtual Try-On Engine...")
            
            # Body detector
            self._body_detector = BodyDetector(
                model_complexity=1,
                enable_segmentation=True
            )
            
            # Clothing segmenter
            self._segmenter = ClothingSegmenter(device=self.device)
            
            # Garment warper
            self._warper = GarmentWarper()
            
            # Image blender
            self._blender = ImageBlender()
            
            self._initialized = True
            logger.info(f"Try-On Engine initialized on {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Try-On Engine: {e}")
            self._initialized = False
    
    def try_on(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray,
        garment_mask: Optional[np.ndarray] = None,
        clothing_type: str = "upper_body"
    ) -> Optional[TryOnOutput]:
        """
        Perform virtual try-on.
        
        Args:
            person_image: Image of person (BGR)
            garment_image: Image of garment (BGR)
            garment_mask: Optional garment mask
            clothing_type: Type of clothing
            
        Returns:
            TryOnOutput with result image and scores
        """
        import time
        start_time = time.time()
        
        debug_images = {} if self.debug_mode else None
        
        try:
            # Validate inputs
            valid, error = self._validate_inputs(person_image, garment_image)
            if not valid:
                logger.error(f"Invalid inputs: {error}")
                return None
            
            # Resize images
            person_resized = self._image_processor.resize(
                person_image, max_size=self.max_resolution
            )
            garment_resized = self._image_processor.resize(
                garment_image, max_size=self.max_resolution
            )
            
            if debug_images is not None:
                debug_images["person_resized"] = person_resized.copy()
                debug_images["garment_resized"] = garment_resized.copy()
            
            # Step 1: Detect body pose
            body_result = self._body_detector.detect(person_resized)
            if body_result is None:
                logger.warning("No body detected in person image")
                return self._fallback_tryon(
                    person_resized, garment_resized, clothing_type
                )
            
            if debug_images is not None:
                debug_images["pose_landmarks"] = self._body_detector.draw_landmarks(
                    person_resized, body_result
                )
            
            # Step 2: Segment clothing regions
            segmentation = self._segmenter.segment_clothing(
                person_resized,
                body_result.to_dict(),
                clothing_type
            )
            
            if debug_images is not None and segmentation:
                if segmentation.upper_body:
                    mask_viz = (segmentation.upper_body.mask * 255).astype(np.uint8)
                    debug_images["upper_body_mask"] = cv2.cvtColor(
                        mask_viz, cv2.COLOR_GRAY2BGR
                    )
            
            # Step 3: Get garment mask
            if garment_mask is None:
                garment_mask = self._extract_garment_mask(garment_resized)
            
            if debug_images is not None:
                debug_images["garment_mask"] = cv2.cvtColor(
                    (garment_mask * 255).astype(np.uint8),
                    cv2.COLOR_GRAY2BGR
                )
            
            # Step 4: Warp garment to person pose
            warped_garment, warped_mask = self._warper.warp_to_body(
                garment_resized,
                garment_mask,
                body_result,
                clothing_type
            )
            
            if debug_images is not None:
                debug_images["warped_garment"] = warped_garment.copy()
            
            # Step 5: Get target region mask
            if clothing_type == "upper_body" and segmentation.upper_body:
                target_mask = segmentation.upper_body.mask
            elif clothing_type == "lower_body" and segmentation.lower_body:
                target_mask = segmentation.lower_body.mask
            elif clothing_type == "full_body" and segmentation.full_body:
                target_mask = segmentation.full_body.mask
            else:
                # Fallback to warped mask
                target_mask = warped_mask
            
            # Step 6: Blend garment onto person
            result_image = self._blender.blend(
                person_resized,
                warped_garment,
                warped_mask,
                target_mask
            )
            
            if debug_images is not None:
                debug_images["final_result"] = result_image.copy()
            
            # Calculate scores
            confidence_score = self._calculate_confidence(
                body_result, segmentation
            )
            fit_score = self._calculate_fit_score(
                body_result, warped_garment, clothing_type
            )
            alignment_score = self._calculate_alignment_score(
                body_result, warped_mask
            )
            
            # Size recommendation
            size_rec = self._recommend_size(body_result, clothing_type)
            
            # Processing time
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            return TryOnOutput(
                result_image=result_image,
                confidence_score=confidence_score,
                fit_score=fit_score,
                alignment_score=alignment_score,
                size_recommendation=size_rec,
                processing_time_ms=processing_time_ms,
                debug_images=debug_images
            )
            
        except Exception as e:
            logger.error(f"Try-on failed: {e}")
            return None
    
    def process_batch(
        self,
        person_image: np.ndarray,
        garments: List[Tuple[np.ndarray, str]],  # (garment_image, clothing_type)
    ) -> List[Optional[TryOnOutput]]:
        """
        Process multiple garments for same person.
        
        Args:
            person_image: Person image
            garments: List of (garment_image, clothing_type) tuples
            
        Returns:
            List of TryOnOutput results
        """
        results = []
        
        # Detect body once
        person_resized = self._image_processor.resize(
            person_image, max_size=self.max_resolution
        )
        body_result = self._body_detector.detect(person_resized)
        
        for garment_image, clothing_type in garments:
            try:
                result = self.try_on(
                    person_image,
                    garment_image,
                    clothing_type=clothing_type
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Batch try-on failed for garment: {e}")
                results.append(None)
        
        return results
    
    def _validate_inputs(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray
    ) -> Tuple[bool, str]:
        """Validate input images."""
        person_valid, person_error = self._image_processor.validate_image(
            person_image, min_size=200
        )
        if not person_valid:
            return False, f"Person image: {person_error}"
        
        garment_valid, garment_error = self._image_processor.validate_image(
            garment_image, min_size=100
        )
        if not garment_valid:
            return False, f"Garment image: {garment_error}"
        
        return True, ""
    
    def _extract_garment_mask(
        self,
        garment_image: np.ndarray
    ) -> np.ndarray:
        """Extract mask from garment image."""
        # Simple background removal using color thresholding
        # For production, use proper segmentation
        
        # Convert to HSV
        hsv = cv2.cvtColor(garment_image, cv2.COLOR_BGR2HSV)
        
        # Detect white/light background
        lower_white = np.array([0, 0, 200])
        upper_white = np.array([180, 30, 255])
        white_mask = cv2.inRange(hsv, lower_white, upper_white)
        
        # Invert to get foreground
        mask = cv2.bitwise_not(white_mask)
        
        # Clean up mask
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        return mask > 127
    
    def _fallback_tryon(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray,
        clothing_type: str
    ) -> TryOnOutput:
        """Simple fallback try-on without body detection."""
        h, w = person_image.shape[:2]
        
        # Resize garment to fit
        garment_resized = self._image_processor.resize(
            garment_image,
            width=int(w * 0.5),
            height=int(h * 0.4)
        )
        
        # Get garment mask
        garment_mask = self._extract_garment_mask(garment_resized)
        
        # Position based on clothing type
        if clothing_type == "upper_body":
            y_offset = int(h * 0.2)
        elif clothing_type == "lower_body":
            y_offset = int(h * 0.45)
        else:
            y_offset = int(h * 0.15)
        
        x_offset = (w - garment_resized.shape[1]) // 2
        
        # Simple overlay
        result = person_image.copy()
        gh, gw = garment_resized.shape[:2]
        
        # Ensure we don't go out of bounds
        y_end = min(y_offset + gh, h)
        x_end = min(x_offset + gw, w)
        
        mask_region = garment_mask[:y_end - y_offset, :x_end - x_offset]
        
        result[y_offset:y_end, x_offset:x_end][mask_region] = \
            garment_resized[:y_end - y_offset, :x_end - x_offset][mask_region]
        
        return TryOnOutput(
            result_image=result,
            confidence_score=0.3,
            fit_score=0.3,
            alignment_score=0.3,
            size_recommendation=None,
            processing_time_ms=0
        )
    
    def _calculate_confidence(
        self,
        body_result: Any,
        segmentation: Any
    ) -> float:
        """Calculate overall confidence score."""
        score = 0.0
        
        # Body detection confidence
        if body_result:
            score += body_result.confidence * 0.4
        
        # Segmentation confidence
        if segmentation:
            if segmentation.upper_body:
                score += segmentation.upper_body.score * 0.3
            elif segmentation.lower_body:
                score += segmentation.lower_body.score * 0.3
            else:
                score += 0.15  # Partial credit
        
        # Base score for successful processing
        score += 0.3
        
        return min(score, 1.0)
    
    def _calculate_fit_score(
        self,
        body_result: Any,
        warped_garment: np.ndarray,
        clothing_type: str
    ) -> float:
        """Calculate garment fit score."""
        # Simplified fit scoring
        # In production, this would analyze body proportions vs garment size
        
        if body_result is None:
            return 0.5
        
        # Check if warped garment has reasonable proportions
        gh, gw = warped_garment.shape[:2]
        aspect_ratio = gw / gh if gh > 0 else 0
        
        if clothing_type == "upper_body":
            # Upper body should be wider than tall
            if 0.8 < aspect_ratio < 2.0:
                return 0.8
        elif clothing_type == "lower_body":
            # Pants should be taller than wide
            if 0.3 < aspect_ratio < 0.8:
                return 0.8
        
        return 0.6
    
    def _calculate_alignment_score(
        self,
        body_result: Any,
        warped_mask: np.ndarray
    ) -> float:
        """Calculate alignment score between body and garment."""
        if body_result is None:
            return 0.5
        
        # Check if mask aligns with body bounding box
        bbox = body_result.bounding_box
        if bbox is None:
            return 0.5
        
        x, y, w, h = bbox
        mask_area = np.sum(warped_mask)
        body_area = w * h
        
        if body_area == 0:
            return 0.5
        
        overlap_ratio = min(mask_area / body_area, 1.0)
        
        # Good alignment if garment covers 30-70% of body area
        if 0.3 <= overlap_ratio <= 0.7:
            return 0.85
        elif 0.2 <= overlap_ratio <= 0.8:
            return 0.7
        
        return 0.5
    
    def _recommend_size(
        self,
        body_result: Any,
        clothing_type: str
    ) -> Optional[str]:
        """Recommend size based on body measurements."""
        if body_result is None:
            return None
        
        measurements = self._body_detector.get_body_measurements(body_result)
        
        # Simplified size recommendation
        shoulder_width = measurements.get("shoulder_width_px", 0)
        
        # These thresholds would be calibrated with real data
        if shoulder_width > 200:
            return "L"
        elif shoulder_width > 150:
            return "M"
        else:
            return "S"
    
    def close(self) -> None:
        """Release resources."""
        if self._body_detector:
            self._body_detector.close()
        if self._segmenter:
            self._segmenter.close()
        
        self._initialized = False
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Singleton instance
_tryon_engine: Optional[VirtualTryOnEngine] = None


def get_tryon_engine() -> VirtualTryOnEngine:
    """Get shared try-on engine instance."""
    global _tryon_engine
    if _tryon_engine is None:
        _tryon_engine = VirtualTryOnEngine(
            use_gpu=settings.TRYON_USE_GPU,
            max_resolution=settings.TRYON_MAX_RESOLUTION,
            debug_mode=settings.DEBUG
        )
    return _tryon_engine

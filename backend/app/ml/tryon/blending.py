"""
Image Blending Module

Seamless blending for virtual try-on compositing.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import cv2

from app.core.logging import get_logger

logger = get_logger(__name__)


class ImageBlender:
    """
    Image blending for virtual try-on.
    
    Combines person and garment images with seamless blending.
    """
    
    def __init__(
        self,
        blend_mode: str = "seamless",
        feather_amount: int = 20,
    ):
        """
        Initialize image blender.
        
        Args:
            blend_mode: Blending mode (seamless, alpha, poisson)
            feather_amount: Edge feathering amount in pixels
        """
        self.blend_mode = blend_mode
        self.feather_amount = feather_amount
    
    def blend(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        target_mask: Optional[np.ndarray] = None,
        position: Optional[Tuple[int, int]] = None
    ) -> np.ndarray:
        """
        Blend garment onto person image.
        
        Args:
            person_image: Background person image (BGR)
            garment_image: Foreground garment image (BGR)
            garment_mask: Mask for garment
            target_mask: Target region on person
            position: Optional (x, y) position for garment
            
        Returns:
            Blended result image
        """
        try:
            # Ensure images are same size or handle positioning
            person_h, person_w = person_image.shape[:2]
            garment_h, garment_w = garment_image.shape[:2]
            
            # Resize garment to match person if needed
            if garment_h > person_h or garment_w > person_w:
                scale = min(person_h / garment_h, person_w / garment_w)
                new_w = int(garment_w * scale)
                new_h = int(garment_h * scale)
                garment_image = cv2.resize(garment_image, (new_w, new_h))
                
                mask_uint8 = (garment_mask * 255).astype(np.uint8)
                garment_mask = cv2.resize(mask_uint8, (new_w, new_h)) > 127
                
                garment_h, garment_w = garment_image.shape[:2]
            
            # Determine position
            if position is None:
                # Center the garment
                x = (person_w - garment_w) // 2
                y = (person_h - garment_h) // 4  # Usually upper body
            else:
                x, y = position
            
            # Ensure bounds
            x = max(0, min(x, person_w - 1))
            y = max(0, min(y, person_h - 1))
            
            # Calculate overlap region
            x_end = min(x + garment_w, person_w)
            y_end = min(y + garment_h, person_h)
            
            garment_x_end = x_end - x
            garment_y_end = y_end - y
            
            # Apply blending based on mode
            if self.blend_mode == "seamless":
                result = self._seamless_blend(
                    person_image, garment_image,
                    garment_mask, target_mask,
                    x, y, garment_x_end, garment_y_end
                )
            elif self.blend_mode == "poisson":
                result = self._poisson_blend(
                    person_image, garment_image,
                    garment_mask,
                    x, y, garment_x_end, garment_y_end
                )
            else:  # alpha
                result = self._alpha_blend(
                    person_image, garment_image,
                    garment_mask,
                    x, y, garment_x_end, garment_y_end
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Image blending failed: {e}")
            return person_image.copy()
    
    def _seamless_blend(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        target_mask: Optional[np.ndarray],
        x: int, y: int,
        garment_x_end: int, garment_y_end: int
    ) -> np.ndarray:
        """Seamless blending with edge feathering."""
        result = person_image.copy()
        
        # Get the region of interest
        garment_roi = garment_image[:garment_y_end, :garment_x_end]
        mask_roi = garment_mask[:garment_y_end, :garment_x_end]
        
        # Create feathered mask
        mask_float = mask_roi.astype(np.float32)
        
        # Apply Gaussian blur to feather edges
        if self.feather_amount > 0:
            feather = self.feather_amount
            mask_float = cv2.GaussianBlur(
                mask_float, (feather * 2 + 1, feather * 2 + 1), 0
            )
        
        # Expand mask to 3 channels
        mask_3ch = np.stack([mask_float] * 3, axis=-1)
        
        # Extract person region
        person_roi = result[y:y + garment_y_end, x:x + garment_x_end]
        
        # Blend using weighted average
        blended_roi = (
            garment_roi.astype(np.float32) * mask_3ch +
            person_roi.astype(np.float32) * (1 - mask_3ch)
        ).astype(np.uint8)
        
        # Apply color correction
        blended_roi = self._color_match(blended_roi, person_roi, mask_3ch)
        
        # Place back
        result[y:y + garment_y_end, x:x + garment_x_end] = blended_roi
        
        return result
    
    def _poisson_blend(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        x: int, y: int,
        garment_x_end: int, garment_y_end: int
    ) -> np.ndarray:
        """Poisson image editing for seamless cloning."""
        result = person_image.copy()
        
        garment_roi = garment_image[:garment_y_end, :garment_x_end]
        mask_roi = garment_mask[:garment_y_end, :garment_x_end]
        
        # Convert mask to uint8
        mask_uint8 = (mask_roi * 255).astype(np.uint8)
        
        # Find center of mask
        moments = cv2.moments(mask_uint8)
        if moments["m00"] == 0:
            return self._seamless_blend(
                person_image, garment_image, garment_mask,
                None, x, y, garment_x_end, garment_y_end
            )
        
        center_x = int(moments["m10"] / moments["m00"]) + x
        center_y = int(moments["m01"] / moments["m00"]) + y
        
        try:
            # Seamless clone using Poisson blending
            result = cv2.seamlessClone(
                garment_roi, result, mask_uint8,
                (center_x, center_y),
                cv2.NORMAL_CLONE
            )
        except cv2.error as e:
            logger.warning(f"Poisson blend failed, falling back: {e}")
            return self._seamless_blend(
                person_image, garment_image, garment_mask,
                None, x, y, garment_x_end, garment_y_end
            )
        
        return result
    
    def _alpha_blend(
        self,
        person_image: np.ndarray,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        x: int, y: int,
        garment_x_end: int, garment_y_end: int
    ) -> np.ndarray:
        """Simple alpha blending."""
        result = person_image.copy()
        
        garment_roi = garment_image[:garment_y_end, :garment_x_end]
        mask_roi = garment_mask[:garment_y_end, :garment_x_end]
        
        # Direct mask application
        mask_3ch = np.stack([mask_roi] * 3, axis=-1)
        
        result[y:y + garment_y_end, x:x + garment_x_end][mask_3ch] = \
            garment_roi[mask_roi]
        
        return result
    
    def _color_match(
        self,
        source: np.ndarray,
        target: np.ndarray,
        mask: np.ndarray
    ) -> np.ndarray:
        """Match colors between source and target."""
        try:
            # Convert to LAB color space
            source_lab = cv2.cvtColor(source, cv2.COLOR_BGR2LAB).astype(np.float32)
            target_lab = cv2.cvtColor(target, cv2.COLOR_BGR2LAB).astype(np.float32)
            
            # Get masked mean and std
            mask_bool = mask[:, :, 0] > 0.5
            
            if np.sum(mask_bool) < 100:
                return source
            
            # Match L channel statistics for lighting
            source_l_mean = np.mean(source_lab[:, :, 0][mask_bool])
            target_l_mean = np.mean(target_lab[:, :, 0][~mask_bool])
            
            # Adjust L channel
            l_adjustment = target_l_mean - source_l_mean
            source_lab[:, :, 0] = np.clip(
                source_lab[:, :, 0] + l_adjustment * 0.3,
                0, 255
            )
            
            # Convert back
            result = cv2.cvtColor(
                source_lab.astype(np.uint8),
                cv2.COLOR_LAB2BGR
            )
            
            return result
            
        except Exception as e:
            logger.warning(f"Color matching failed: {e}")
            return source
    
    def blend_shadows(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        shadow_intensity: float = 0.3,
        shadow_offset: Tuple[int, int] = (5, 5)
    ) -> np.ndarray:
        """Add shadow effect for realism."""
        h, w = image.shape[:2]
        
        # Create shadow mask
        shadow_mask = np.zeros((h, w), dtype=np.float32)
        
        # Offset the garment mask
        ox, oy = shadow_offset
        
        mask_uint8 = (mask * 255).astype(np.uint8)
        
        # Shift mask for shadow
        M = np.float32([[1, 0, ox], [0, 1, oy]])
        shifted_mask = cv2.warpAffine(mask_uint8, M, (w, h))
        
        # Blur for soft shadow
        shadow_mask = cv2.GaussianBlur(shifted_mask, (21, 21), 0) / 255.0
        
        # Remove where garment is (shadow should be under garment)
        shadow_mask[mask] = 0
        
        # Apply shadow
        shadow_3ch = np.stack([shadow_mask] * 3, axis=-1)
        result = image.astype(np.float32)
        result = result * (1 - shadow_3ch * shadow_intensity)
        
        return result.clip(0, 255).astype(np.uint8)

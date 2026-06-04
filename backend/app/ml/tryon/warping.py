"""
Garment Warping Module

Affine and perspective warping for garment transformation.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import cv2

from app.core.logging import get_logger

logger = get_logger(__name__)


class GarmentWarper:
    """
    Garment warping for virtual try-on.
    
    Transforms garment images to match body pose and proportions.
    """
    
    def __init__(self):
        """Initialize garment warper."""
        pass
    
    def warp_to_body(
        self,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        body_result: Any,
        clothing_type: str = "upper_body"
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Warp garment to match body pose.
        
        Args:
            garment_image: Input garment image (BGR)
            garment_mask: Garment mask
            body_result: Body detection result
            clothing_type: Type of clothing
            
        Returns:
            Tuple of (warped_garment, warped_mask)
        """
        try:
            # Get body landmarks
            landmarks = body_result.landmarks if body_result else {}
            
            # Get target keypoints based on clothing type
            target_points = self._get_target_keypoints(
                landmarks, clothing_type, garment_image.shape[:2]
            )
            
            # Get source keypoints from garment
            source_points = self._get_garment_keypoints(
                garment_image, garment_mask, clothing_type
            )
            
            if len(source_points) < 3 or len(target_points) < 3:
                # Fallback to simple resize
                return self._simple_transform(
                    garment_image, garment_mask, body_result, clothing_type
                )
            
            # Compute transformation
            warped_garment, warped_mask = self._apply_warp(
                garment_image, garment_mask,
                source_points, target_points,
                body_result
            )
            
            return warped_garment, warped_mask
            
        except Exception as e:
            logger.error(f"Garment warping failed: {e}")
            return self._simple_transform(
                garment_image, garment_mask, body_result, clothing_type
            )
    
    def _get_target_keypoints(
        self,
        landmarks: Dict[str, Any],
        clothing_type: str,
        image_shape: Tuple[int, int]
    ) -> np.ndarray:
        """Get target keypoints from body landmarks."""
        points = []
        h, w = image_shape
        
        if clothing_type == "upper_body":
            # Shoulder points
            if "LEFT_SHOULDER" in landmarks:
                lm = landmarks["LEFT_SHOULDER"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.3, h * 0.1])
            
            if "RIGHT_SHOULDER" in landmarks:
                lm = landmarks["RIGHT_SHOULDER"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.7, h * 0.1])
            
            # Hip points
            if "LEFT_HIP" in landmarks:
                lm = landmarks["LEFT_HIP"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.35, h * 0.5])
            
            if "RIGHT_HIP" in landmarks:
                lm = landmarks["RIGHT_HIP"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.65, h * 0.5])
        
        elif clothing_type == "lower_body":
            # Hip points
            if "LEFT_HIP" in landmarks:
                lm = landmarks["LEFT_HIP"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.35, h * 0.4])
            
            if "RIGHT_HIP" in landmarks:
                lm = landmarks["RIGHT_HIP"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.65, h * 0.4])
            
            # Ankle points
            if "LEFT_ANKLE" in landmarks:
                lm = landmarks["LEFT_ANKLE"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.35, h * 0.9])
            
            if "RIGHT_ANKLE" in landmarks:
                lm = landmarks["RIGHT_ANKLE"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.65, h * 0.9])
        
        else:  # full_body
            # Combine upper and lower
            if "LEFT_SHOULDER" in landmarks:
                lm = landmarks["LEFT_SHOULDER"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.3, h * 0.1])
            
            if "RIGHT_SHOULDER" in landmarks:
                lm = landmarks["RIGHT_SHOULDER"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.7, h * 0.1])
            
            if "LEFT_ANKLE" in landmarks:
                lm = landmarks["LEFT_ANKLE"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.35, h * 0.9])
            
            if "RIGHT_ANKLE" in landmarks:
                lm = landmarks["RIGHT_ANKLE"]
                points.append([lm.x, lm.y])
            else:
                points.append([w * 0.65, h * 0.9])
        
        return np.array(points, dtype=np.float32)
    
    def _get_garment_keypoints(
        self,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        clothing_type: str
    ) -> np.ndarray:
        """Get source keypoints from garment."""
        h, w = garment_image.shape[:2]
        
        # Find garment bounding box from mask
        if garment_mask is not None and np.any(garment_mask):
            rows = np.any(garment_mask, axis=1)
            cols = np.any(garment_mask, axis=0)
            
            y_min, y_max = np.where(rows)[0][[0, -1]]
            x_min, x_max = np.where(cols)[0][[0, -1]]
        else:
            x_min, y_min = 0, 0
            x_max, y_max = w - 1, h - 1
        
        # Define keypoints based on garment bounds
        if clothing_type == "upper_body":
            points = [
                [x_min, y_min],      # Top-left (left shoulder)
                [x_max, y_min],      # Top-right (right shoulder)
                [x_min, y_max],      # Bottom-left (left hip)
                [x_max, y_max],      # Bottom-right (right hip)
            ]
        elif clothing_type == "lower_body":
            points = [
                [x_min, y_min],      # Top-left (left hip)
                [x_max, y_min],      # Top-right (right hip)
                [x_min, y_max],      # Bottom-left (left ankle)
                [x_max, y_max],      # Bottom-right (right ankle)
            ]
        else:  # full_body
            points = [
                [x_min, y_min],      # Top-left
                [x_max, y_min],      # Top-right
                [x_min, y_max],      # Bottom-left
                [x_max, y_max],      # Bottom-right
            ]
        
        return np.array(points, dtype=np.float32)
    
    def _apply_warp(
        self,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        source_points: np.ndarray,
        target_points: np.ndarray,
        body_result: Any
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Apply perspective warp transformation."""
        # Get output size from body bounding box
        if body_result and body_result.bounding_box:
            x, y, w, h = body_result.bounding_box
            output_size = (w * 2, h * 2)  # Some padding
        else:
            h, w = garment_image.shape[:2]
            output_size = (w, h)
        
        output_w, output_h = int(output_size[0]), int(output_size[1])
        
        # Compute perspective transform
        if len(source_points) == 4 and len(target_points) == 4:
            # Perspective transform for 4 points
            M = cv2.getPerspectiveTransform(source_points, target_points)
            
            warped_garment = cv2.warpPerspective(
                garment_image, M, (output_w, output_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0)
            )
            
            mask_uint8 = (garment_mask * 255).astype(np.uint8)
            warped_mask = cv2.warpPerspective(
                mask_uint8, M, (output_w, output_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0
            )
            warped_mask = warped_mask > 127
            
        else:
            # Affine transform for 3 points
            M = cv2.getAffineTransform(
                source_points[:3],
                target_points[:3]
            )
            
            warped_garment = cv2.warpAffine(
                garment_image, M, (output_w, output_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0)
            )
            
            mask_uint8 = (garment_mask * 255).astype(np.uint8)
            warped_mask = cv2.warpAffine(
                mask_uint8, M, (output_w, output_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0
            )
            warped_mask = warped_mask > 127
        
        return warped_garment, warped_mask
    
    def _simple_transform(
        self,
        garment_image: np.ndarray,
        garment_mask: np.ndarray,
        body_result: Any,
        clothing_type: str
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Simple resize-based transformation fallback."""
        if body_result and body_result.bounding_box:
            x, y, w, h = body_result.bounding_box
            
            if clothing_type == "upper_body":
                target_h = int(h * 0.5)
            elif clothing_type == "lower_body":
                target_h = int(h * 0.5)
            else:
                target_h = int(h * 0.8)
            
            target_w = w
        else:
            gh, gw = garment_image.shape[:2]
            target_w, target_h = gw, gh
        
        # Resize garment
        warped_garment = cv2.resize(
            garment_image,
            (target_w, target_h),
            interpolation=cv2.INTER_LINEAR
        )
        
        # Resize mask
        mask_uint8 = (garment_mask * 255).astype(np.uint8)
        warped_mask = cv2.resize(
            mask_uint8,
            (target_w, target_h),
            interpolation=cv2.INTER_LINEAR
        )
        warped_mask = warped_mask > 127
        
        return warped_garment, warped_mask
    
    def thin_plate_spline_warp(
        self,
        garment_image: np.ndarray,
        source_points: np.ndarray,
        target_points: np.ndarray,
        output_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        Apply thin plate spline warping for smooth deformation.
        
        This is more advanced warping for realistic cloth simulation.
        """
        # TPS implementation would go here
        # For now, fall back to perspective warp
        logger.warning("TPS warping not fully implemented, using perspective")
        
        M = cv2.getPerspectiveTransform(source_points[:4], target_points[:4])
        
        return cv2.warpPerspective(
            garment_image, M, output_size,
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0)
        )

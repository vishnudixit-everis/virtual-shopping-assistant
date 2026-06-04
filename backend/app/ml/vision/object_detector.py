"""
Object Detector Module

YOLOv8-based object detection for product identification.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import cv2

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


@dataclass
class Detection:
    """Single object detection result."""
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    center: Tuple[int, int]
    area: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": self.confidence,
            "bbox": self.bbox,
            "center": self.center,
            "area": self.area,
        }


# Fashion/clothing class mapping
FASHION_CLASSES = {
    # COCO classes relevant to fashion
    0: "person",
    24: "backpack",
    25: "umbrella",
    26: "handbag",
    27: "tie",
    28: "suitcase",
}

# Extended fashion classes for custom model
EXTENDED_FASHION_CLASSES = {
    0: "t-shirt",
    1: "shirt",
    2: "sweater",
    3: "jacket",
    4: "coat",
    5: "dress",
    6: "skirt",
    7: "pants",
    8: "shorts",
    9: "jeans",
    10: "shoes",
    11: "sneakers",
    12: "heels",
    13: "boots",
    14: "sandals",
    15: "bag",
    16: "hat",
    17: "sunglasses",
    18: "watch",
    19: "jewelry",
}


class ObjectDetector:
    """
    YOLOv8-based object detector for fashion items.
    
    Can use pre-trained COCO model or custom fashion-trained model.
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        model_type: str = "yolov8n",
        confidence_threshold: float = 0.5,
        iou_threshold: float = 0.45,
        device: str = "auto",
        use_fashion_classes: bool = False,
    ):
        """
        Initialize object detector.
        
        Args:
            model_path: Path to custom model weights
            model_type: YOLO model type if using pretrained
            confidence_threshold: Minimum detection confidence
            iou_threshold: IoU threshold for NMS
            device: Device to run on
            use_fashion_classes: Use extended fashion class mapping
        """
        self.model_path = model_path or settings.YOLO_MODEL_PATH
        self.model_type = model_type
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold
        self.device = device
        
        self.class_names = EXTENDED_FASHION_CLASSES if use_fashion_classes else FASHION_CLASSES
        
        self._model = None
        self._initialized = False
        
        if YOLO_AVAILABLE:
            self._initialize()
        else:
            logger.warning("YOLOv8 not available. Object detection disabled.")
    
    def _initialize(self) -> None:
        """Initialize YOLO model."""
        try:
            model_path = Path(self.model_path)
            
            if model_path.exists():
                self._model = YOLO(str(model_path))
            else:
                # Use pretrained model
                self._model = YOLO(self.model_type)
                logger.info(f"Using pretrained {self.model_type} model")
            
            # Update class names from model if available
            if hasattr(self._model, 'names'):
                self.class_names = self._model.names
            
            self._initialized = True
            logger.info("Object detector initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize object detector: {e}")
            self._initialized = False
    
    def detect(
        self,
        image: np.ndarray,
        classes: Optional[List[int]] = None,
    ) -> List[Detection]:
        """
        Detect objects in image.
        
        Args:
            image: Input image (BGR format)
            classes: Filter to specific class IDs
            
        Returns:
            List of Detection objects
        """
        if not self._initialized:
            logger.warning("Object detector not initialized")
            return []
        
        try:
            # Run inference
            results = self._model(
                image,
                conf=self.confidence_threshold,
                iou=self.iou_threshold,
                classes=classes,
                verbose=False,
            )
            
            detections = []
            
            for result in results:
                boxes = result.boxes
                
                for i in range(len(boxes)):
                    # Get box coordinates
                    x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy()
                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                    
                    # Get class and confidence
                    class_id = int(boxes.cls[i].cpu().numpy())
                    confidence = float(boxes.conf[i].cpu().numpy())
                    
                    # Get class name
                    class_name = self.class_names.get(class_id, f"class_{class_id}")
                    
                    # Calculate center and area
                    center = ((x1 + x2) // 2, (y1 + y2) // 2)
                    area = (x2 - x1) * (y2 - y1)
                    
                    detections.append(Detection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=confidence,
                        bbox=(x1, y1, x2, y2),
                        center=center,
                        area=area,
                    ))
            
            # Sort by confidence
            detections.sort(key=lambda x: x.confidence, reverse=True)
            
            return detections
            
        except Exception as e:
            logger.error(f"Object detection failed: {e}")
            return []
    
    def detect_fashion_items(
        self,
        image: np.ndarray,
    ) -> Dict[str, List[Detection]]:
        """
        Detect fashion items and categorize them.
        
        Returns:
            Dictionary categorized by item type
        """
        detections = self.detect(image)
        
        categorized = {
            "tops": [],
            "bottoms": [],
            "dresses": [],
            "footwear": [],
            "accessories": [],
            "bags": [],
            "other": [],
        }
        
        for det in detections:
            name = det.class_name.lower()
            
            if any(t in name for t in ["shirt", "t-shirt", "sweater", "jacket", "coat", "top", "blouse"]):
                categorized["tops"].append(det)
            elif any(t in name for t in ["pants", "shorts", "jeans", "skirt", "trousers"]):
                categorized["bottoms"].append(det)
            elif "dress" in name:
                categorized["dresses"].append(det)
            elif any(t in name for t in ["shoe", "sneaker", "heel", "boot", "sandal", "footwear"]):
                categorized["footwear"].append(det)
            elif any(t in name for t in ["bag", "backpack", "purse", "handbag", "suitcase"]):
                categorized["bags"].append(det)
            elif any(t in name for t in ["hat", "glasses", "sunglasses", "watch", "jewelry", "tie", "scarf"]):
                categorized["accessories"].append(det)
            else:
                categorized["other"].append(det)
        
        return categorized
    
    def detect_person(
        self,
        image: np.ndarray,
    ) -> Optional[Detection]:
        """
        Detect primary person in image.
        
        Returns:
            Detection of the most prominent person
        """
        # Person class is 0 in COCO
        detections = self.detect(image, classes=[0])
        
        if not detections:
            return None
        
        # Return largest person (by area)
        return max(detections, key=lambda d: d.area)
    
    def crop_detection(
        self,
        image: np.ndarray,
        detection: Detection,
        padding: int = 0,
    ) -> np.ndarray:
        """
        Crop image to detection bounding box.
        
        Args:
            image: Input image
            detection: Detection to crop
            padding: Padding around box
            
        Returns:
            Cropped image
        """
        x1, y1, x2, y2 = detection.bbox
        
        # Add padding
        height, width = image.shape[:2]
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(width, x2 + padding)
        y2 = min(height, y2 + padding)
        
        return image[y1:y2, x1:x2]
    
    def draw_detections(
        self,
        image: np.ndarray,
        detections: List[Detection],
        show_confidence: bool = True,
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2,
    ) -> np.ndarray:
        """
        Draw detection boxes on image.
        
        Args:
            image: Input image
            detections: List of detections to draw
            show_confidence: Show confidence scores
            color: Box color (BGR)
            thickness: Line thickness
            
        Returns:
            Image with drawn detections
        """
        output = image.copy()
        
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            
            # Draw box
            cv2.rectangle(output, (x1, y1), (x2, y2), color, thickness)
            
            # Draw label
            label = det.class_name
            if show_confidence:
                label += f" {det.confidence:.2f}"
            
            # Label background
            (label_w, label_h), _ = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            cv2.rectangle(
                output,
                (x1, y1 - label_h - 10),
                (x1 + label_w, y1),
                color,
                -1
            )
            
            # Label text
            cv2.putText(
                output,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )
        
        return output
    
    def close(self) -> None:
        """Release resources."""
        self._model = None
        self._initialized = False
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

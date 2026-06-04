"""
Body Detector Module

MediaPipe-based body pose detection and landmark extraction.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import cv2

try:
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class PoseLandmark(Enum):
    """Body pose landmark indices."""
    NOSE = 0
    LEFT_EYE_INNER = 1
    LEFT_EYE = 2
    LEFT_EYE_OUTER = 3
    RIGHT_EYE_INNER = 4
    RIGHT_EYE = 5
    RIGHT_EYE_OUTER = 6
    LEFT_EAR = 7
    RIGHT_EAR = 8
    MOUTH_LEFT = 9
    MOUTH_RIGHT = 10
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16
    LEFT_PINKY = 17
    RIGHT_PINKY = 18
    LEFT_INDEX = 19
    RIGHT_INDEX = 20
    LEFT_THUMB = 21
    RIGHT_THUMB = 22
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_KNEE = 25
    RIGHT_KNEE = 26
    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28
    LEFT_HEEL = 29
    RIGHT_HEEL = 30
    LEFT_FOOT_INDEX = 31
    RIGHT_FOOT_INDEX = 32


@dataclass
class Landmark:
    """Single landmark point."""
    x: float
    y: float
    z: float
    visibility: float
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "visibility": self.visibility
        }


@dataclass
class BodyPoseResult:
    """Body pose detection result."""
    landmarks: Dict[str, Landmark]
    world_landmarks: Optional[Dict[str, Landmark]]
    segmentation_mask: Optional[np.ndarray]
    confidence: float
    bounding_box: Optional[Tuple[int, int, int, int]]  # x, y, width, height
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "landmarks": {k: v.to_dict() for k, v in self.landmarks.items()},
            "confidence": self.confidence,
            "bounding_box": self.bounding_box,
        }


class BodyDetector:
    """
    MediaPipe-based body pose detector.
    
    Detects body landmarks and provides pose estimation for virtual try-on.
    """
    
    def __init__(
        self,
        model_complexity: int = 1,
        enable_segmentation: bool = True,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ):
        """
        Initialize body detector.
        
        Args:
            model_complexity: Model complexity (0, 1, or 2)
            enable_segmentation: Enable body segmentation mask
            min_detection_confidence: Minimum detection confidence
            min_tracking_confidence: Minimum tracking confidence
        """
        self.model_complexity = model_complexity
        self.enable_segmentation = enable_segmentation
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        
        self._pose = None
        self._initialized = False
        
        if MEDIAPIPE_AVAILABLE:
            self._initialize()
        else:
            logger.warning("MediaPipe not available. Body detection disabled.")
    
    def _initialize(self) -> None:
        """Initialize MediaPipe Pose."""
        try:
            self.mp_pose = mp.solutions.pose
            self.mp_drawing = mp.solutions.drawing_utils
            
            self._pose = self.mp_pose.Pose(
                static_image_mode=True,
                model_complexity=self.model_complexity,
                enable_segmentation=self.enable_segmentation,
                min_detection_confidence=self.min_detection_confidence,
                min_tracking_confidence=self.min_tracking_confidence,
            )
            
            self._initialized = True
            logger.info("Body detector initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize body detector: {e}")
            self._initialized = False
    
    def detect(self, image: np.ndarray) -> Optional[BodyPoseResult]:
        """
        Detect body pose in image.
        
        Args:
            image: Input image (BGR or RGB format)
            
        Returns:
            BodyPoseResult if detection successful, None otherwise
        """
        if not self._initialized:
            logger.warning("Body detector not initialized")
            return None
        
        try:
            # Convert BGR to RGB if needed
            if len(image.shape) == 3 and image.shape[2] == 3:
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                image_rgb = image
            
            # Process image
            results = self._pose.process(image_rgb)
            
            if not results.pose_landmarks:
                logger.debug("No body detected in image")
                return None
            
            # Extract landmarks
            landmarks = self._extract_landmarks(
                results.pose_landmarks,
                image.shape[1],
                image.shape[0]
            )
            
            # Extract world landmarks if available
            world_landmarks = None
            if results.pose_world_landmarks:
                world_landmarks = self._extract_world_landmarks(
                    results.pose_world_landmarks
                )
            
            # Get segmentation mask
            segmentation_mask = None
            if self.enable_segmentation and results.segmentation_mask is not None:
                segmentation_mask = results.segmentation_mask
            
            # Calculate confidence
            confidence = self._calculate_confidence(results.pose_landmarks)
            
            # Calculate bounding box
            bounding_box = self._calculate_bounding_box(landmarks, image.shape)
            
            return BodyPoseResult(
                landmarks=landmarks,
                world_landmarks=world_landmarks,
                segmentation_mask=segmentation_mask,
                confidence=confidence,
                bounding_box=bounding_box,
            )
            
        except Exception as e:
            logger.error(f"Body detection failed: {e}")
            return None
    
    def _extract_landmarks(
        self,
        pose_landmarks,
        image_width: int,
        image_height: int
    ) -> Dict[str, Landmark]:
        """Extract normalized landmarks."""
        landmarks = {}
        
        for idx, landmark in enumerate(pose_landmarks.landmark):
            try:
                name = PoseLandmark(idx).name
                landmarks[name] = Landmark(
                    x=landmark.x * image_width,
                    y=landmark.y * image_height,
                    z=landmark.z,
                    visibility=landmark.visibility
                )
            except ValueError:
                continue
        
        return landmarks
    
    def _extract_world_landmarks(
        self,
        world_landmarks
    ) -> Dict[str, Landmark]:
        """Extract world landmarks (in meters)."""
        landmarks = {}
        
        for idx, landmark in enumerate(world_landmarks.landmark):
            try:
                name = PoseLandmark(idx).name
                landmarks[name] = Landmark(
                    x=landmark.x,
                    y=landmark.y,
                    z=landmark.z,
                    visibility=landmark.visibility
                )
            except ValueError:
                continue
        
        return landmarks
    
    def _calculate_confidence(self, pose_landmarks) -> float:
        """Calculate overall detection confidence."""
        visibilities = [lm.visibility for lm in pose_landmarks.landmark]
        return sum(visibilities) / len(visibilities)
    
    def _calculate_bounding_box(
        self,
        landmarks: Dict[str, Landmark],
        image_shape: Tuple[int, ...]
    ) -> Tuple[int, int, int, int]:
        """Calculate body bounding box."""
        xs = [lm.x for lm in landmarks.values() if lm.visibility > 0.5]
        ys = [lm.y for lm in landmarks.values() if lm.visibility > 0.5]
        
        if not xs or not ys:
            return (0, 0, image_shape[1], image_shape[0])
        
        x_min = max(0, int(min(xs)) - 20)
        y_min = max(0, int(min(ys)) - 20)
        x_max = min(image_shape[1], int(max(xs)) + 20)
        y_max = min(image_shape[0], int(max(ys)) + 20)
        
        return (x_min, y_min, x_max - x_min, y_max - y_min)
    
    def get_body_measurements(
        self,
        result: BodyPoseResult,
        reference_height_cm: Optional[float] = None
    ) -> Dict[str, float]:
        """
        Estimate body measurements from landmarks.
        
        Args:
            result: Body pose detection result
            reference_height_cm: Known height for calibration
            
        Returns:
            Dictionary of estimated measurements
        """
        landmarks = result.landmarks
        
        measurements = {}
        
        # Shoulder width
        if "LEFT_SHOULDER" in landmarks and "RIGHT_SHOULDER" in landmarks:
            left_shoulder = landmarks["LEFT_SHOULDER"]
            right_shoulder = landmarks["RIGHT_SHOULDER"]
            shoulder_width_px = abs(left_shoulder.x - right_shoulder.x)
            measurements["shoulder_width_px"] = shoulder_width_px
        
        # Hip width
        if "LEFT_HIP" in landmarks and "RIGHT_HIP" in landmarks:
            left_hip = landmarks["LEFT_HIP"]
            right_hip = landmarks["RIGHT_HIP"]
            hip_width_px = abs(left_hip.x - right_hip.x)
            measurements["hip_width_px"] = hip_width_px
        
        # Torso length
        if "LEFT_SHOULDER" in landmarks and "LEFT_HIP" in landmarks:
            shoulder = landmarks["LEFT_SHOULDER"]
            hip = landmarks["LEFT_HIP"]
            torso_length_px = abs(shoulder.y - hip.y)
            measurements["torso_length_px"] = torso_length_px
        
        # Leg length
        if "LEFT_HIP" in landmarks and "LEFT_ANKLE" in landmarks:
            hip = landmarks["LEFT_HIP"]
            ankle = landmarks["LEFT_ANKLE"]
            leg_length_px = abs(hip.y - ankle.y)
            measurements["leg_length_px"] = leg_length_px
        
        # Arm length
        if "LEFT_SHOULDER" in landmarks and "LEFT_WRIST" in landmarks:
            shoulder = landmarks["LEFT_SHOULDER"]
            wrist = landmarks["LEFT_WRIST"]
            arm_length_px = np.sqrt(
                (shoulder.x - wrist.x)**2 + (shoulder.y - wrist.y)**2
            )
            measurements["arm_length_px"] = arm_length_px
        
        # Convert to cm if reference height provided
        if reference_height_cm and "torso_length_px" in measurements:
            # Estimate total height in pixels
            total_height_px = measurements.get("torso_length_px", 0) + \
                             measurements.get("leg_length_px", 0) + 30  # head offset
            
            if total_height_px > 0:
                px_to_cm = reference_height_cm / total_height_px
                measurements["shoulder_width_cm"] = measurements.get("shoulder_width_px", 0) * px_to_cm
                measurements["hip_width_cm"] = measurements.get("hip_width_px", 0) * px_to_cm
        
        return measurements
    
    def estimate_body_type(self, result: BodyPoseResult) -> str:
        """
        Estimate body type from proportions.
        
        Args:
            result: Body pose detection result
            
        Returns:
            Body type classification
        """
        measurements = self.get_body_measurements(result)
        
        shoulder_width = measurements.get("shoulder_width_px", 0)
        hip_width = measurements.get("hip_width_px", 0)
        
        if shoulder_width == 0 or hip_width == 0:
            return "unknown"
        
        ratio = shoulder_width / hip_width
        
        if ratio > 1.1:
            return "inverted_triangle"
        elif ratio < 0.9:
            return "pear"
        else:
            return "balanced"
    
    def draw_landmarks(
        self,
        image: np.ndarray,
        result: BodyPoseResult,
        draw_connections: bool = True
    ) -> np.ndarray:
        """
        Draw pose landmarks on image.
        
        Args:
            image: Input image
            result: Body pose detection result
            draw_connections: Whether to draw connections between landmarks
            
        Returns:
            Image with drawn landmarks
        """
        output = image.copy()
        
        # Draw landmarks
        for name, landmark in result.landmarks.items():
            if landmark.visibility > 0.5:
                cv2.circle(
                    output,
                    (int(landmark.x), int(landmark.y)),
                    5,
                    (0, 255, 0),
                    -1
                )
        
        # Draw connections
        if draw_connections:
            connections = [
                ("LEFT_SHOULDER", "RIGHT_SHOULDER"),
                ("LEFT_SHOULDER", "LEFT_ELBOW"),
                ("LEFT_ELBOW", "LEFT_WRIST"),
                ("RIGHT_SHOULDER", "RIGHT_ELBOW"),
                ("RIGHT_ELBOW", "RIGHT_WRIST"),
                ("LEFT_SHOULDER", "LEFT_HIP"),
                ("RIGHT_SHOULDER", "RIGHT_HIP"),
                ("LEFT_HIP", "RIGHT_HIP"),
                ("LEFT_HIP", "LEFT_KNEE"),
                ("LEFT_KNEE", "LEFT_ANKLE"),
                ("RIGHT_HIP", "RIGHT_KNEE"),
                ("RIGHT_KNEE", "RIGHT_ANKLE"),
            ]
            
            for start, end in connections:
                if start in result.landmarks and end in result.landmarks:
                    start_lm = result.landmarks[start]
                    end_lm = result.landmarks[end]
                    if start_lm.visibility > 0.5 and end_lm.visibility > 0.5:
                        cv2.line(
                            output,
                            (int(start_lm.x), int(start_lm.y)),
                            (int(end_lm.x), int(end_lm.y)),
                            (0, 255, 0),
                            2
                        )
        
        return output
    
    def close(self) -> None:
        """Release resources."""
        if self._pose:
            self._pose.close()
            self._pose = None
            self._initialized = False
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

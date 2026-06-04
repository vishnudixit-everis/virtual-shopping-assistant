"""
Face Analyzer Module

MediaPipe-based face detection and landmark extraction for accessories.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import cv2

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FaceLandmark:
    """Single face landmark point."""
    x: float
    y: float
    z: float
    
    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y, "z": self.z}


@dataclass
class FaceBoundingBox:
    """Face bounding box."""
    x: int
    y: int
    width: int
    height: int
    
    def to_dict(self) -> Dict[str, int]:
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height
        }


@dataclass
class FaceAnalysisResult:
    """Face analysis result."""
    landmarks: Dict[str, FaceLandmark]
    bounding_box: FaceBoundingBox
    face_oval: List[Tuple[float, float]]
    left_eye: List[Tuple[float, float]]
    right_eye: List[Tuple[float, float]]
    lips: List[Tuple[float, float]]
    confidence: float
    
    # Derived features
    face_shape: Optional[str] = None
    eye_distance: Optional[float] = None
    face_width: Optional[float] = None
    face_height: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "bounding_box": self.bounding_box.to_dict(),
            "confidence": self.confidence,
            "face_shape": self.face_shape,
            "eye_distance": self.eye_distance,
            "face_width": self.face_width,
            "face_height": self.face_height,
        }


class FaceAnalyzer:
    """
    MediaPipe-based face mesh analyzer.
    
    Provides detailed face landmark detection for accessory fitting
    (glasses, earrings, hats, etc.)
    """
    
    # Key landmark indices for FaceMesh
    FACE_OVAL_INDICES = [
        10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
        397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
        172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109
    ]
    
    LEFT_EYE_INDICES = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
    RIGHT_EYE_INDICES = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
    LIPS_INDICES = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95]
    
    # Key points for measurements
    LEFT_EYE_CENTER = 468
    RIGHT_EYE_CENTER = 473
    NOSE_TIP = 1
    CHIN = 152
    FOREHEAD = 10
    LEFT_CHEEK = 234
    RIGHT_CHEEK = 454
    
    def __init__(
        self,
        max_faces: int = 1,
        refine_landmarks: bool = True,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ):
        """
        Initialize face analyzer.
        
        Args:
            max_faces: Maximum number of faces to detect
            refine_landmarks: Enable refined landmarks (iris, lips)
            min_detection_confidence: Minimum detection confidence
            min_tracking_confidence: Minimum tracking confidence
        """
        self.max_faces = max_faces
        self.refine_landmarks = refine_landmarks
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        
        self._face_mesh = None
        self._initialized = False
        
        if MEDIAPIPE_AVAILABLE:
            self._initialize()
        else:
            logger.warning("MediaPipe not available. Face analysis disabled.")
    
    def _initialize(self) -> None:
        """Initialize MediaPipe FaceMesh."""
        try:
            self.mp_face_mesh = mp.solutions.face_mesh
            self.mp_drawing = mp.solutions.drawing_utils
            self.mp_drawing_styles = mp.solutions.drawing_styles
            
            self._face_mesh = self.mp_face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=self.max_faces,
                refine_landmarks=self.refine_landmarks,
                min_detection_confidence=self.min_detection_confidence,
                min_tracking_confidence=self.min_tracking_confidence,
            )
            
            self._initialized = True
            logger.info("Face analyzer initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize face analyzer: {e}")
            self._initialized = False
    
    def analyze(self, image: np.ndarray) -> Optional[List[FaceAnalysisResult]]:
        """
        Analyze faces in image.
        
        Args:
            image: Input image (BGR format)
            
        Returns:
            List of FaceAnalysisResult if detection successful
        """
        if not self._initialized:
            logger.warning("Face analyzer not initialized")
            return None
        
        try:
            # Convert to RGB
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            height, width = image.shape[:2]
            
            # Process image
            results = self._face_mesh.process(image_rgb)
            
            if not results.multi_face_landmarks:
                logger.debug("No faces detected in image")
                return None
            
            face_results = []
            
            for face_landmarks in results.multi_face_landmarks:
                # Extract all landmarks
                landmarks = self._extract_landmarks(face_landmarks, width, height)
                
                # Extract feature contours
                face_oval = self._extract_contour(
                    face_landmarks, self.FACE_OVAL_INDICES, width, height
                )
                left_eye = self._extract_contour(
                    face_landmarks, self.LEFT_EYE_INDICES, width, height
                )
                right_eye = self._extract_contour(
                    face_landmarks, self.RIGHT_EYE_INDICES, width, height
                )
                lips = self._extract_contour(
                    face_landmarks, self.LIPS_INDICES, width, height
                )
                
                # Calculate bounding box
                bounding_box = self._calculate_bounding_box(landmarks, width, height)
                
                # Calculate derived features
                eye_distance = self._calculate_eye_distance(landmarks)
                face_width = bounding_box.width
                face_height = bounding_box.height
                face_shape = self._estimate_face_shape(face_oval, face_width, face_height)
                
                # Calculate confidence
                confidence = self._calculate_confidence(face_landmarks)
                
                face_results.append(FaceAnalysisResult(
                    landmarks=landmarks,
                    bounding_box=bounding_box,
                    face_oval=face_oval,
                    left_eye=left_eye,
                    right_eye=right_eye,
                    lips=lips,
                    confidence=confidence,
                    face_shape=face_shape,
                    eye_distance=eye_distance,
                    face_width=face_width,
                    face_height=face_height,
                ))
            
            return face_results
            
        except Exception as e:
            logger.error(f"Face analysis failed: {e}")
            return None
    
    def _extract_landmarks(
        self,
        face_landmarks,
        width: int,
        height: int
    ) -> Dict[str, FaceLandmark]:
        """Extract key face landmarks."""
        key_landmarks = {
            "left_eye_center": self.LEFT_EYE_CENTER,
            "right_eye_center": self.RIGHT_EYE_CENTER,
            "nose_tip": self.NOSE_TIP,
            "chin": self.CHIN,
            "forehead": self.FOREHEAD,
            "left_cheek": self.LEFT_CHEEK,
            "right_cheek": self.RIGHT_CHEEK,
        }
        
        landmarks = {}
        for name, idx in key_landmarks.items():
            if idx < len(face_landmarks.landmark):
                lm = face_landmarks.landmark[idx]
                landmarks[name] = FaceLandmark(
                    x=lm.x * width,
                    y=lm.y * height,
                    z=lm.z
                )
        
        return landmarks
    
    def _extract_contour(
        self,
        face_landmarks,
        indices: List[int],
        width: int,
        height: int
    ) -> List[Tuple[float, float]]:
        """Extract contour points for a feature."""
        points = []
        for idx in indices:
            if idx < len(face_landmarks.landmark):
                lm = face_landmarks.landmark[idx]
                points.append((lm.x * width, lm.y * height))
        return points
    
    def _calculate_bounding_box(
        self,
        landmarks: Dict[str, FaceLandmark],
        width: int,
        height: int
    ) -> FaceBoundingBox:
        """Calculate face bounding box."""
        xs = [lm.x for lm in landmarks.values()]
        ys = [lm.y for lm in landmarks.values()]
        
        padding = 20
        x_min = max(0, int(min(xs)) - padding)
        y_min = max(0, int(min(ys)) - padding)
        x_max = min(width, int(max(xs)) + padding)
        y_max = min(height, int(max(ys)) + padding)
        
        return FaceBoundingBox(
            x=x_min,
            y=y_min,
            width=x_max - x_min,
            height=y_max - y_min
        )
    
    def _calculate_eye_distance(self, landmarks: Dict[str, FaceLandmark]) -> Optional[float]:
        """Calculate distance between eyes."""
        if "left_eye_center" in landmarks and "right_eye_center" in landmarks:
            left = landmarks["left_eye_center"]
            right = landmarks["right_eye_center"]
            return np.sqrt((left.x - right.x)**2 + (left.y - right.y)**2)
        return None
    
    def _estimate_face_shape(
        self,
        face_oval: List[Tuple[float, float]],
        face_width: float,
        face_height: float
    ) -> str:
        """
        Estimate face shape from oval contour.
        
        Returns:
            Face shape: oval, round, square, heart, oblong
        """
        if not face_oval or face_width <= 0 or face_height <= 0:
            return "unknown"
        
        ratio = face_height / face_width
        
        if ratio > 1.3:
            return "oblong"
        elif ratio < 1.1:
            return "round"
        else:
            # Analyze jawline for square/heart detection
            # Simplified classification
            return "oval"
    
    def _calculate_confidence(self, face_landmarks) -> float:
        """Calculate detection confidence."""
        # MediaPipe doesn't provide per-landmark confidence
        # Return high confidence if landmarks detected
        return 0.95
    
    def get_glasses_anchor_points(
        self,
        result: FaceAnalysisResult
    ) -> Optional[Dict[str, Tuple[float, float]]]:
        """
        Get anchor points for glasses overlay.
        
        Returns:
            Dictionary with bridge, left_temple, right_temple coordinates
        """
        landmarks = result.landmarks
        
        if not all(k in landmarks for k in ["left_eye_center", "right_eye_center", "nose_tip"]):
            return None
        
        left_eye = landmarks["left_eye_center"]
        right_eye = landmarks["right_eye_center"]
        nose = landmarks["nose_tip"]
        
        # Bridge position (between eyes, above nose)
        bridge_x = (left_eye.x + right_eye.x) / 2
        bridge_y = (left_eye.y + right_eye.y) / 2
        
        # Temple positions (outer corners of eyes)
        eye_width = result.eye_distance or 100
        left_temple_x = left_eye.x + eye_width * 0.3
        right_temple_x = right_eye.x - eye_width * 0.3
        
        return {
            "bridge": (bridge_x, bridge_y),
            "left_temple": (left_temple_x, left_eye.y),
            "right_temple": (right_temple_x, right_eye.y),
            "eye_distance": eye_width,
        }
    
    def get_earring_anchor_points(
        self,
        result: FaceAnalysisResult
    ) -> Optional[Dict[str, Tuple[float, float]]]:
        """
        Get anchor points for earring overlay.
        
        Returns:
            Dictionary with left_ear, right_ear coordinates
        """
        landmarks = result.landmarks
        
        if "left_cheek" in landmarks and "right_cheek" in landmarks:
            left = landmarks["left_cheek"]
            right = landmarks["right_cheek"]
            
            # Estimate ear positions from cheek landmarks
            ear_offset = result.face_width * 0.1 if result.face_width else 20
            
            return {
                "left_ear": (left.x + ear_offset, left.y),
                "right_ear": (right.x - ear_offset, right.y),
            }
        
        return None
    
    def draw_landmarks(
        self,
        image: np.ndarray,
        result: FaceAnalysisResult,
        draw_mesh: bool = False
    ) -> np.ndarray:
        """Draw face landmarks on image."""
        output = image.copy()
        
        # Draw face oval
        if result.face_oval:
            pts = np.array(result.face_oval, dtype=np.int32)
            cv2.polylines(output, [pts], True, (0, 255, 0), 2)
        
        # Draw eyes
        for eye_contour in [result.left_eye, result.right_eye]:
            if eye_contour:
                pts = np.array(eye_contour, dtype=np.int32)
                cv2.polylines(output, [pts], True, (255, 0, 0), 1)
        
        # Draw key landmarks
        for name, landmark in result.landmarks.items():
            cv2.circle(
                output,
                (int(landmark.x), int(landmark.y)),
                3,
                (0, 0, 255),
                -1
            )
        
        return output
    
    def close(self) -> None:
        """Release resources."""
        if self._face_mesh:
            self._face_mesh.close()
            self._face_mesh = None
            self._initialized = False
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

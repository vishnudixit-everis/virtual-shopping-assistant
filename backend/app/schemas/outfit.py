"""
Outfit Schemas

Pydantic schemas for outfit and try-on operations.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class OutfitItemBase(BaseModel):
    """Base outfit item schema."""
    product_id: int
    item_type: str  # top, bottom, dress, outerwear, footwear, accessory
    layer_order: int = 0
    selected_size: Optional[str] = None
    selected_color: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=500)


class OutfitItemCreate(OutfitItemBase):
    """Schema for creating an outfit item."""
    pass


class OutfitItemResponse(OutfitItemBase):
    """Schema for outfit item response."""
    id: int
    outfit_id: int
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    scale: float = 1.0
    rotation: float = 0.0
    
    # Product snapshot
    product_name: Optional[str] = None
    product_image_url: Optional[str] = None
    product_price: Optional[float] = None
    
    class Config:
        from_attributes = True


class OutfitBase(BaseModel):
    """Base outfit schema."""
    name: str = Field(..., max_length=200)
    description: Optional[str] = None


class OutfitCreate(OutfitBase):
    """Schema for creating an outfit."""
    occasion: Optional[str] = None
    season: Optional[str] = None
    style_tags: List[str] = Field(default_factory=list)
    items: List[OutfitItemCreate] = Field(default_factory=list)
    is_public: bool = False


class OutfitUpdate(BaseModel):
    """Schema for updating an outfit."""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    occasion: Optional[str] = None
    season: Optional[str] = None
    style_tags: Optional[List[str]] = None
    is_public: Optional[bool] = None


class OutfitResponse(OutfitBase):
    """Schema for outfit response."""
    id: int
    user_id: int
    status: str
    is_public: bool
    is_ai_generated: bool
    occasion: Optional[str] = None
    season: Optional[str] = None
    style_tags: List[str] = Field(default_factory=list)
    total_price: float
    currency: str
    preview_image_url: Optional[str] = None
    ai_rendered_url: Optional[str] = None
    likes_count: int
    saves_count: int
    items: List[OutfitItemResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class OutfitListResponse(BaseModel):
    """Schema for paginated outfit list."""
    items: List[OutfitResponse]
    total: int
    page: int
    page_size: int


class OutfitGenerateRequest(BaseModel):
    """Schema for AI outfit generation request."""
    prompt: str = Field(..., max_length=1000)
    style: Optional[str] = None
    occasion: Optional[str] = None
    season: Optional[str] = None
    budget_min: Optional[float] = Field(None, ge=0)
    budget_max: Optional[float] = Field(None, ge=0)
    include_product_ids: Optional[List[int]] = None
    exclude_product_ids: Optional[List[int]] = None
    color_palette: Optional[List[str]] = None


# Try-On Schemas
class TryOnSessionCreate(BaseModel):
    """Schema for creating a try-on session."""
    input_image_url: str
    input_image_type: str = "upload"  # upload, camera, avatar
    device_type: Optional[str] = None


class TryOnSessionResponse(BaseModel):
    """Schema for try-on session response."""
    id: int
    session_token: str
    status: str
    input_image_url: str
    body_landmarks: Optional[Dict[str, Any]] = None
    face_landmarks: Optional[Dict[str, Any]] = None
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    processing_duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime
    expires_at: datetime
    results: List["TryOnResultResponse"] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class TryOnRequest(BaseModel):
    """Schema for try-on request."""
    session_token: str
    product_id: int
    selected_size: Optional[str] = None
    selected_color: Optional[str] = None
    rendering_options: Optional[Dict[str, Any]] = None


class TryOnResultResponse(BaseModel):
    """Schema for try-on result response."""
    id: int
    session_id: int
    product_id: Optional[int] = None
    result_image_url: str
    thumbnail_url: Optional[str] = None
    confidence_score: float
    fit_score: Optional[float] = None
    alignment_score: Optional[float] = None
    recommended_size: Optional[str] = None
    size_confidence: Optional[float] = None
    rendering_params: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class TryOnBatchRequest(BaseModel):
    """Schema for batch try-on request."""
    session_token: str
    product_ids: List[int] = Field(..., max_length=10)


class TryOnBatchResponse(BaseModel):
    """Schema for batch try-on response."""
    session_id: int
    results: List[TryOnResultResponse]
    processing_time_ms: int


class BodyAnalysisResponse(BaseModel):
    """Schema for body analysis response."""
    body_detected: bool
    pose_landmarks: Optional[Dict[str, Any]] = None
    face_landmarks: Optional[Dict[str, Any]] = None
    body_measurements: Optional[Dict[str, float]] = None
    body_type: Optional[str] = None
    size_recommendations: Optional[Dict[str, str]] = None
    confidence: float


class TryOnFeedbackRequest(BaseModel):
    """Schema for try-on result feedback."""
    result_id: int
    rating: int = Field(..., ge=1, le=5)
    feedback: Optional[str] = Field(None, max_length=500)
    issues: Optional[List[str]] = None
    # ["alignment", "color", "fit", "quality", "other"]

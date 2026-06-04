"""
Recommendation Schemas

Pydantic schemas for recommendation operations.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RecommendedProduct(BaseModel):
    """Schema for a recommended product."""
    product_id: int
    score: float = Field(..., ge=0, le=1)
    reason: Optional[str] = None
    match_type: Optional[str] = None
    # "style_match", "color_match", "complementary", "trending", "similar"


class RecommendationRequest(BaseModel):
    """Schema for recommendation request."""
    recommendation_type: str = "personalized"
    # personalized, similar, complementary, trending, outfit
    
    # Context
    context_product_id: Optional[int] = None
    context_outfit_id: Optional[int] = None
    context_category_id: Optional[int] = None
    
    # Filters
    occasion: Optional[str] = None
    style: Optional[str] = None
    season: Optional[str] = None
    budget_min: Optional[float] = Field(None, ge=0)
    budget_max: Optional[float] = Field(None, ge=0)
    colors: Optional[List[str]] = None
    exclude_product_ids: Optional[List[int]] = None
    
    # Pagination
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class RecommendationResponse(BaseModel):
    """Schema for recommendation response."""
    id: int
    recommendation_type: str
    products: List[RecommendedProduct]
    explanation: Optional[str] = None
    model_confidence: float
    algorithm_version: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class SimilarProductsRequest(BaseModel):
    """Schema for similar products request."""
    product_id: int
    similarity_type: str = "visual"  # visual, text, combined
    limit: int = Field(20, ge=1, le=100)
    min_similarity: float = Field(0.5, ge=0, le=1)
    exclude_same_brand: bool = False
    include_complementary: bool = False


class SimilarProductsResponse(BaseModel):
    """Schema for similar products response."""
    source_product_id: int
    similar_products: List[RecommendedProduct]
    complementary_products: Optional[List[RecommendedProduct]] = None


class VisualSearchRequest(BaseModel):
    """Schema for visual search request."""
    image_url: Optional[str] = None
    image_base64: Optional[str] = None
    search_type: str = "exact"  # exact, similar, style
    category_filter: Optional[int] = None
    gender_filter: Optional[str] = None
    price_min: Optional[float] = Field(None, ge=0)
    price_max: Optional[float] = Field(None, ge=0)
    limit: int = Field(20, ge=1, le=100)


class VisualSearchResult(BaseModel):
    """Schema for visual search result."""
    product_id: int
    visual_similarity: float
    text_similarity: Optional[float] = None
    combined_score: float
    matched_features: Optional[List[str]] = None
    # ["color", "pattern", "style", "category"]


class VisualSearchResponse(BaseModel):
    """Schema for visual search response."""
    query_embedding_id: Optional[str] = None
    detected_features: Optional[Dict[str, Any]] = None
    # {"dominant_color": "blue", "pattern": "solid", "category": "dress"}
    
    results: List[VisualSearchResult]
    total_matches: int
    search_time_ms: int


class OutfitRecommendationRequest(BaseModel):
    """Schema for outfit recommendation request."""
    base_product_id: int
    occasion: Optional[str] = None
    style: Optional[str] = None
    budget_total: Optional[float] = Field(None, ge=0)
    item_types_needed: Optional[List[str]] = None
    # ["top", "bottom", "footwear", "accessory"]
    
    exclude_colors: Optional[List[str]] = None
    prefer_matching: bool = True
    num_outfits: int = Field(3, ge=1, le=10)


class OutfitSuggestion(BaseModel):
    """Schema for outfit suggestion."""
    items: List[RecommendedProduct]
    total_price: float
    style_score: float
    coherence_score: float
    explanation: str


class OutfitRecommendationResponse(BaseModel):
    """Schema for outfit recommendation response."""
    base_product_id: int
    outfits: List[OutfitSuggestion]
    style_analysis: Optional[Dict[str, Any]] = None


class TrendingRequest(BaseModel):
    """Schema for trending products request."""
    category_id: Optional[int] = None
    gender: Optional[str] = None
    time_window: str = "week"  # day, week, month
    limit: int = Field(20, ge=1, le=100)


class TrendingResponse(BaseModel):
    """Schema for trending products response."""
    period: str
    products: List[RecommendedProduct]
    trending_categories: Optional[List[Dict[str, Any]]] = None
    trending_styles: Optional[List[str]] = None


class PersonalizationProfile(BaseModel):
    """Schema for user personalization profile."""
    user_id: int
    style_preferences: Dict[str, float]
    color_preferences: Dict[str, float]
    brand_affinities: Dict[str, float]
    price_sensitivity: float
    size_profile: Dict[str, str]
    activity_summary: Dict[str, int]
    last_updated: datetime


class FeedbackRequest(BaseModel):
    """Schema for recommendation feedback."""
    recommendation_id: int
    rating: int = Field(..., ge=1, le=5)
    clicked_product_ids: Optional[List[int]] = None
    feedback: Optional[str] = Field(None, max_length=500)

# Pydantic Schemas
from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse, UserLogin,
    UserPreferenceCreate, UserPreferenceUpdate, UserPreferenceResponse,
    TokenResponse, TokenPayload
)
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    ProductImageCreate, ProductImageResponse,
    CategoryCreate, CategoryResponse
)
from app.schemas.outfit import (
    OutfitCreate, OutfitUpdate, OutfitResponse,
    OutfitItemCreate, OutfitItemResponse,
    TryOnSessionCreate, TryOnSessionResponse, TryOnResultResponse
)
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse,
    MessageCreate, MessageResponse, ChatRequest, ChatResponse
)
from app.schemas.recommendation import (
    RecommendationRequest, RecommendationResponse,
    SimilarProductsRequest, SimilarProductsResponse
)

__all__ = [
    # User
    "UserCreate", "UserUpdate", "UserResponse", "UserLogin",
    "UserPreferenceCreate", "UserPreferenceUpdate", "UserPreferenceResponse",
    "TokenResponse", "TokenPayload",
    # Product
    "ProductCreate", "ProductUpdate", "ProductResponse", "ProductListResponse",
    "ProductImageCreate", "ProductImageResponse",
    "CategoryCreate", "CategoryResponse",
    # Outfit
    "OutfitCreate", "OutfitUpdate", "OutfitResponse",
    "OutfitItemCreate", "OutfitItemResponse",
    "TryOnSessionCreate", "TryOnSessionResponse", "TryOnResultResponse",
    # Conversation
    "ConversationCreate", "ConversationResponse",
    "MessageCreate", "MessageResponse", "ChatRequest", "ChatResponse",
    # Recommendation
    "RecommendationRequest", "RecommendationResponse",
    "SimilarProductsRequest", "SimilarProductsResponse",
]

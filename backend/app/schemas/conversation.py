"""
Conversation Schemas

Pydantic schemas for AI chat operations.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class MessageBase(BaseModel):
    """Base message schema."""
    content: str = Field(..., max_length=10000)
    role: str = "user"  # user, assistant, system


class MessageCreate(MessageBase):
    """Schema for creating a message."""
    attachments: Optional[List[Dict[str, Any]]] = None
    # [{"type": "image", "url": "..."}]


class MessageResponse(MessageBase):
    """Schema for message response."""
    id: int
    conversation_id: int
    message_type: str
    rich_content: Optional[Dict[str, Any]] = None
    attachments: List[Dict[str, Any]] = Field(default_factory=list)
    function_calls: Optional[List[Dict[str, Any]]] = None
    sources: Optional[List[Dict[str, Any]]] = None
    model_name: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationBase(BaseModel):
    """Base conversation schema."""
    title: str = Field("New Conversation", max_length=200)


class ConversationCreate(ConversationBase):
    """Schema for creating a conversation."""
    initial_message: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class ConversationUpdate(BaseModel):
    """Schema for updating a conversation."""
    title: Optional[str] = Field(None, max_length=200)
    status: Optional[str] = None


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""
    id: int
    user_id: int
    status: str
    primary_intent: Optional[str] = None
    message_count: int
    summary: Optional[str] = None
    llm_model: str
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None
    
    # Recent messages preview
    recent_messages: List[MessageResponse] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    """Schema for conversation list."""
    items: List[ConversationResponse]
    total: int
    page: int
    page_size: int


class ConversationDetailResponse(ConversationResponse):
    """Schema for detailed conversation response."""
    messages: List[MessageResponse] = Field(default_factory=list)
    context_tags: List[str] = Field(default_factory=list)
    context_products: List[int] = Field(default_factory=list)
    key_insights: Optional[Dict[str, Any]] = None


# Chat Request/Response
class ChatRequest(BaseModel):
    """Schema for chat message request."""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[int] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    context: Optional[Dict[str, Any]] = None
    # {"current_product_id": 123, "current_outfit_id": 456}
    
    stream: bool = False
    include_sources: bool = True
    max_tokens: Optional[int] = Field(None, ge=1, le=4096)


class ChatResponse(BaseModel):
    """Schema for chat response."""
    conversation_id: int
    message: MessageResponse
    suggested_actions: Optional[List[Dict[str, Any]]] = None
    # [{"type": "view_product", "product_id": 123, "label": "View Blue Dress"}]
    
    related_products: Optional[List[int]] = None
    related_outfits: Optional[List[int]] = None


class ChatStreamChunk(BaseModel):
    """Schema for streaming chat chunk."""
    conversation_id: int
    message_id: int
    chunk_type: str  # "text", "function_call", "product", "done"
    content: str
    metadata: Optional[Dict[str, Any]] = None


# Function calling schemas
class FunctionCall(BaseModel):
    """Schema for AI function call."""
    name: str
    arguments: Dict[str, Any]


class FunctionResult(BaseModel):
    """Schema for function call result."""
    name: str
    result: Any
    error: Optional[str] = None


# Memory schemas
class ChatMemoryItem(BaseModel):
    """Schema for chat memory item."""
    memory_type: str  # preference, fact, context
    key: str
    value: str
    confidence: float = 1.0


class ConversationSummary(BaseModel):
    """Schema for conversation summary."""
    summary: str
    key_preferences: List[str] = Field(default_factory=list)
    mentioned_products: List[int] = Field(default_factory=list)
    user_intent: Optional[str] = None
    sentiment: Optional[str] = None  # positive, neutral, negative


# Feedback schemas
class ConversationFeedbackRequest(BaseModel):
    """Schema for conversation feedback."""
    conversation_id: int
    satisfaction: int = Field(..., ge=1, le=5)
    feedback: Optional[str] = Field(None, max_length=1000)
    helpful_messages: Optional[List[int]] = None
    unhelpful_messages: Optional[List[int]] = None


class MessageFeedbackRequest(BaseModel):
    """Schema for message feedback."""
    message_id: int
    was_helpful: bool
    reaction: Optional[str] = None  # like, dislike, flag
    feedback: Optional[str] = Field(None, max_length=500)

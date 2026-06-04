"""
Chat Endpoints
"""
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.schemas.conversation import (
    ChatRequest, ChatResponse, ConversationCreate, ConversationResponse,
    ConversationListResponse, MessageResponse
)
from app.chat import ChatEngine, get_chat_engine
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Send a message to the AI assistant.
    """
    chat_engine = get_chat_engine()
    
    try:
        response = await chat_engine.chat(
            message=request.message,
            user_id=user_id,
            conversation_id=request.conversation_id,
            context=request.context,
        )
        
        return ChatResponse(
            conversation_id=response.conversation_id,
            message=MessageResponse(
                id=1,
                conversation_id=response.conversation_id,
                role=response.message.role,
                content=response.message.content,
                message_type="text",
                function_calls=response.message.tool_calls,
                sources=response.message.sources,
                created_at=__import__("datetime").datetime.utcnow(),
            ),
            suggested_actions=response.suggested_actions,
            related_products=response.related_products,
            related_outfits=response.related_outfits,
        )
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message"
        )


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    data: ConversationCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Create a new conversation.
    """
    from app.chat.memory import ConversationMemoryManager
    
    memory_manager = ConversationMemoryManager()
    conversation_id = await memory_manager.create_conversation(user_id)
    
    # If initial message provided, send it
    if data.initial_message:
        chat_engine = get_chat_engine()
        await chat_engine.chat(
            message=data.initial_message,
            user_id=user_id,
            conversation_id=conversation_id,
        )
    
    return ConversationResponse(
        id=conversation_id,
        user_id=user_id,
        title=data.title,
        status="active",
        primary_intent=None,
        message_count=1 if data.initial_message else 0,
        summary=None,
        llm_model="gpt-4",
        created_at=__import__("datetime").datetime.utcnow(),
        updated_at=__import__("datetime").datetime.utcnow(),
        last_message_at=None,
        recent_messages=[],
    )


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    page: int = 1,
    page_size: int = 20,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    List user's conversations.
    """
    # In production, fetch from database
    return ConversationListResponse(
        items=[],
        total=0,
        page=page,
        page_size=page_size,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get a specific conversation with messages.
    """
    from app.chat.memory import ConversationMemoryManager
    
    memory_manager = ConversationMemoryManager()
    history = await memory_manager.get_history(conversation_id)
    
    messages = []
    for i, msg in enumerate(history):
        messages.append(MessageResponse(
            id=i + 1,
            conversation_id=conversation_id,
            role=msg.get("role", "user"),
            content=msg.get("content", ""),
            message_type="text",
            created_at=__import__("datetime").datetime.fromisoformat(
                msg.get("timestamp", __import__("datetime").datetime.utcnow().isoformat())
            ),
        ))
    
    return ConversationResponse(
        id=conversation_id,
        user_id=user_id,
        title="Conversation",
        status="active",
        primary_intent=None,
        message_count=len(messages),
        summary=None,
        llm_model="gpt-4",
        created_at=__import__("datetime").datetime.utcnow(),
        updated_at=__import__("datetime").datetime.utcnow(),
        last_message_at=None,
        recent_messages=messages[-5:],
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Delete a conversation.
    """
    from app.chat.memory import ConversationMemoryManager
    
    memory_manager = ConversationMemoryManager()
    await memory_manager.clear_conversation(conversation_id)
    
    return {"message": "Conversation deleted"}


@router.websocket("/ws/{conversation_id}")
async def websocket_chat(
    websocket: WebSocket,
    conversation_id: int,
) -> None:
    """
    WebSocket endpoint for streaming chat.
    """
    await websocket.accept()
    
    chat_engine = get_chat_engine()
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_json()
            message = data.get("message", "")
            user_id = data.get("user_id", 1)  # Would get from auth
            
            # Stream response
            async for chunk in chat_engine.stream_chat(
                message=message,
                user_id=user_id,
                conversation_id=conversation_id,
            ):
                await websocket.send_json({
                    "type": "chunk",
                    "content": chunk,
                })
            
            # Send completion
            await websocket.send_json({
                "type": "done",
                "conversation_id": conversation_id,
            })
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for conversation {conversation_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1011)

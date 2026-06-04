"""
Conversation Memory Manager

Manages conversation history and long-term memory for chat.
"""
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import json

from app.core.logging import get_logger
from app.core.redis import redis_client

logger = get_logger(__name__)


class ConversationMemoryManager:
    """
    Manages conversation memory with Redis caching and DB persistence.
    
    Handles:
    - Short-term conversation history
    - Long-term user preferences
    - Context across sessions
    """
    
    HISTORY_TTL = 60 * 60 * 24  # 24 hours
    MAX_HISTORY_LENGTH = 50
    
    def __init__(self):
        """Initialize memory manager."""
        self._conversation_counters: Dict[int, int] = {}
    
    async def create_conversation(self, user_id: int) -> int:
        """
        Create a new conversation.
        
        Args:
            user_id: User ID
            
        Returns:
            New conversation ID
        """
        # In production, this would create a DB record
        # For now, use a simple counter
        import random
        conversation_id = random.randint(10000, 99999)
        
        # Initialize in Redis
        key = f"conversation:{conversation_id}"
        await redis_client.set_json(key, {
            "id": conversation_id,
            "user_id": user_id,
            "created_at": datetime.utcnow().isoformat(),
            "messages": [],
        }, expire=self.HISTORY_TTL)
        
        logger.info(f"Created conversation {conversation_id} for user {user_id}")
        
        return conversation_id
    
    async def get_history(
        self,
        conversation_id: int,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history.
        
        Args:
            conversation_id: Conversation ID
            limit: Maximum messages to return
            
        Returns:
            List of messages
        """
        key = f"conversation:{conversation_id}"
        data = await redis_client.get_json(key)
        
        if not data:
            return []
        
        messages = data.get("messages", [])
        
        # Return last N messages
        return messages[-limit:]
    
    async def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Add a message to conversation history.
        
        Args:
            conversation_id: Conversation ID
            role: Message role (user, assistant, system)
            content: Message content
            metadata: Optional metadata
        """
        key = f"conversation:{conversation_id}"
        data = await redis_client.get_json(key)
        
        if not data:
            # Create if doesn't exist
            data = {
                "id": conversation_id,
                "messages": [],
                "created_at": datetime.utcnow().isoformat(),
            }
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        if metadata:
            message["metadata"] = metadata
        
        data["messages"].append(message)
        
        # Trim to max length
        if len(data["messages"]) > self.MAX_HISTORY_LENGTH:
            data["messages"] = data["messages"][-self.MAX_HISTORY_LENGTH:]
        
        await redis_client.set_json(key, data, expire=self.HISTORY_TTL)
    
    async def get_user_context(self, user_id: int) -> Dict[str, Any]:
        """
        Get user's long-term context and preferences.
        
        Args:
            user_id: User ID
            
        Returns:
            User context dictionary
        """
        key = f"user_context:{user_id}"
        context = await redis_client.get_json(key)
        
        return context or {
            "preferences": {},
            "recent_products": [],
            "favorite_styles": [],
            "size_info": {},
        }
    
    async def update_user_context(
        self,
        user_id: int,
        updates: Dict[str, Any]
    ) -> None:
        """
        Update user's context.
        
        Args:
            user_id: User ID
            updates: Context updates to apply
        """
        context = await self.get_user_context(user_id)
        
        # Merge updates
        for key, value in updates.items():
            if key in context and isinstance(context[key], list):
                # Append to lists
                if isinstance(value, list):
                    context[key].extend(value)
                else:
                    context[key].append(value)
                # Keep limited size
                context[key] = context[key][-50:]
            elif key in context and isinstance(context[key], dict):
                # Merge dicts
                context[key].update(value)
            else:
                context[key] = value
        
        key = f"user_context:{user_id}"
        await redis_client.set_json(key, context, expire=60 * 60 * 24 * 30)  # 30 days
    
    async def extract_preferences(
        self,
        conversation_id: int,
        llm_extractor: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Extract user preferences from conversation.
        
        Args:
            conversation_id: Conversation ID
            llm_extractor: Optional LLM for extraction
            
        Returns:
            Extracted preferences
        """
        history = await self.get_history(conversation_id)
        
        if not history:
            return {}
        
        # Simple rule-based extraction
        preferences = {
            "mentioned_colors": [],
            "mentioned_styles": [],
            "budget_mentioned": None,
            "occasions": [],
        }
        
        color_keywords = ["blue", "red", "black", "white", "green", "pink", "navy", "beige"]
        style_keywords = ["casual", "formal", "bohemian", "minimalist", "classic", "modern"]
        occasion_keywords = ["work", "party", "date", "wedding", "casual", "interview"]
        
        for msg in history:
            if msg.get("role") != "user":
                continue
            
            content = msg.get("content", "").lower()
            
            # Extract colors
            for color in color_keywords:
                if color in content and color not in preferences["mentioned_colors"]:
                    preferences["mentioned_colors"].append(color)
            
            # Extract styles
            for style in style_keywords:
                if style in content and style not in preferences["mentioned_styles"]:
                    preferences["mentioned_styles"].append(style)
            
            # Extract occasions
            for occasion in occasion_keywords:
                if occasion in content and occasion not in preferences["occasions"]:
                    preferences["occasions"].append(occasion)
            
            # Simple budget detection
            if "$" in content or "budget" in content:
                import re
                budget_match = re.search(r'\$(\d+)', content)
                if budget_match:
                    preferences["budget_mentioned"] = int(budget_match.group(1))
        
        return preferences
    
    async def clear_conversation(self, conversation_id: int) -> bool:
        """
        Clear conversation history.
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            True if cleared
        """
        key = f"conversation:{conversation_id}"
        result = await redis_client.delete(key)
        return result > 0
    
    async def get_conversation_summary(
        self,
        conversation_id: int
    ) -> Optional[str]:
        """
        Get or generate conversation summary.
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            Summary text
        """
        key = f"conversation:{conversation_id}"
        data = await redis_client.get_json(key)
        
        if not data:
            return None
        
        # Check for cached summary
        if "summary" in data:
            return data["summary"]
        
        # Generate simple summary
        messages = data.get("messages", [])
        if not messages:
            return "No conversation history."
        
        user_messages = [m["content"] for m in messages if m["role"] == "user"]
        
        if not user_messages:
            return "No user messages."
        
        # Simple summary
        topics = []
        for msg in user_messages[:5]:
            words = msg.split()[:10]
            topics.append(" ".join(words))
        
        summary = f"Discussed: {'; '.join(topics[:3])}"
        
        return summary
    
    async def archive_conversation(
        self,
        conversation_id: int
    ) -> None:
        """
        Archive conversation for long-term storage.
        
        Args:
            conversation_id: Conversation ID
        """
        key = f"conversation:{conversation_id}"
        data = await redis_client.get_json(key)
        
        if not data:
            return
        
        # In production, this would save to database
        # For now, just mark as archived
        data["status"] = "archived"
        data["archived_at"] = datetime.utcnow().isoformat()
        
        archive_key = f"archived_conversation:{conversation_id}"
        await redis_client.set_json(archive_key, data)
        
        # Clear from active
        await redis_client.delete(key)
        
        logger.info(f"Archived conversation {conversation_id}")

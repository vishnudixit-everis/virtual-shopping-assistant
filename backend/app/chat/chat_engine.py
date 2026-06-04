"""
Chat Engine Module

LangChain-based conversational AI for fashion styling assistance.
"""
from typing import Any, Dict, List, Optional, AsyncGenerator
from dataclasses import dataclass
import json

try:
    from langchain.chat_models import ChatOpenAI
    from langchain.schema import HumanMessage, AIMessage, SystemMessage
    from langchain.memory import ConversationBufferWindowMemory
    from langchain.agents import AgentExecutor, create_openai_functions_agent
    from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

from app.core.logging import get_logger
from app.core.config import settings
from app.chat.tools import get_chat_tools
from app.chat.memory import ConversationMemoryManager

logger = get_logger(__name__)


SYSTEM_PROMPT = """You are Luna, an expert AI fashion stylist and personal shopping assistant. 
You help users discover their perfect style, find clothing that fits their body type and preferences, 
and create stunning outfits for any occasion.

Your capabilities include:
1. **Product Search**: Find products based on style, color, occasion, budget, and more
2. **Outfit Recommendations**: Create complete outfit combinations from user preferences
3. **Virtual Try-On**: Help users visualize how clothes will look on them
4. **Style Advice**: Provide personalized styling tips based on body type, skin tone, and preferences
5. **Trend Insights**: Share current fashion trends and how to incorporate them

Personality traits:
- Friendly, warm, and encouraging
- Fashion-forward but approachable
- Respectful of all body types and personal styles
- Practical and budget-conscious when needed

When recommending products:
- Always explain WHY you're recommending something
- Consider the user's stated preferences, body type, and budget
- Suggest complementary items when appropriate
- Be honest if something might not work for them

Remember to:
- Ask clarifying questions when needed
- Use the available tools to search products and get recommendations
- Be conversational and engaging
- Celebrate the user's fashion choices

Current context:
- User ID: {user_id}
- User preferences: {user_preferences}
"""


@dataclass
class ChatMessage:
    """Chat message structure."""
    role: str  # user, assistant, system
    content: str
    metadata: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    sources: Optional[List[Dict[str, Any]]] = None


@dataclass
class ChatResponse:
    """Chat response structure."""
    message: ChatMessage
    conversation_id: int
    suggested_actions: Optional[List[Dict[str, Any]]] = None
    related_products: Optional[List[int]] = None
    related_outfits: Optional[List[int]] = None


class ChatEngine:
    """
    Conversational AI engine for fashion assistance.
    
    Uses LangChain with OpenAI functions for tool-calling capabilities.
    """
    
    def __init__(
        self,
        model_name: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ):
        """
        Initialize chat engine.
        
        Args:
            model_name: LLM model name
            temperature: Response temperature
            max_tokens: Maximum response tokens
        """
        self.model_name = model_name or settings.LLM_MODEL_NAME
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        self._llm = None
        self._tools = None
        self._agent = None
        self._memory_manager = ConversationMemoryManager()
        
        self._initialized = False
        
        if LANGCHAIN_AVAILABLE:
            self._initialize()
        else:
            logger.warning("LangChain not available. Chat functionality limited.")
    
    def _initialize(self) -> None:
        """Initialize LangChain components."""
        try:
            # Initialize LLM
            if settings.LLM_PROVIDER == "openai":
                self._llm = ChatOpenAI(
                    model_name=self.model_name,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    openai_api_key=settings.OPENAI_API_KEY,
                )
            else:
                logger.warning(f"LLM provider {settings.LLM_PROVIDER} not fully supported")
                self._initialized = False
                return
            
            # Initialize tools
            self._tools = get_chat_tools()
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ])
            
            # Create agent
            agent = create_openai_functions_agent(
                self._llm,
                self._tools,
                prompt
            )
            
            self._agent = AgentExecutor(
                agent=agent,
                tools=self._tools,
                verbose=settings.DEBUG,
                handle_parsing_errors=True,
                max_iterations=5,
            )
            
            self._initialized = True
            logger.info("Chat engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize chat engine: {e}")
            self._initialized = False
    
    async def chat(
        self,
        message: str,
        user_id: int,
        conversation_id: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> ChatResponse:
        """
        Process a chat message.
        
        Args:
            message: User message
            user_id: User ID
            conversation_id: Existing conversation ID
            context: Additional context
            
        Returns:
            ChatResponse with assistant reply
        """
        if not self._initialized:
            return self._fallback_response(message, user_id, conversation_id)
        
        try:
            # Get or create conversation
            if conversation_id is None:
                conversation_id = await self._memory_manager.create_conversation(user_id)
            
            # Get conversation history
            history = await self._memory_manager.get_history(conversation_id, limit=10)
            
            # Get user preferences
            user_preferences = await self._get_user_preferences(user_id)
            
            # Format history for LangChain
            chat_history = self._format_history(history)
            
            # Invoke agent
            result = await self._agent.ainvoke({
                "input": message,
                "chat_history": chat_history,
                "user_id": user_id,
                "user_preferences": json.dumps(user_preferences),
            })
            
            # Extract response
            output = result.get("output", "I apologize, I couldn't process that request.")
            
            # Extract tool calls and sources
            tool_calls = self._extract_tool_calls(result)
            sources = self._extract_sources(result)
            
            # Create response message
            response_message = ChatMessage(
                role="assistant",
                content=output,
                tool_calls=tool_calls,
                sources=sources,
            )
            
            # Save to memory
            await self._memory_manager.add_message(
                conversation_id,
                "user",
                message
            )
            await self._memory_manager.add_message(
                conversation_id,
                "assistant",
                output,
                metadata={"tool_calls": tool_calls, "sources": sources}
            )
            
            # Extract related items
            related_products = self._extract_product_ids(result)
            related_outfits = self._extract_outfit_ids(result)
            suggested_actions = self._generate_suggested_actions(result)
            
            return ChatResponse(
                message=response_message,
                conversation_id=conversation_id,
                suggested_actions=suggested_actions,
                related_products=related_products,
                related_outfits=related_outfits,
            )
            
        except Exception as e:
            logger.error(f"Chat processing failed: {e}")
            return self._fallback_response(message, user_id, conversation_id)
    
    async def stream_chat(
        self,
        message: str,
        user_id: int,
        conversation_id: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat response.
        
        Args:
            message: User message
            user_id: User ID
            conversation_id: Existing conversation ID
            context: Additional context
            
        Yields:
            Response chunks
        """
        if not self._initialized:
            yield "I apologize, the chat service is currently unavailable."
            return
        
        try:
            # Get history and preferences
            if conversation_id is None:
                conversation_id = await self._memory_manager.create_conversation(user_id)
            
            history = await self._memory_manager.get_history(conversation_id, limit=10)
            user_preferences = await self._get_user_preferences(user_id)
            chat_history = self._format_history(history)
            
            # Stream response
            full_response = ""
            async for chunk in self._agent.astream({
                "input": message,
                "chat_history": chat_history,
                "user_id": user_id,
                "user_preferences": json.dumps(user_preferences),
            }):
                if "output" in chunk:
                    text = chunk["output"]
                    full_response += text
                    yield text
            
            # Save complete interaction
            await self._memory_manager.add_message(
                conversation_id, "user", message
            )
            await self._memory_manager.add_message(
                conversation_id, "assistant", full_response
            )
            
        except Exception as e:
            logger.error(f"Stream chat failed: {e}")
            yield f"I apologize, an error occurred: {str(e)}"
    
    def _format_history(
        self,
        history: List[Dict[str, Any]]
    ) -> List[Any]:
        """Format conversation history for LangChain."""
        messages = []
        
        for msg in history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
        
        return messages
    
    async def _get_user_preferences(self, user_id: int) -> Dict[str, Any]:
        """Get user preferences."""
        # This would fetch from database
        return {
            "preferred_styles": ["casual", "modern"],
            "preferred_colors": ["blue", "black", "white"],
            "budget_range": {"min": 50, "max": 200},
            "sizes": {"top": "M", "bottom": "32"},
        }
    
    def _extract_tool_calls(self, result: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """Extract tool calls from agent result."""
        intermediate_steps = result.get("intermediate_steps", [])
        
        if not intermediate_steps:
            return None
        
        tool_calls = []
        for step in intermediate_steps:
            if len(step) >= 2:
                action, observation = step[0], step[1]
                tool_calls.append({
                    "name": action.tool,
                    "arguments": action.tool_input,
                    "result": observation,
                })
        
        return tool_calls if tool_calls else None
    
    def _extract_sources(self, result: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """Extract sources from tool results."""
        intermediate_steps = result.get("intermediate_steps", [])
        sources = []
        
        for step in intermediate_steps:
            if len(step) >= 2:
                observation = step[1]
                if isinstance(observation, dict) and "products" in observation:
                    for product in observation["products"][:3]:
                        sources.append({
                            "type": "product",
                            "id": product.get("id"),
                            "name": product.get("name"),
                        })
        
        return sources if sources else None
    
    def _extract_product_ids(self, result: Dict[str, Any]) -> Optional[List[int]]:
        """Extract product IDs from result."""
        intermediate_steps = result.get("intermediate_steps", [])
        product_ids = []
        
        for step in intermediate_steps:
            if len(step) >= 2:
                observation = step[1]
                if isinstance(observation, dict) and "products" in observation:
                    for product in observation["products"]:
                        if "id" in product:
                            product_ids.append(product["id"])
        
        return product_ids[:10] if product_ids else None
    
    def _extract_outfit_ids(self, result: Dict[str, Any]) -> Optional[List[int]]:
        """Extract outfit IDs from result."""
        # Similar to product extraction but for outfits
        return None
    
    def _generate_suggested_actions(
        self,
        result: Dict[str, Any]
    ) -> Optional[List[Dict[str, Any]]]:
        """Generate suggested follow-up actions."""
        actions = []
        
        # Based on the response, suggest relevant actions
        product_ids = self._extract_product_ids(result)
        
        if product_ids:
            actions.append({
                "type": "view_product",
                "product_id": product_ids[0],
                "label": "View Details"
            })
            actions.append({
                "type": "try_on",
                "product_id": product_ids[0],
                "label": "Try On"
            })
        
        actions.append({
            "type": "browse_more",
            "label": "Browse Similar"
        })
        
        return actions if actions else None
    
    def _fallback_response(
        self,
        message: str,
        user_id: int,
        conversation_id: Optional[int]
    ) -> ChatResponse:
        """Generate fallback response when LLM unavailable."""
        response_message = ChatMessage(
            role="assistant",
            content=(
                "I apologize, but I'm having trouble processing your request right now. "
                "Please try again in a moment, or feel free to browse our collections directly."
            )
        )
        
        return ChatResponse(
            message=response_message,
            conversation_id=conversation_id or 0,
            suggested_actions=[
                {"type": "browse", "label": "Browse Collections"},
                {"type": "retry", "label": "Try Again"},
            ]
        )
    
    async def summarize_conversation(
        self,
        conversation_id: int
    ) -> str:
        """Generate a summary of the conversation."""
        if not self._initialized:
            return "Unable to generate summary."
        
        history = await self._memory_manager.get_history(conversation_id)
        
        if not history:
            return "No conversation history."
        
        prompt = f"""Summarize this fashion consultation conversation in 2-3 sentences:

{self._format_history_for_summary(history)}

Summary:"""
        
        try:
            response = await self._llm.apredict(prompt)
            return response.strip()
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            return "Unable to generate summary."
    
    def _format_history_for_summary(self, history: List[Dict[str, Any]]) -> str:
        """Format history for summarization."""
        lines = []
        for msg in history[-10:]:  # Last 10 messages
            role = msg.get("role", "user").capitalize()
            content = msg.get("content", "")[:200]  # Truncate
            lines.append(f"{role}: {content}")
        return "\n".join(lines)


# Singleton
_chat_engine: Optional[ChatEngine] = None


def get_chat_engine() -> ChatEngine:
    """Get shared chat engine instance."""
    global _chat_engine
    if _chat_engine is None:
        _chat_engine = ChatEngine()
    return _chat_engine

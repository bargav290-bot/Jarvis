"""Conversation skill for general dialogue"""

from typing import Dict, Any, Optional, List
from .base_skill import BaseSkill
from ..core.brain import Brain
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class ConversationSkill(BaseSkill):
    """Handles general conversation"""
    
    @property
    def name(self) -> str:
        return "conversation"
    
    @property
    def description(self) -> str:
        return "General conversation and Q&A"
    
    def _initialize(self):
        """Initialize conversation skill"""
        self.brain = Brain(config=self.config)
        self.personality = self.skill_config.get("personality", "helpful")
        self.tone = self.skill_config.get("tone", "professional")
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle conversation intents"""
        return intent == "conversation" or intent == "general"
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute conversation"""
        text = entities.get("text", "")
        
        # Build system prompt with personality
        system_prompt = f"""You are Jarvis, a helpful AI assistant. 
        Personality: {self.personality}
        Tone: {self.tone}
        Be concise, helpful, and professional."""
        
        # Get context from memory if available
        context_messages = None
        if self.memory and self.skill_config.get("use_memory", True):
            context_messages = self.memory.get_context()
        
        try:
            response = self.brain.think(
                prompt=text,
                system_prompt=system_prompt,
                context=context_messages
            )
            return response
        except Exception as e:
            logger.error(f"Conversation error: {e}")
            return "I'm sorry, I'm having trouble processing that right now."
    
    def get_keywords(self) -> List[str]:
        return ["hello", "hi", "hey", "what", "how", "why", "tell me", "explain"]
    
    def get_intents(self) -> List[str]:
        return ["conversation", "general"]


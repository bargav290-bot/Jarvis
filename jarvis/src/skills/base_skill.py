"""Base class for all Jarvis skills"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from ..core.config import get_config
from ..core.memory import Memory
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class BaseSkill(ABC):
    """Abstract base class for all skills"""
    
    def __init__(self, config=None, memory: Optional[Memory] = None):
        """Initialize skill
        
        Args:
            config: Configuration object (default: get_config())
            memory: Memory instance for context
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.memory = memory
        self.skill_config = config.get_skill_config(self.name)
        self.enabled = config.is_skill_enabled(self.name)
        
        if self.enabled:
            self._initialize()
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Skill name"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Skill description"""
        pass
    
    def _initialize(self):
        """Initialize skill-specific resources (override in subclasses)"""
        pass
    
    @abstractmethod
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Check if this skill can handle the given intent
        
        Args:
            intent: Detected intent
            entities: Extracted entities
        
        Returns:
            True if skill can handle the request
        """
        pass
    
    @abstractmethod
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute the skill
        
        Args:
            intent: Detected intent
            entities: Extracted entities
            context: Additional context
        
        Returns:
            Response text
        """
        pass
    
    def get_keywords(self) -> List[str]:
        """Get keywords that trigger this skill (override in subclasses)
        
        Returns:
            List of keywords
        """
        return []
    
    def get_intents(self) -> List[str]:
        """Get intents this skill handles (override in subclasses)
        
        Returns:
            List of intent names
        """
        return []


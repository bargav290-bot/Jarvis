"""Command router for intent detection and skill routing"""

from typing import Dict, Any, List, Optional, Tuple
from ..skills.base_skill import BaseSkill
from ..core.brain import Brain
from ..core.memory import Memory
from ..core.config import get_config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class CommandRouter:
    """Routes commands to appropriate skills"""
    
    def __init__(self, brain: Brain, memory: Memory, config=None):
        """Initialize command router
        
        Args:
            brain: Brain instance for AI reasoning
            memory: Memory instance for context
            config: Configuration object (default: get_config())
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.brain = brain
        self.memory = memory
        self.skills: List[BaseSkill] = []
        self._load_skills()
    
    def _load_skills(self):
        """Load all available skills"""
        skill_modules = [
            ("conversation", "ConversationSkill"),
            ("web_search", "WebSearchSkill"),
            ("smart_home", "SmartHomeSkill"),
            ("system_control", "SystemControlSkill"),
            ("calendar", "CalendarSkill"),
            ("weather", "WeatherSkill"),
            ("email", "EmailSkill"),
            ("file_manager", "FileManagerSkill"),
            ("media", "MediaSkill"),
        ]
        
        for module_name, class_name in skill_modules:
            try:
                module = __import__(f"..skills.{module_name}", fromlist=[class_name], level=2)
                skill_class = getattr(module, class_name)
                skill = skill_class(config=self.config, memory=self.memory)
                if skill.enabled:
                    self.skills.append(skill)
                    logger.info(f"Loaded skill: {skill.name}")
            except Exception as e:
                logger.warning(f"Could not load skill {module_name}.{class_name}: {e}")
    
    def register_skill(self, skill: BaseSkill):
        """Register a custom skill
        
        Args:
            skill: Skill instance to register
        """
        if skill.enabled:
            self.skills.append(skill)
            logger.info(f"Registered skill: {skill.name}")
    
    def detect_intent(self, text: str) -> Tuple[str, Dict[str, Any]]:
        """Detect intent and extract entities from text
        
        Args:
            text: User input text
        
        Returns:
            Tuple of (intent, entities)
        """
        # First, try to match against skill keywords
        text_lower = text.lower()
        
        for skill in self.skills:
            keywords = skill.get_keywords()
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    intent = skill.get_intents()[0] if skill.get_intents() else "general"
                    entities = self._extract_entities(text, skill)
                    return intent, entities
        
        # Use AI to detect intent if no keyword match
        try:
            intent_prompt = f"""Analyze this user request and determine the intent and key information.

User request: "{text}"

Available intents:
- conversation: General conversation, questions, greetings
- web_search: Searching the web, looking up information
- smart_home: Controlling smart home devices (lights, thermostat, etc.)
- system_control: Running apps, executing commands, system operations
- calendar: Managing calendar, events, reminders
- weather: Weather information and forecasts
- email: Reading, sending, managing emails
- file_manager: File operations, searching files
- media: Playing music, controlling media

Respond in this format:
INTENT: <intent_name>
ENTITIES: <key information as JSON>

Example:
INTENT: smart_home
ENTITIES: {{"action": "turn on", "device": "living room lights"}}
"""
            
            response = self.brain.think(intent_prompt, max_tokens=200)
            
            # Parse response
            intent = "conversation"  # default
            entities = {}
            
            for line in response.split('\n'):
                if line.startswith('INTENT:'):
                    intent = line.split(':', 1)[1].strip().lower()
                elif line.startswith('ENTITIES:'):
                    import json
                    try:
                        entities_str = line.split(':', 1)[1].strip()
                        entities = json.loads(entities_str)
                    except:
                        pass
            
            return intent, entities
        
        except Exception as e:
            logger.error(f"Intent detection error: {e}")
            return "conversation", {}
    
    def _extract_entities(self, text: str, skill: BaseSkill) -> Dict[str, Any]:
        """Extract entities from text for a specific skill
        
        Args:
            text: User input text
            skill: Skill instance
        
        Returns:
            Dictionary of extracted entities
        """
        # Simple entity extraction - can be enhanced with NLP
        entities = {"text": text}
        
        # Extract common patterns
        text_lower = text.lower()
        
        # Device names
        if "light" in text_lower or "lamp" in text_lower:
            entities["device_type"] = "light"
        if "thermostat" in text_lower or "temperature" in text_lower:
            entities["device_type"] = "thermostat"
        
        # Actions
        if any(word in text_lower for word in ["turn on", "switch on", "enable", "start"]):
            entities["action"] = "turn_on"
        elif any(word in text_lower for word in ["turn off", "switch off", "disable", "stop"]):
            entities["action"] = "turn_off"
        elif "set" in text_lower or "change" in text_lower:
            entities["action"] = "set"
        
        return entities
    
    def route(self, text: str) -> str:
        """Route a command to the appropriate skill
        
        Args:
            text: User input text
        
        Returns:
            Response from skill
        """
        # Add to memory context
        self.memory.add_to_context("user", text)
        
        # Detect intent
        intent, entities = self.detect_intent(text)
        logger.info(f"Detected intent: {intent}, entities: {entities}")
        
        # Find matching skill
        for skill in self.skills:
            if skill.can_handle(intent, entities):
                try:
                    context = {
                        "intent": intent,
                        "entities": entities,
                        "memory": self.memory
                    }
                    response = skill.execute(intent, entities, context)
                    
                    # Add response to memory
                    self.memory.add_to_context("assistant", response)
                    
                    return response
                except Exception as e:
                    logger.error(f"Skill {skill.name} execution error: {e}")
                    return f"I encountered an error while handling that request: {str(e)}"
        
        # No skill matched, use conversation skill or brain directly
        conversation_skill = next((s for s in self.skills if s.name == "conversation"), None)
        if conversation_skill:
            try:
                response = conversation_skill.execute(intent, entities)
                self.memory.add_to_context("assistant", response)
                return response
            except Exception as e:
                logger.error(f"Conversation skill error: {e}")
        
        # Fallback to direct brain response
        try:
            context_messages = self.memory.get_context()
            response = self.brain.think(text, context=context_messages)
            self.memory.add_to_context("assistant", response)
            return response
        except Exception as e:
            logger.error(f"Brain response error: {e}")
            return "I'm sorry, I encountered an error processing your request."


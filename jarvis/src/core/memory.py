"""Memory system for user preferences and conversation context"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from .config import get_config


class Memory:
    """Memory management for Jarvis"""
    
    def __init__(self, config=None):
        """Initialize memory system
        
        Args:
            config: Configuration object (default: get_config())
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.memory_path = config.memory_path
        self.memory_path.mkdir(parents=True, exist_ok=True)
        
        self.max_context_length = config.get("memory.max_context_length", 10)
        self.persist_preferences = config.get("memory.persist_preferences", True)
        
        # In-memory storage
        self.conversation_context: List[Dict[str, str]] = []
        self.preferences: Dict[str, Any] = {}
        self.user_data: Dict[str, Any] = {}
        
        # Load persisted data
        self._load_memory()
    
    def _load_memory(self):
        """Load persisted memory from disk"""
        storage_type = self.config.get("memory.storage_type", "json")
        
        if storage_type == "json":
            # Load preferences
            prefs_file = self.memory_path / "preferences.json"
            if prefs_file.exists():
                try:
                    with open(prefs_file, 'r', encoding='utf-8') as f:
                        self.preferences = json.load(f)
                except Exception as e:
                    print(f"Warning: Could not load preferences: {e}")
            
            # Load user data
            user_file = self.memory_path / "user_data.json"
            if user_file.exists():
                try:
                    with open(user_file, 'r', encoding='utf-8') as f:
                        self.user_data = json.load(f)
                except Exception as e:
                    print(f"Warning: Could not load user data: {e}")
    
    def _save_memory(self):
        """Save memory to disk"""
        if not self.persist_preferences:
            return
        
        storage_type = self.config.get("memory.storage_type", "json")
        
        if storage_type == "json":
            # Save preferences
            prefs_file = self.memory_path / "preferences.json"
            try:
                with open(prefs_file, 'w', encoding='utf-8') as f:
                    json.dump(self.preferences, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"Warning: Could not save preferences: {e}")
            
            # Save user data
            user_file = self.memory_path / "user_data.json"
            try:
                with open(user_file, 'w', encoding='utf-8') as f:
                    json.dump(self.user_data, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"Warning: Could not save user data: {e}")
    
    def add_to_context(self, role: str, content: str):
        """Add a message to conversation context
        
        Args:
            role: 'user' or 'assistant'
            content: Message content
        """
        self.conversation_context.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only recent messages
        if len(self.conversation_context) > self.max_context_length:
            self.conversation_context = self.conversation_context[-self.max_context_length:]
    
    def get_context(self) -> List[Dict[str, str]]:
        """Get conversation context
        
        Returns:
            List of conversation messages
        """
        # Return only role and content for LLM
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in self.conversation_context
        ]
    
    def clear_context(self):
        """Clear conversation context"""
        self.conversation_context = []
    
    def set_preference(self, key: str, value: Any):
        """Set a user preference
        
        Args:
            key: Preference key
            value: Preference value
        """
        self.preferences[key] = value
        self._save_memory()
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """Get a user preference
        
        Args:
            key: Preference key
            default: Default value if not found
        
        Returns:
            Preference value or default
        """
        return self.preferences.get(key, default)
    
    def set_user_data(self, key: str, value: Any):
        """Set user data
        
        Args:
            key: Data key
            value: Data value
        """
        self.user_data[key] = value
        self._save_memory()
    
    def get_user_data(self, key: str, default: Any = None) -> Any:
        """Get user data
        
        Args:
            key: Data key
            default: Default value if not found
        
        Returns:
            Data value or default
        """
        return self.user_data.get(key, default)
    
    def remember(self, fact: str, category: str = "general"):
        """Remember a fact about the user
        
        Args:
            fact: Fact to remember
            category: Category of the fact
        """
        if "facts" not in self.user_data:
            self.user_data["facts"] = {}
        
        if category not in self.user_data["facts"]:
            self.user_data["facts"][category] = []
        
        self.user_data["facts"][category].append({
            "fact": fact,
            "timestamp": datetime.now().isoformat()
        })
        
        self._save_memory()
    
    def get_facts(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get remembered facts
        
        Args:
            category: Optional category filter
        
        Returns:
            List of facts
        """
        if "facts" not in self.user_data:
            return []
        
        if category:
            return self.user_data["facts"].get(category, [])
        
        # Return all facts
        all_facts = []
        for cat_facts in self.user_data["facts"].values():
            all_facts.extend(cat_facts)
        
        return all_facts


"""Configuration management for Jarvis"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv


class Config:
    """Centralized configuration manager"""
    
    def __init__(self, config_dir: Optional[str] = None):
        """Initialize configuration manager
        
        Args:
            config_dir: Directory containing config files (default: config/)
        """
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent / "config"
        else:
            config_dir = Path(config_dir)
        
        self.config_dir = config_dir
        self.root_dir = config_dir.parent
        
        # Load environment variables
        env_file = self.root_dir / ".env"
        if env_file.exists():
            load_dotenv(env_file)
        
        # Load main config
        config_file = self.config_dir / "config.yaml"
        self._config = self._load_yaml(config_file) if config_file.exists() else {}
        
        # Load skills config
        skills_config_file = self.config_dir / "skills_config.yaml"
        self._skills_config = self._load_yaml(skills_config_file) if skills_config_file.exists() else {}
        
        # Override with environment variables
        self._override_with_env()
    
    def _load_yaml(self, file_path: Path) -> Dict[str, Any]:
        """Load YAML configuration file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Warning: Could not load {file_path}: {e}")
            return {}
    
    def _override_with_env(self):
        """Override config values with environment variables"""
        # OpenAI
        if os.getenv("OPENAI_API_KEY"):
            if "ai" not in self._config:
                self._config["ai"] = {}
            if "openai" not in self._config["ai"]:
                self._config["ai"]["openai"] = {}
            self._config["ai"]["openai"]["api_key"] = os.getenv("OPENAI_API_KEY")
        
        if os.getenv("OPENAI_MODEL"):
            if "ai" not in self._config:
                self._config["ai"] = {}
            if "openai" not in self._config["ai"]:
                self._config["ai"]["openai"] = {}
            self._config["ai"]["openai"]["model"] = os.getenv("OPENAI_MODEL")
        
        # Local LLM
        if os.getenv("OLLAMA_BASE_URL"):
            if "ai" not in self._config:
                self._config["ai"] = {}
            if "local" not in self._config["ai"]:
                self._config["ai"]["local"] = {}
            self._config["ai"]["local"]["base_url"] = os.getenv("OLLAMA_BASE_URL")
        
        if os.getenv("OLLAMA_MODEL"):
            if "ai" not in self._config:
                self._config["ai"] = {}
            if "local" not in self._config["ai"]:
                self._config["ai"]["local"] = {}
            self._config["ai"]["local"]["model"] = os.getenv("OLLAMA_MODEL")
        
        # Home Assistant
        if os.getenv("HOME_ASSISTANT_URL"):
            if "smart_home" not in self._config:
                self._config["smart_home"] = {}
            if "home_assistant" not in self._config["smart_home"]:
                self._config["smart_home"]["home_assistant"] = {}
            self._config["smart_home"]["home_assistant"]["url"] = os.getenv("HOME_ASSISTANT_URL")
        
        if os.getenv("HOME_ASSISTANT_TOKEN"):
            if "smart_home" not in self._config:
                self._config["smart_home"] = {}
            if "home_assistant" not in self._config["smart_home"]:
                self._config["smart_home"]["home_assistant"] = {}
            self._config["smart_home"]["home_assistant"]["token"] = os.getenv("HOME_ASSISTANT_TOKEN")
        
        # MQTT
        if os.getenv("MQTT_BROKER_HOST"):
            if "smart_home" not in self._config:
                self._config["smart_home"] = {}
            if "mqtt" not in self._config["smart_home"]:
                self._config["smart_home"]["mqtt"] = {}
            self._config["smart_home"]["mqtt"]["broker_host"] = os.getenv("MQTT_BROKER_HOST")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation
        
        Args:
            key_path: Dot-separated path (e.g., 'ai.openai.model')
            default: Default value if key not found
        
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self._config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_skill_config(self, skill_name: str) -> Dict[str, Any]:
        """Get configuration for a specific skill
        
        Args:
            skill_name: Name of the skill
        
        Returns:
            Skill configuration dictionary
        """
        return self._skills_config.get(skill_name, {})
    
    def is_skill_enabled(self, skill_name: str) -> bool:
        """Check if a skill is enabled
        
        Args:
            skill_name: Name of the skill
        
        Returns:
            True if skill is enabled
        """
        enabled_skills = self.get("skills.enabled", [])
        disabled_skills = self.get("skills.disabled", [])
        
        if skill_name in disabled_skills:
            return False
        
        return skill_name in enabled_skills if enabled_skills else True
    
    @property
    def root_path(self) -> Path:
        """Get root directory path"""
        return self.root_dir
    
    @property
    def data_path(self) -> Path:
        """Get data directory path"""
        return self.root_dir / "data"
    
    @property
    def memory_path(self) -> Path:
        """Get memory storage path"""
        memory_dir = Path(self.get("memory.storage_path", "data/memory"))
        if not memory_dir.is_absolute():
            memory_dir = self.root_dir / memory_dir
        return memory_dir


# Global config instance
_config_instance: Optional[Config] = None


def get_config() -> Config:
    """Get global configuration instance"""
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance


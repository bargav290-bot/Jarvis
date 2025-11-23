"""System control skill for OS automation"""

import subprocess
import platform
import os
from typing import Dict, Any, Optional, List

from .base_skill import BaseSkill
from ..utils.security import SecurityManager
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class SystemControlSkill(BaseSkill):
    """Handles system control and automation"""
    
    @property
    def name(self) -> str:
        return "system_control"
    
    @property
    def description(self) -> str:
        return "System control and application automation"
    
    def _initialize(self):
        """Initialize system control skill"""
        self.security = SecurityManager(config=self.config)
        self.allowed_apps = self.skill_config.get("allowed_apps", [])
        self.require_confirmation = self.skill_config.get("require_confirmation", False)
        self.os_type = platform.system().lower()
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle system control intents"""
        if intent == "system_control":
            return True
        
        text = entities.get("text", "").lower()
        system_keywords = ["open", "launch", "start", "run", "execute", "app", "application", "program"]
        return any(keyword in text for keyword in system_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute system control command"""
        text = entities.get("text", "")
        
        # Parse command
        command_type, target = self._parse_command(text)
        
        if not command_type or not target:
            return "What would you like me to do? For example, 'open notepad' or 'launch chrome'."
        
        # Check security
        is_allowed, reason = self.security.validate_command(f"{command_type} {target}")
        if not is_allowed:
            return f"I can't do that: {reason}"
        
        if self.security.requires_confirmation(f"{command_type} {target}"):
            return f"This command requires confirmation: {command_type} {target}"
        
        try:
            if command_type == "open":
                return self._open_application(target)
            elif command_type == "run":
                return self._run_command(target)
            else:
                return f"I don't know how to {command_type} {target}."
        
        except Exception as e:
            logger.error(f"System control error: {e}")
            return f"I encountered an error: {str(e)}"
    
    def _parse_command(self, text: str) -> tuple[Optional[str], Optional[str]]:
        """Parse command to extract type and target"""
        text_lower = text.lower()
        
        command_type = None
        if any(word in text_lower for word in ["open", "launch", "start"]):
            command_type = "open"
        elif any(word in text_lower for word in ["run", "execute"]):
            command_type = "run"
        
        # Extract target application or command
        target = None
        for app in self.allowed_apps:
            if app.lower() in text_lower:
                target = app
                break
        
        # If no app matched, try to extract from common patterns
        if not target:
            # Remove command words
            words = text_lower.split()
            command_words = ["open", "launch", "start", "run", "execute", "the", "a", "an"]
            target_words = [w for w in words if w not in command_words]
            if target_words:
                target = " ".join(target_words)
        
        return command_type, target
    
    def _open_application(self, app_name: str) -> str:
        """Open an application"""
        app_lower = app_name.lower()
        
        # Map common app names to commands
        app_commands = {
            "notepad": "notepad.exe" if self.os_type == "windows" else "gedit",
            "calculator": "calc.exe" if self.os_type == "windows" else "gnome-calculator",
            "chrome": "chrome.exe" if self.os_type == "windows" else "google-chrome",
            "firefox": "firefox.exe" if self.os_type == "windows" else "firefox",
        }
        
        command = app_commands.get(app_lower, app_name)
        
        try:
            if self.os_type == "windows":
                subprocess.Popen(command, shell=True)
            elif self.os_type == "linux":
                subprocess.Popen([command], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif self.os_type == "darwin":  # macOS
                subprocess.Popen(["open", "-a", command])
            else:
                subprocess.Popen([command])
            
            return f"I've opened {app_name}."
        
        except Exception as e:
            logger.error(f"Failed to open {app_name}: {e}")
            return f"I couldn't open {app_name}. It may not be installed or available."
    
    def _run_command(self, command: str) -> str:
        """Run a system command"""
        if not self.security.is_command_allowed(command):
            return f"I'm not allowed to run: {command}"
        
        try:
            if self.os_type == "windows":
                result = subprocess.run(command, shell=True, capture_output=True, 
                                      text=True, timeout=10)
            else:
                result = subprocess.run(command, shell=True, capture_output=True, 
                                      text=True, timeout=10)
            
            if result.returncode == 0:
                output = result.stdout.strip()[:200]  # Limit output length
                return f"Command executed successfully. Output: {output}" if output else "Command executed successfully."
            else:
                error = result.stderr.strip()[:200]
                return f"Command failed: {error}" if error else "Command failed."
        
        except subprocess.TimeoutExpired:
            return "Command timed out."
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            return f"Error executing command: {str(e)}"
    
    def get_keywords(self) -> List[str]:
        return ["open", "launch", "start", "run", "execute", "app"]
    
    def get_intents(self) -> List[str]:
        return ["system_control"]


"""Media playback skill"""

import subprocess
import platform
from typing import Dict, Any, Optional, List

from .base_skill import BaseSkill
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class MediaSkill(BaseSkill):
    """Handles media playback control"""
    
    @property
    def name(self) -> str:
        return "media"
    
    @property
    def description(self) -> str:
        return "Media playback and control"
    
    def _initialize(self):
        """Initialize media skill"""
        self.default_player = self.skill_config.get("default_player", "system")
        self.volume_control = self.skill_config.get("volume_control", True)
        self.os_type = platform.system().lower()
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle media intents"""
        if intent == "media":
            return True
        
        text = entities.get("text", "").lower()
        media_keywords = ["play", "music", "song", "video", "pause", "stop", "volume"]
        return any(keyword in text for keyword in media_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute media control"""
        text = entities.get("text", "")
        text_lower = text.lower()
        
        try:
            if "play" in text_lower:
                return self._play_media(text)
            elif "pause" in text_lower:
                return self._pause_media()
            elif "stop" in text_lower:
                return self._stop_media()
            elif "volume" in text_lower:
                return self._control_volume(text)
            else:
                return "I can control media playback. Try saying 'play music' or 'pause'."
        
        except Exception as e:
            logger.error(f"Media control error: {e}")
            return f"I encountered an error: {str(e)}"
    
    def _play_media(self, text: str) -> str:
        """Play media"""
        # Extract media name if provided
        # For now, just acknowledge
        return "I can play media, but specific media player integration needs to be configured."
    
    def _pause_media(self) -> str:
        """Pause media playback"""
        try:
            if self.os_type == "windows":
                # Send space key to active window (simulates pause)
                subprocess.run(["powershell", "-Command", 
                              "[System.Windows.Forms.SendKeys]::SendWait(' ')"], 
                             capture_output=True)
            elif self.os_type == "linux":
                # Use playerctl if available
                subprocess.run(["playerctl", "pause"], capture_output=True)
            elif self.os_type == "darwin":
                # macOS media keys
                subprocess.run(["osascript", "-e", "tell application \"System Events\" to key code 16"], 
                             capture_output=True)
            
            return "Media paused."
        except Exception as e:
            logger.error(f"Pause error: {e}")
            return "I couldn't pause the media."
    
    def _stop_media(self) -> str:
        """Stop media playback"""
        try:
            if self.os_type == "linux":
                subprocess.run(["playerctl", "stop"], capture_output=True)
            return "Media stopped."
        except Exception as e:
            logger.error(f"Stop error: {e}")
            return "I couldn't stop the media."
    
    def _control_volume(self, text: str) -> str:
        """Control volume"""
        text_lower = text.lower()
        
        if "up" in text_lower or "increase" in text_lower:
            action = "up"
        elif "down" in text_lower or "decrease" in text_lower:
            action = "down"
        else:
            return "Would you like me to turn the volume up or down?"
        
        try:
            if self.os_type == "windows":
                # Use nircmd or similar tool
                pass
            elif self.os_type == "linux":
                # Use amixer or pactl
                if action == "up":
                    subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+5%"], 
                                 capture_output=True)
                else:
                    subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-5%"], 
                                 capture_output=True)
            
            return f"Volume turned {action}."
        except Exception as e:
            logger.error(f"Volume control error: {e}")
            return f"I couldn't adjust the volume."
    
    def get_keywords(self) -> List[str]:
        return ["play", "music", "song", "video", "pause", "stop", "volume"]
    
    def get_intents(self) -> List[str]:
        return ["media"]


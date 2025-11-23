"""Smart home control skill"""

from typing import Dict, Any, Optional, List
import requests

try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False

from .base_skill import BaseSkill
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class SmartHomeSkill(BaseSkill):
    """Handles smart home device control"""
    
    @property
    def name(self) -> str:
        return "smart_home"
    
    @property
    def description(self) -> str:
        return "Smart home device control via Home Assistant and MQTT"
    
    def _initialize(self):
        """Initialize smart home skill"""
        smart_home_config = self.config.get("smart_home", {})
        
        # Home Assistant
        ha_config = smart_home_config.get("home_assistant", {})
        self.ha_enabled = ha_config.get("enabled", False)
        self.ha_url = ha_config.get("url", "")
        self.ha_token = ha_config.get("token", "")
        self.ha_verify_ssl = ha_config.get("verify_ssl", True)
        
        # MQTT
        mqtt_config = smart_home_config.get("mqtt", {})
        self.mqtt_enabled = mqtt_config.get("enabled", False)
        self.mqtt_broker = mqtt_config.get("broker_host", "")
        self.mqtt_port = mqtt_config.get("broker_port", 1883)
        self.mqtt_username = mqtt_config.get("username", "")
        self.mqtt_password = mqtt_config.get("password", "")
        self.mqtt_topic_prefix = mqtt_config.get("topic_prefix", "jarvis")
        
        self.mqtt_client = None
        if self.mqtt_enabled and MQTT_AVAILABLE:
            self._init_mqtt()
    
    def _init_mqtt(self):
        """Initialize MQTT client"""
        try:
            self.mqtt_client = mqtt.Client()
            if self.mqtt_username:
                self.mqtt_client.username_pw_set(self.mqtt_username, self.mqtt_password)
            self.mqtt_client.connect(self.mqtt_broker, self.mqtt_port, 60)
            self.mqtt_client.loop_start()
            logger.info("MQTT client connected")
        except Exception as e:
            logger.error(f"MQTT connection error: {e}")
            self.mqtt_client = None
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle smart home intents"""
        if intent == "smart_home":
            return True
        
        text = entities.get("text", "").lower()
        smart_home_keywords = ["light", "lamp", "thermostat", "temperature", "switch", 
                              "turn on", "turn off", "dim", "bright"]
        return any(keyword in text for keyword in smart_home_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute smart home control"""
        text = entities.get("text", "")
        action = entities.get("action", "")
        device_type = entities.get("device_type", "")
        
        # Parse command
        device, action, value = self._parse_command(text)
        
        if not device or not action:
            return "I need more information. What device would you like to control?"
        
        try:
            # Try Home Assistant first
            if self.ha_enabled and self.ha_url:
                result = self._control_home_assistant(device, action, value)
                if result:
                    return result
            
            # Try MQTT
            if self.mqtt_enabled and self.mqtt_client:
                result = self._control_mqtt(device, action, value)
                if result:
                    return result
            
            return f"I couldn't control {device}. Please check your smart home configuration."
        
        except Exception as e:
            logger.error(f"Smart home control error: {e}")
            return f"I encountered an error controlling {device}: {str(e)}"
    
    def _parse_command(self, text: str) -> tuple[str, str, Optional[str]]:
        """Parse command to extract device, action, and value"""
        text_lower = text.lower()
        
        # Extract action
        action = None
        if any(word in text_lower for word in ["turn on", "switch on", "enable", "on"]):
            action = "turn_on"
        elif any(word in text_lower for word in ["turn off", "switch off", "disable", "off"]):
            action = "turn_off"
        elif "dim" in text_lower or "bright" in text_lower:
            action = "set_brightness"
        elif "set" in text_lower or "change" in text_lower:
            action = "set"
        
        # Extract device
        device = None
        device_keywords = {
            "light": ["light", "lamp", "bulb"],
            "thermostat": ["thermostat", "temperature", "heat", "cool"],
            "switch": ["switch", "outlet", "plug"]
        }
        
        for device_type, keywords in device_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                device = device_type
                break
        
        # Extract value (for set operations)
        value = None
        if action == "set" or action == "set_brightness":
            # Try to extract number
            import re
            numbers = re.findall(r'\d+', text)
            if numbers:
                value = numbers[0]
        
        return device or "device", action or "toggle", value
    
    def _control_home_assistant(self, device: str, action: str, value: Optional[str]) -> Optional[str]:
        """Control device via Home Assistant API"""
        if not self.ha_url or not self.ha_token:
            return None
        
        try:
            headers = {
                "Authorization": f"Bearer {self.ha_token}",
                "Content-Type": "application/json"
            }
            
            # Map action to HA service
            service_map = {
                "turn_on": "turn_on",
                "turn_off": "turn_off",
                "set": "set_temperature" if device == "thermostat" else "set_value",
                "set_brightness": "set_brightness"
            }
            
            service = service_map.get(action, "toggle")
            domain = "light" if device == "light" else "climate" if device == "thermostat" else "switch"
            
            # Build service data
            service_data = {"entity_id": f"{domain}.{device.replace(' ', '_')}"}
            if value:
                if device == "thermostat":
                    service_data["temperature"] = int(value)
                elif device == "light" and action == "set_brightness":
                    service_data["brightness"] = int(value)
            
            # Call service
            url = f"{self.ha_url}/api/services/{domain}/{service}"
            response = requests.post(url, headers=headers, json=service_data, 
                                    verify=self.ha_verify_ssl, timeout=5)
            
            if response.status_code == 200:
                return f"I've {action.replace('_', ' ')} the {device}."
            else:
                logger.warning(f"HA API error: {response.status_code}")
                return None
        
        except Exception as e:
            logger.error(f"Home Assistant control error: {e}")
            return None
    
    def _control_mqtt(self, device: str, action: str, value: Optional[str]) -> Optional[str]:
        """Control device via MQTT"""
        if not self.mqtt_client:
            return None
        
        try:
            topic = f"{self.mqtt_topic_prefix}/{device}/{action}"
            payload = value if value else "1" if action == "turn_on" else "0"
            
            self.mqtt_client.publish(topic, payload)
            return f"I've sent the command to {device} via MQTT."
        
        except Exception as e:
            logger.error(f"MQTT control error: {e}")
            return None
    
    def get_keywords(self) -> List[str]:
        return ["light", "lamp", "thermostat", "temperature", "switch", "turn on", "turn off"]
    
    def get_intents(self) -> List[str]:
        return ["smart_home"]


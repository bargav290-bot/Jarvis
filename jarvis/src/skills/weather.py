"""Weather skill for weather information"""

from typing import Dict, Any, Optional, List
import os
import requests

try:
    import pyowm
    from pyowm.utils.config import get_default_config
    PYOWM_AVAILABLE = True
except ImportError:
    PYOWM_AVAILABLE = False

from .base_skill import BaseSkill
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class WeatherSkill(BaseSkill):
    """Handles weather information"""
    
    @property
    def name(self) -> str:
        return "weather"
    
    @property
    def description(self) -> str:
        return "Weather information and forecasts"
    
    def _initialize(self):
        """Initialize weather skill"""
        api_key = os.getenv("OPENWEATHERMAP_API_KEY")
        self.default_location = self.skill_config.get("default_location", "")
        self.units = self.skill_config.get("units", "metric")
        self.cache_duration = self.skill_config.get("cache_duration", 3600)
        
        if api_key and PYOWM_AVAILABLE:
            try:
                config = get_default_config()
                config['language'] = 'en'
                self.owm = pyowm.OWM(api_key, config=config)
                self.mgr = self.owm.weather_manager()
                logger.info("OpenWeatherMap initialized")
            except Exception as e:
                logger.warning(f"Could not initialize OpenWeatherMap: {e}")
                self.owm = None
                self.mgr = None
        else:
            self.owm = None
            self.mgr = None
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle weather intents"""
        if intent == "weather":
            return True
        
        text = entities.get("text", "").lower()
        weather_keywords = ["weather", "temperature", "forecast", "rain", "snow", "sunny"]
        return any(keyword in text for keyword in weather_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute weather query"""
        text = entities.get("text", "")
        
        # Extract location
        location = self._extract_location(text) or self.default_location
        
        if not location:
            return "What location would you like the weather for?"
        
        try:
            if self.mgr:
                return self._get_weather_pyowm(location)
            else:
                return self._get_weather_fallback(location)
        
        except Exception as e:
            logger.error(f"Weather error: {e}")
            return f"I couldn't get the weather for {location}: {str(e)}"
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location from text"""
        # Simple extraction - in production, use NLP
        text_lower = text.lower()
        
        # Remove weather-related words
        weather_words = ["weather", "temperature", "forecast", "in", "at", "for"]
        words = [w for w in text_lower.split() if w not in weather_words]
        
        if words:
            return " ".join(words)
        
        return None
    
    def _get_weather_pyowm(self, location: str) -> str:
        """Get weather using PyOWM"""
        try:
            observation = self.mgr.weather_at_place(location)
            weather = observation.weather
            
            temp = weather.temperature(self.units)
            status = weather.detailed_status
            humidity = weather.humidity
            
            temp_unit = "°C" if self.units == "metric" else "°F"
            temp_value = temp['temp']
            
            response = f"The weather in {location} is {status.lower()}. "
            response += f"Temperature is {temp_value:.1f}{temp_unit} "
            response += f"with {humidity}% humidity."
            
            return response
        
        except Exception as e:
            logger.error(f"PyOWM error: {e}")
            return f"I couldn't get the weather for {location}."
    
    def _get_weather_fallback(self, location: str) -> str:
        """Fallback weather method"""
        api_key = os.getenv("OPENWEATHERMAP_API_KEY")
        if not api_key:
            return "Weather API is not configured. Please set OPENWEATHERMAP_API_KEY."
        
        try:
            units = "metric" if self.units == "metric" else "imperial"
            url = f"http://api.openweathermap.org/data/2.5/weather"
            params = {
                "q": location,
                "appid": api_key,
                "units": units
            }
            
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                data = response.json()
                temp = data['main']['temp']
                description = data['weather'][0]['description']
                temp_unit = "°C" if units == "metric" else "°F"
                
                return f"The weather in {location} is {description}. Temperature is {temp:.1f}{temp_unit}."
            else:
                return f"I couldn't get the weather for {location}."
        
        except Exception as e:
            logger.error(f"Weather API error: {e}")
            return f"I encountered an error getting the weather: {str(e)}"
    
    def get_keywords(self) -> List[str]:
        return ["weather", "temperature", "forecast", "rain", "snow"]
    
    def get_intents(self) -> List[str]:
        return ["weather"]


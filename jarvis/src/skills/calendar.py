"""Calendar skill for event management"""

import os
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    import pickle
    GOOGLE_CALENDAR_AVAILABLE = True
except ImportError:
    GOOGLE_CALENDAR_AVAILABLE = False

from .base_skill import BaseSkill
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class CalendarSkill(BaseSkill):
    """Handles calendar and event management"""
    
    @property
    def name(self) -> str:
        return "calendar"
    
    @property
    def description(self) -> str:
        return "Calendar and event management"
    
    def _initialize(self):
        """Initialize calendar skill"""
        self.provider = self.skill_config.get("provider", "google")
        self.sync_interval = self.skill_config.get("sync_interval", 300)
        self.reminder_advance = self.skill_config.get("reminder_advance", 15)
        
        if self.provider == "google" and GOOGLE_CALENDAR_AVAILABLE:
            self._init_google_calendar()
    
    def _init_google_calendar(self):
        """Initialize Google Calendar API"""
        try:
            creds_path = self.config.get("google.calendar.credentials_path", 
                                        "config/google_credentials.json")
            token_path = self.config.get("google.calendar.token_path", 
                                        "config/google_token.json")
            
            creds = None
            if os.path.exists(token_path):
                with open(token_path, 'rb') as token:
                    creds = pickle.load(token)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        creds_path, ['https://www.googleapis.com/auth/calendar.readonly'])
                    creds = flow.run_local_server(port=0)
                
                with open(token_path, 'wb') as token:
                    pickle.dump(creds, token)
            
            self.calendar_service = build('calendar', 'v3', credentials=creds)
            logger.info("Google Calendar initialized")
        except Exception as e:
            logger.warning(f"Could not initialize Google Calendar: {e}")
            self.calendar_service = None
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle calendar intents"""
        if intent == "calendar":
            return True
        
        text = entities.get("text", "").lower()
        calendar_keywords = ["calendar", "event", "appointment", "meeting", "schedule", "reminder"]
        return any(keyword in text for keyword in calendar_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute calendar operation"""
        text = entities.get("text", "")
        text_lower = text.lower()
        
        try:
            if "upcoming" in text_lower or "next" in text_lower or "today" in text_lower:
                return self._get_upcoming_events()
            elif "create" in text_lower or "add" in text_lower or "schedule" in text_lower:
                return self._create_event(text)
            else:
                return self._get_upcoming_events()
        
        except Exception as e:
            logger.error(f"Calendar error: {e}")
            return f"I encountered an error with the calendar: {str(e)}"
    
    def _get_upcoming_events(self, max_results: int = 5) -> str:
        """Get upcoming events"""
        if not GOOGLE_CALENDAR_AVAILABLE or not hasattr(self, 'calendar_service') or not self.calendar_service:
            return "Calendar integration is not configured. Please set up Google Calendar API."
        
        try:
            now = datetime.utcnow().isoformat() + 'Z'
            events_result = self.calendar_service.events().list(
                calendarId='primary',
                timeMin=now,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            if not events:
                return "You have no upcoming events."
            
            response = "Here are your upcoming events:\n"
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                summary = event.get('summary', 'No title')
                response += f"- {summary} at {start_dt.strftime('%I:%M %p on %B %d')}\n"
            
            return response
        
        except Exception as e:
            logger.error(f"Error getting events: {e}")
            return "I couldn't retrieve your calendar events."
    
    def _create_event(self, text: str) -> str:
        """Create a new calendar event"""
        if not GOOGLE_CALENDAR_AVAILABLE or not hasattr(self, 'calendar_service') or not self.calendar_service:
            return "Calendar integration is not configured."
        
        # Simple event creation - in production, use NLP to extract details
        return "I can help you create events. Please provide the event title, date, and time."
    
    def get_keywords(self) -> List[str]:
        return ["calendar", "event", "appointment", "meeting", "schedule", "reminder"]
    
    def get_intents(self) -> List[str]:
        return ["calendar"]


"""Email skill for email management"""

from typing import Dict, Any, Optional, List
import os
import imaplib
import email
from email.header import decode_header

try:
    from imapclient import IMAPClient
    IMAPCLIENT_AVAILABLE = True
except ImportError:
    IMAPCLIENT_AVAILABLE = False

from .base_skill import BaseSkill
from ..core.brain import Brain
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class EmailSkill(BaseSkill):
    """Handles email reading and management"""
    
    @property
    def name(self) -> str:
        return "email"
    
    @property
    def description(self) -> str:
        return "Email reading and management"
    
    def _initialize(self):
        """Initialize email skill"""
        self.brain = Brain(config=self.config)
        self.provider = self.skill_config.get("provider", "imap")
        self.check_interval = self.skill_config.get("check_interval", 300)
        self.max_unread = self.skill_config.get("max_unread", 10)
        
        # Email credentials from environment
        self.imap_server = os.getenv("EMAIL_IMAP_SERVER", "imap.gmail.com")
        self.imap_port = int(os.getenv("EMAIL_IMAP_PORT", "993"))
        self.email_username = os.getenv("EMAIL_USERNAME", "")
        self.email_password = os.getenv("EMAIL_PASSWORD", "")
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle email intents"""
        if intent == "email":
            return True
        
        text = entities.get("text", "").lower()
        email_keywords = ["email", "mail", "inbox", "unread", "message"]
        return any(keyword in text for keyword in email_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute email operation"""
        text = entities.get("text", "")
        text_lower = text.lower()
        
        try:
            if "unread" in text_lower or "new" in text_lower or "inbox" in text_lower:
                return self._get_unread_emails()
            elif "read" in text_lower or "show" in text_lower:
                return self._read_emails(text)
            else:
                return self._get_unread_emails()
        
        except Exception as e:
            logger.error(f"Email error: {e}")
            return f"I encountered an error with email: {str(e)}"
    
    def _get_unread_emails(self) -> str:
        """Get unread emails"""
        if not self.email_username or not self.email_password:
            return "Email is not configured. Please set EMAIL_USERNAME and EMAIL_PASSWORD."
        
        try:
            if IMAPCLIENT_AVAILABLE:
                with IMAPClient(self.imap_server, port=self.imap_port, ssl=True) as client:
                    client.login(self.email_username, self.email_password)
                    client.select_folder('INBOX')
                    
                    messages = client.search(['UNSEEN'])
                    if not messages:
                        return "You have no unread emails."
                    
                    count = min(len(messages), self.max_unread)
                    response = f"You have {len(messages)} unread email(s). Here are the latest {count}:\n\n"
                    
                    for msg_id in messages[:count]:
                        msg_data = client.fetch([msg_id], ['ENVELOPE', 'BODY[TEXT]'])
                        envelope = msg_data[msg_id][b'ENVELOPE']
                        subject = envelope.subject.decode() if envelope.subject else "No subject"
                        sender = envelope.from_[0].mailbox.decode() + "@" + envelope.from_[0].host.decode()
                        response += f"- From: {sender}\n  Subject: {subject}\n\n"
                    
                    return response
            else:
                # Fallback to standard imaplib
                mail = imaplib.IMAP4_SSL(self.imap_server, self.imap_port)
                mail.login(self.email_username, self.email_password)
                mail.select('INBOX')
                
                status, messages = mail.search(None, 'UNSEEN')
                if status != 'OK' or not messages[0]:
                    return "You have no unread emails."
                
                email_ids = messages[0].split()
                count = min(len(email_ids), self.max_unread)
                response = f"You have {len(email_ids)} unread email(s). Here are the latest {count}:\n\n"
                
                for email_id in email_ids[-count:]:
                    status, msg_data = mail.fetch(email_id, '(RFC822)')
                    if status == 'OK':
                        email_body = msg_data[0][1]
                        msg = email.message_from_bytes(email_body)
                        subject = decode_header(msg["Subject"])[0][0]
                        if isinstance(subject, bytes):
                            subject = subject.decode()
                        sender = msg["From"]
                        response += f"- From: {sender}\n  Subject: {subject}\n\n"
                
                mail.close()
                mail.logout()
                return response
        
        except Exception as e:
            logger.error(f"Email fetch error: {e}")
            return f"I couldn't retrieve your emails: {str(e)}"
    
    def _read_emails(self, text: str) -> str:
        """Read and summarize emails"""
        # This would use AI to summarize emails
        return "I can read and summarize your emails. Please specify which emails you'd like me to read."
    
    def get_keywords(self) -> List[str]:
        return ["email", "mail", "inbox", "unread", "message"]
    
    def get_intents(self) -> List[str]:
        return ["email"]


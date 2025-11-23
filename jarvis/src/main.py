"""Main entry point for Jarvis AI Assistant"""

import signal
import sys
import time
from typing import Optional

from .core.config import get_config
from .core.brain import Brain
from .core.memory import Memory
from .core.command_router import CommandRouter
from .input.wake_word import WakeWordDetector
from .input.speech_to_text import SpeechToText
from .output.text_to_speech import TextToSpeech
from .utils.logger import setup_logger

logger = setup_logger(__name__)


class Jarvis:
    """Main Jarvis AI Assistant class"""
    
    def __init__(self):
        """Initialize Jarvis"""
        logger.info("Initializing Jarvis...")
        
        # Load configuration
        self.config = get_config()
        
        # Initialize core components
        self.brain = Brain(config=self.config)
        self.memory = Memory(config=self.config)
        self.router = CommandRouter(self.brain, self.memory, self.config)
        
        # Initialize I/O components
        self.wake_word_detector: Optional[WakeWordDetector] = None
        self.speech_to_text: Optional[SpeechToText] = None
        self.text_to_speech: Optional[TextToSpeech] = None
        
        self._initialize_io()
        
        # State
        self.is_running = False
        self.record_timeout = self.config.get("audio.record_timeout", 3.0)
        
        logger.info("Jarvis initialized successfully")
    
    def _initialize_io(self):
        """Initialize input/output components"""
        try:
            # Initialize wake word detector
            if self.config.get("wake_word.enabled", True):
                self.wake_word_detector = WakeWordDetector(
                    config=self.config,
                    callback=self._on_wake_word_detected
                )
                logger.info("Wake word detector initialized")
            
            # Initialize speech-to-text
            self.speech_to_text = SpeechToText(config=self.config)
            logger.info("Speech-to-text initialized")
            
            # Initialize text-to-speech
            self.text_to_speech = TextToSpeech(config=self.config)
            logger.info("Text-to-speech initialized")
        
        except Exception as e:
            logger.error(f"Error initializing I/O components: {e}")
            raise
    
    def _on_wake_word_detected(self):
        """Callback when wake word is detected"""
        logger.info("Wake word detected!")
        
        if not self.is_running:
            return
        
        try:
            # Stop wake word detection temporarily
            if self.wake_word_detector:
                self.wake_word_detector.stop_listening()
            
            # Give audio feedback
            self.text_to_speech.speak("Yes?")
            
            # Record and transcribe
            logger.info("Recording audio...")
            transcript = self.speech_to_text.listen_and_transcribe(self.record_timeout)
            
            if not transcript or transcript.strip() == "":
                logger.warning("No speech detected")
                self.text_to_speech.speak("I didn't catch that.")
            else:
                logger.info(f"User said: {transcript}")
                
                # Process command
                response = self.router.route(transcript)
                logger.info(f"Jarvis response: {response}")
                
                # Speak response
                self.text_to_speech.speak(response)
            
            # Resume wake word detection
            if self.wake_word_detector:
                self.wake_word_detector.start_listening()
        
        except Exception as e:
            logger.error(f"Error processing wake word: {e}")
            if self.wake_word_detector:
                self.wake_word_detector.start_listening()
    
    def start(self):
        """Start Jarvis"""
        if self.is_running:
            logger.warning("Jarvis is already running")
            return
        
        logger.info("Starting Jarvis...")
        self.is_running = True
        
        # Start wake word detection
        if self.wake_word_detector:
            self.wake_word_detector.start_listening()
            logger.info("Wake word detection started. Say 'Hey Jarvis' to activate.")
        else:
            logger.warning("Wake word detection is disabled")
        
        # Main loop
        try:
            while self.is_running:
                time.sleep(0.1)  # Small sleep to prevent CPU spinning
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
        finally:
            self.stop()
    
    def stop(self):
        """Stop Jarvis"""
        if not self.is_running:
            return
        
        logger.info("Stopping Jarvis...")
        self.is_running = False
        
        # Stop wake word detection
        if self.wake_word_detector:
            self.wake_word_detector.stop_listening()
        
        logger.info("Jarvis stopped")
    
    def process_text(self, text: str) -> str:
        """Process text input directly (for testing or non-voice mode)
        
        Args:
            text: Input text
        
        Returns:
            Response text
        """
        return self.router.route(text)


def signal_handler(sig, frame):
    """Handle shutdown signals"""
    logger.info("Received shutdown signal")
    sys.exit(0)


def main():
    """Main entry point"""
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create and start Jarvis
        jarvis = Jarvis()
        jarvis.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()


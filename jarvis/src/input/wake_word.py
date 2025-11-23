"""Wake word detection for 'Hey Jarvis'"""

import numpy as np
from typing import Optional, Callable
import threading

try:
    from pvporcupine import Porcupine
    PORCUPINE_AVAILABLE = True
except ImportError:
    PORCUPINE_AVAILABLE = False

try:
    import webrtcvad
    WEBRTCVAD_AVAILABLE = True
except ImportError:
    WEBRTCVAD_AVAILABLE = False

from .audio_capture import AudioCapture
from ..core.config import get_config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class WakeWordDetector:
    """Wake word detection using Porcupine or VAD"""
    
    def __init__(self, config=None, callback: Optional[Callable] = None):
        """Initialize wake word detector
        
        Args:
            config: Configuration object (default: get_config())
            callback: Callback function when wake word is detected
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.callback = callback
        self.is_listening = False
        
        wake_config = config.get("wake_word", {})
        self.enabled = wake_config.get("enabled", True)
        self.phrase = wake_config.get("phrase", "hey jarvis").lower()
        self.sensitivity = wake_config.get("sensitivity", 0.5)
        self.provider = wake_config.get("provider", "porcupine")
        
        # Initialize audio capture
        self.audio_capture = AudioCapture(config)
        
        # Initialize detector
        self.detector = None
        self.detection_thread: Optional[threading.Thread] = None
        
        if self.enabled:
            self._initialize_detector()
    
    def _initialize_detector(self):
        """Initialize the wake word detector"""
        if self.provider == "porcupine" and PORCUPINE_AVAILABLE:
            try:
                porcupine_config = self.config.get("wake_word.porcupine", {})
                access_key = porcupine_config.get("access_key") or ""
                keyword_path = porcupine_config.get("keyword_path")
                
                if keyword_path:
                    self.detector = Porcupine(
                        access_key=access_key,
                        keyword_paths=[keyword_path],
                        sensitivities=[self.sensitivity]
                    )
                else:
                    # Use built-in keyword
                    keywords = ["jarvis"] if "jarvis" in self.phrase else ["hey jarvis"]
                    self.detector = Porcupine(
                        access_key=access_key,
                        keywords=keywords,
                        sensitivities=[self.sensitivity]
                    )
                
                logger.info("Wake word detector initialized (Porcupine)")
            except Exception as e:
                logger.warning(f"Could not initialize Porcupine: {e}. Falling back to VAD.")
                self.provider = "vad"
        
        if self.provider == "vad" or (self.provider == "porcupine" and not PORCUPINE_AVAILABLE):
            if WEBRTCVAD_AVAILABLE:
                self.detector = webrtcvad.Vad(2)  # Aggressiveness 0-3
                logger.info("Wake word detector initialized (VAD)")
            else:
                logger.warning("No wake word detection available. Install pvporcupine or webrtcvad.")
                self.enabled = False
    
    def start_listening(self):
        """Start listening for wake word"""
        if not self.enabled:
            logger.warning("Wake word detection is disabled")
            return
        
        if self.is_listening:
            logger.warning("Already listening for wake word")
            return
        
        self.is_listening = True
        self.audio_capture.start_recording()
        
        if self.provider == "porcupine" and self.detector:
            self._start_porcupine_detection()
        elif self.provider == "vad" and self.detector:
            self._start_vad_detection()
        else:
            # Simple keyword matching fallback
            self._start_simple_detection()
    
    def _start_porcupine_detection(self):
        """Start Porcupine-based detection"""
        def detection_loop():
            frame_length = self.detector.frame_length
            sample_rate = self.audio_capture.sample_rate
            
            while self.is_listening:
                try:
                    audio_chunk = self.audio_capture.get_audio_chunk(timeout=0.1)
                    if audio_chunk is None:
                        continue
                    
                    # Convert to int16 for Porcupine
                    audio_int16 = (audio_chunk * 32767).astype(np.int16)
                    
                    # Process frame
                    if len(audio_int16) >= frame_length:
                        frame = audio_int16[:frame_length]
                        keyword_index = self.detector.process(frame)
                        
                        if keyword_index >= 0:
                            logger.info("Wake word detected!")
                            if self.callback:
                                self.callback()
                
                except Exception as e:
                    logger.error(f"Wake word detection error: {e}")
                    break
        
        self.detection_thread = threading.Thread(target=detection_loop, daemon=True)
        self.detection_thread.start()
    
    def _start_vad_detection(self):
        """Start VAD-based detection (simpler, less accurate)"""
        def detection_loop():
            frame_duration_ms = 30
            frame_size = int(self.audio_capture.sample_rate * frame_duration_ms / 1000)
            consecutive_speech_frames = 0
            required_frames = 3  # Require 3 consecutive frames of speech
            
            while self.is_listening:
                try:
                    audio_chunk = self.audio_capture.get_audio_chunk(timeout=0.1)
                    if audio_chunk is None:
                        continue
                    
                    # Convert to int16 for VAD
                    audio_int16 = (audio_chunk * 32767).astype(np.int16)
                    
                    if len(audio_int16) >= frame_size:
                        frame = audio_int16[:frame_size].tobytes()
                        is_speech = self.detector.is_speech(frame, self.audio_capture.sample_rate)
                        
                        if is_speech:
                            consecutive_speech_frames += 1
                            if consecutive_speech_frames >= required_frames:
                                logger.info("Wake word detected (VAD)!")
                                consecutive_speech_frames = 0
                                if self.callback:
                                    self.callback()
                        else:
                            consecutive_speech_frames = 0
                
                except Exception as e:
                    logger.error(f"VAD detection error: {e}")
                    break
        
        self.detection_thread = threading.Thread(target=detection_loop, daemon=True)
        self.detection_thread.start()
    
    def _start_simple_detection(self):
        """Simple fallback - always trigger after a delay (for testing)"""
        logger.warning("Using simple wake word detection (always active)")
        # This is a placeholder - in production, you'd want proper keyword detection
        if self.callback:
            self.callback()
    
    def stop_listening(self):
        """Stop listening for wake word"""
        if not self.is_listening:
            return
        
        self.is_listening = False
        self.audio_capture.stop_recording()
        
        if self.detection_thread and self.detection_thread.is_alive():
            self.detection_thread.join(timeout=2.0)
        
        if self.detector and hasattr(self.detector, 'delete'):
            try:
                self.detector.delete()
            except Exception:
                pass
        
        logger.info("Wake word detection stopped")


"""Audio playback for text-to-speech output"""

import numpy as np
from typing import Optional
import io

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

from ..core.config import get_config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class AudioPlayback:
    """Audio playback for TTS output"""
    
    def __init__(self, config=None, sample_rate: int = 24000):
        """Initialize audio playback
        
        Args:
            config: Configuration object (default: get_config())
            sample_rate: Sample rate for playback
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.sample_rate = sample_rate
        self.output_device = config.get("audio.output_device")
        
        # Initialize pygame for audio playback
        if PYGAME_AVAILABLE:
            try:
                pygame.mixer.init(frequency=sample_rate, size=-16, channels=1, buffer=512)
                logger.info("Audio playback initialized (pygame)")
            except Exception as e:
                logger.warning(f"Could not initialize pygame: {e}")
    
    def play_audio(self, audio_data: np.ndarray, sample_rate: Optional[int] = None):
        """Play audio data
        
        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate (default: self.sample_rate)
        """
        if sample_rate is None:
            sample_rate = self.sample_rate
        
        # Normalize audio
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        
        if audio_data.max() > 1.0 or audio_data.min() < -1.0:
            audio_data = audio_data / np.max(np.abs(audio_data))
        
        # Use sounddevice if available (better quality)
        if SOUNDDEVICE_AVAILABLE:
            try:
                sd.play(audio_data, samplerate=sample_rate, device=self.output_device)
                sd.wait()  # Wait until playback is finished
                return
            except Exception as e:
                logger.warning(f"Sounddevice playback failed: {e}, trying pygame")
        
        # Fallback to pygame
        if PYGAME_AVAILABLE:
            try:
                # Convert to int16 for pygame
                audio_int16 = (audio_data * 32767).astype(np.int16)
                
                # Create sound object
                sound = pygame.sndarray.make_sound(audio_int16)
                sound.play()
                
                # Wait for playback to finish
                import time
                duration = len(audio_data) / sample_rate
                time.sleep(duration)
            except Exception as e:
                logger.error(f"Pygame playback failed: {e}")
                raise RuntimeError("Audio playback failed")
        else:
            raise RuntimeError("No audio playback library available")
    
    def play_audio_file(self, file_path: str):
        """Play audio from file
        
        Args:
            file_path: Path to audio file
        """
        if PYGAME_AVAILABLE:
            try:
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()
                
                # Wait for playback to finish
                while pygame.mixer.music.get_busy():
                    import time
                    time.sleep(0.1)
            except Exception as e:
                logger.error(f"Could not play audio file: {e}")
                raise
        else:
            raise RuntimeError("Pygame not available for file playback")


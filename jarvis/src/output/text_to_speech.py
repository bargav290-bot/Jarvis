"""Text-to-speech using OpenAI TTS and ElevenLabs"""

import os
import numpy as np
from typing import Optional
import tempfile

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    from elevenlabs import generate, play, set_api_key
    ELEVENLABS_AVAILABLE = True
except ImportError:
    ELEVENLABS_AVAILABLE = False

from .audio_playback import AudioPlayback
from ..core.config import get_config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class TextToSpeech:
    """Text-to-speech converter with multiple backends"""
    
    def __init__(self, config=None):
        """Initialize text-to-speech
        
        Args:
            config: Configuration object (default: get_config())
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.audio_playback = AudioPlayback(config)
        
        tts_config = config.get("tts", {})
        self.primary = tts_config.get("primary", "openai")
        
        # Initialize OpenAI TTS
        self.openai_client = None
        if OPENAI_AVAILABLE:
            openai_config = tts_config.get("openai", {})
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                try:
                    self.openai_client = OpenAI(api_key=api_key)
                    self.openai_voice = openai_config.get("voice", "alloy")
                    self.openai_speed = openai_config.get("speed", 1.0)
                    logger.info("OpenAI TTS initialized")
                except Exception as e:
                    logger.warning(f"Could not initialize OpenAI TTS: {e}")
        
        # Initialize ElevenLabs
        if ELEVENLABS_AVAILABLE:
            elevenlabs_key = os.getenv("ELEVENLABS_API_KEY")
            if elevenlabs_key:
                try:
                    set_api_key(elevenlabs_key)
                    self.elevenlabs_voice_id = os.getenv("ELEVENLABS_VOICE_ID") or tts_config.get("elevenlabs", {}).get("voice_id", "")
                    logger.info("ElevenLabs TTS initialized")
                except Exception as e:
                    logger.warning(f"Could not initialize ElevenLabs: {e}")
    
    def speak(self, text: str, use_primary: bool = True) -> np.ndarray:
        """Convert text to speech and play it
        
        Args:
            text: Text to speak
            use_primary: Use primary provider if True
        
        Returns:
            Audio data as numpy array
        """
        audio_data = self.text_to_audio(text, use_primary)
        self.audio_playback.play_audio(audio_data)
        return audio_data
    
    def text_to_audio(self, text: str, use_primary: bool = True) -> np.ndarray:
        """Convert text to audio data
        
        Args:
            text: Text to convert
            use_primary: Use primary provider if True
        
        Returns:
            Audio data as numpy array
        """
        if use_primary:
            if self.primary == "openai" and self.openai_client:
                return self._openai_tts(text)
            elif self.primary == "elevenlabs" and ELEVENLABS_AVAILABLE:
                return self._elevenlabs_tts(text)
        
        # Try fallback
        if self.primary == "openai" and ELEVENLABS_AVAILABLE:
            logger.info("Falling back to ElevenLabs")
            return self._elevenlabs_tts(text)
        elif self.primary == "elevenlabs" and self.openai_client:
            logger.info("Falling back to OpenAI")
            return self._openai_tts(text)
        
        raise RuntimeError("No TTS provider available")
    
    def _openai_tts(self, text: str) -> np.ndarray:
        """Convert text to speech using OpenAI TTS
        
        Args:
            text: Text to convert
        
        Returns:
            Audio data as numpy array
        """
        if not self.openai_client:
            raise RuntimeError("OpenAI TTS not available")
        
        try:
            response = self.openai_client.audio.speech.create(
                model="tts-1",
                voice=self.openai_voice,
                input=text,
                speed=self.openai_speed
            )
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                tmp_file.write(response.content)
                tmp_path = tmp_file.name
            
            # Load audio file
            try:
                import soundfile as sf
                audio_data, sample_rate = sf.read(tmp_path)
                self.audio_playback.sample_rate = sample_rate
            except ImportError:
                # Fallback: use pydub
                try:
                    from pydub import AudioSegment
                    audio = AudioSegment.from_mp3(tmp_path)
                    audio_data = np.array(audio.get_array_of_samples(), dtype=np.float32)
                    audio_data = audio_data / 32767.0  # Normalize
                    self.audio_playback.sample_rate = audio.frame_rate
                except ImportError:
                    logger.error("Need soundfile or pydub to play OpenAI TTS audio")
                    raise
            
            # Clean up
            os.unlink(tmp_path)
            
            return audio_data
        
        except Exception as e:
            logger.error(f"OpenAI TTS error: {e}")
            raise
    
    def _elevenlabs_tts(self, text: str) -> np.ndarray:
        """Convert text to speech using ElevenLabs
        
        Args:
            text: Text to convert
        
        Returns:
            Audio data as numpy array
        """
        if not ELEVENLABS_AVAILABLE:
            raise RuntimeError("ElevenLabs TTS not available")
        
        try:
            # Generate audio
            audio_bytes = generate(
                text=text,
                voice=self.elevenlabs_voice_id if self.elevenlabs_voice_id else "21m00Tcm4TlvDq8ikWAM",
                model="eleven_monolingual_v1"
            )
            
            # Convert bytes to numpy array
            # ElevenLabs returns MP3, need to decode
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                tmp_file.write(audio_bytes)
                tmp_path = tmp_file.name
            
            try:
                import soundfile as sf
                audio_data, sample_rate = sf.read(tmp_path)
                self.audio_playback.sample_rate = sample_rate
            except ImportError:
                try:
                    from pydub import AudioSegment
                    audio = AudioSegment.from_mp3(tmp_path)
                    audio_data = np.array(audio.get_array_of_samples(), dtype=np.float32)
                    audio_data = audio_data / 32767.0
                    self.audio_playback.sample_rate = audio.frame_rate
                except ImportError:
                    logger.error("Need soundfile or pydub to play ElevenLabs TTS audio")
                    raise
            
            os.unlink(tmp_path)
            
            return audio_data
        
        except Exception as e:
            logger.error(f"ElevenLabs TTS error: {e}")
            raise


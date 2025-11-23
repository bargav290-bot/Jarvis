"""Speech-to-text using Whisper and Vosk"""

import numpy as np
from typing import Optional
import io

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    from vosk import Model, KaldiRecognizer
    import json
    VOSK_AVAILABLE = True
except ImportError:
    VOSK_AVAILABLE = False

from .audio_capture import AudioCapture
from ..core.config import get_config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class SpeechToText:
    """Speech-to-text converter with multiple backends"""
    
    def __init__(self, config=None):
        """Initialize speech-to-text
        
        Args:
            config: Configuration object (default: get_config())
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.audio_capture = AudioCapture(config)
        
        stt_config = config.get("speech_recognition", {})
        self.primary = stt_config.get("primary", "whisper")
        
        # Initialize Whisper
        self.whisper_model = None
        if WHISPER_AVAILABLE:
            whisper_config = stt_config.get("whisper", {})
            model_name = whisper_config.get("model", "base")
            try:
                self.whisper_model = whisper.load_model(model_name)
                logger.info(f"Whisper model '{model_name}' loaded")
            except Exception as e:
                logger.warning(f"Could not load Whisper model: {e}")
        
        # Initialize Vosk
        self.vosk_model = None
        if VOSK_AVAILABLE:
            vosk_config = stt_config.get("vosk", {})
            model_path = vosk_config.get("model_path", "models/vosk-model-en-us-0.22")
            try:
                self.vosk_model = Model(model_path)
                logger.info(f"Vosk model loaded from '{model_path}'")
            except Exception as e:
                logger.warning(f"Could not load Vosk model: {e}")
    
    def transcribe(self, audio_data: np.ndarray, use_primary: bool = True) -> str:
        """Transcribe audio to text
        
        Args:
            audio_data: Audio data as numpy array
            use_primary: Use primary provider if True, otherwise try fallback
        
        Returns:
            Transcribed text
        """
        if use_primary:
            if self.primary == "whisper" and self.whisper_model:
                return self._transcribe_whisper(audio_data)
            elif self.primary == "vosk" and self.vosk_model:
                return self._transcribe_vosk(audio_data)
        
        # Try fallback
        if self.primary == "whisper" and self.vosk_model:
            logger.info("Falling back to Vosk")
            return self._transcribe_vosk(audio_data)
        elif self.primary == "vosk" and self.whisper_model:
            logger.info("Falling back to Whisper")
            return self._transcribe_whisper(audio_data)
        
        raise RuntimeError("No speech recognition model available")
    
    def _transcribe_whisper(self, audio_data: np.ndarray) -> str:
        """Transcribe using Whisper
        
        Args:
            audio_data: Audio data as numpy array
        
        Returns:
            Transcribed text
        """
        if not self.whisper_model:
            raise RuntimeError("Whisper model not available")
        
        try:
            # Ensure audio is in the right format (float32, normalized)
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)
            
            # Whisper expects audio to be between -1 and 1
            if audio_data.max() > 1.0 or audio_data.min() < -1.0:
                audio_data = audio_data / np.max(np.abs(audio_data))
            
            result = self.whisper_model.transcribe(
                audio_data,
                language=self.config.get("speech_recognition.whisper.language", "en")
            )
            
            text = result["text"].strip()
            logger.debug(f"Whisper transcription: {text}")
            return text
        
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            raise
    
    def _transcribe_vosk(self, audio_data: np.ndarray) -> str:
        """Transcribe using Vosk
        
        Args:
            audio_data: Audio data as numpy array
        
        Returns:
            Transcribed text
        """
        if not self.vosk_model:
            raise RuntimeError("Vosk model not available")
        
        try:
            # Convert to int16 for Vosk
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            recognizer = KaldiRecognizer(self.vosk_model, self.audio_capture.sample_rate)
            recognizer.SetWords(True)
            
            text_parts = []
            chunk_size = 4000  # Process in chunks
            
            for i in range(0, len(audio_int16), chunk_size):
                chunk = audio_int16[i:i + chunk_size]
                chunk_bytes = chunk.tobytes()
                
                if recognizer.AcceptWaveform(chunk_bytes):
                    result = json.loads(recognizer.Result())
                    if "text" in result and result["text"]:
                        text_parts.append(result["text"])
            
            # Get final result
            final_result = json.loads(recognizer.FinalResult())
            if "text" in final_result and final_result["text"]:
                text_parts.append(final_result["text"])
            
            text = " ".join(text_parts).strip()
            logger.debug(f"Vosk transcription: {text}")
            return text
        
        except Exception as e:
            logger.error(f"Vosk transcription error: {e}")
            raise
    
    def listen_and_transcribe(self, duration: float = 3.0) -> str:
        """Listen for audio and transcribe
        
        Args:
            duration: Duration to record in seconds
        
        Returns:
            Transcribed text
        """
        if not self.audio_capture.is_recording:
            self.audio_capture.start_recording()
        
        audio_data = self.audio_capture.record_audio(duration)
        
        if len(audio_data) == 0:
            return ""
        
        return self.transcribe(audio_data)


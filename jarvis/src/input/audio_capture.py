"""Audio capture module for microphone input"""

import numpy as np
from typing import Optional, Callable
import threading
import queue

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False

from ..core.config import get_config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class AudioCapture:
    """Audio capture from microphone"""
    
    def __init__(self, config=None, sample_rate: int = 16000, 
                 channels: int = 1, chunk_size: int = 1024):
        """Initialize audio capture
        
        Args:
            config: Configuration object (default: get_config())
            sample_rate: Sample rate in Hz
            channels: Number of audio channels
            chunk_size: Chunk size for audio processing
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.sample_rate = config.get("audio.sample_rate", sample_rate)
        self.channels = channels
        self.chunk_size = chunk_size
        
        self.input_device = config.get("audio.input_device")
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.recording_thread: Optional[threading.Thread] = None
        
        # Prefer sounddevice over pyaudio
        self.use_sounddevice = SOUNDDEVICE_AVAILABLE
    
    def start_recording(self, callback: Optional[Callable] = None):
        """Start continuous audio recording
        
        Args:
            callback: Optional callback function for audio chunks
        """
        if self.is_recording:
            logger.warning("Already recording")
            return
        
        self.is_recording = True
        
        if self.use_sounddevice:
            self._start_sounddevice_recording(callback)
        elif PYAUDIO_AVAILABLE:
            self._start_pyaudio_recording(callback)
        else:
            raise RuntimeError("No audio library available (sounddevice or pyaudio)")
    
    def _start_sounddevice_recording(self, callback: Optional[Callable]):
        """Start recording using sounddevice"""
        def audio_callback(indata, frames, time, status):
            if status:
                logger.warning(f"Audio status: {status}")
            
            if self.is_recording:
                audio_data = indata.copy()
                self.audio_queue.put(audio_data)
                
                if callback:
                    callback(audio_data)
        
        try:
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                blocksize=self.chunk_size,
                device=self.input_device,
                callback=audio_callback,
                dtype=np.float32
            )
            self.stream.start()
            logger.info("Audio recording started (sounddevice)")
        except Exception as e:
            logger.error(f"Failed to start audio recording: {e}")
            self.is_recording = False
            raise
    
    def _start_pyaudio_recording(self, callback: Optional[Callable]):
        """Start recording using pyaudio"""
        def audio_thread():
            try:
                p = pyaudio.PyAudio()
                
                self.stream = p.open(
                    format=pyaudio.paFloat32,
                    channels=self.channels,
                    rate=self.sample_rate,
                    input=True,
                    frames_per_buffer=self.chunk_size,
                    input_device_index=self.input_device
                )
                
                logger.info("Audio recording started (pyaudio)")
                
                while self.is_recording:
                    data = self.stream.read(self.chunk_size, exception_on_overflow=False)
                    audio_array = np.frombuffer(data, dtype=np.float32)
                    self.audio_queue.put(audio_array)
                    
                    if callback:
                        callback(audio_array)
                
                self.stream.stop_stream()
                self.stream.close()
                p.terminate()
            
            except Exception as e:
                logger.error(f"Audio recording error: {e}")
                self.is_recording = False
        
        self.recording_thread = threading.Thread(target=audio_thread, daemon=True)
        self.recording_thread.start()
    
    def stop_recording(self):
        """Stop audio recording"""
        if not self.is_recording:
            return
        
        self.is_recording = False
        
        if self.use_sounddevice and hasattr(self, 'stream'):
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
        
        if self.recording_thread and self.recording_thread.is_alive():
            self.recording_thread.join(timeout=2.0)
        
        logger.info("Audio recording stopped")
    
    def record_audio(self, duration: float) -> np.ndarray:
        """Record audio for a specific duration
        
        Args:
            duration: Duration in seconds
        
        Returns:
            Audio data as numpy array
        """
        if not self.is_recording:
            self.start_recording()
        
        samples = int(self.sample_rate * duration)
        audio_data = []
        
        for _ in range(0, samples, self.chunk_size):
            try:
                chunk = self.audio_queue.get(timeout=1.0)
                audio_data.append(chunk)
            except queue.Empty:
                break
        
        if audio_data:
            return np.concatenate(audio_data)
        return np.array([], dtype=np.float32)
    
    def get_audio_chunk(self, timeout: float = 1.0) -> Optional[np.ndarray]:
        """Get a single audio chunk from the queue
        
        Args:
            timeout: Timeout in seconds
        
        Returns:
            Audio chunk or None if timeout
        """
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None


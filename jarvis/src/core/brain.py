"""Hybrid AI brain module with OpenAI and local LLM support"""

import os
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

from .config import get_config


class LLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None, 
                 context: Optional[List[Dict[str, str]]] = None,
                 **kwargs) -> str:
        """Generate a response from the LLM
        
        Args:
            prompt: User prompt
            system_prompt: System instructions
            context: Conversation history
            **kwargs: Additional parameters
        
        Returns:
            Generated text response
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available"""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI API provider"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4-turbo-preview",
                 temperature: float = 0.7, max_tokens: int = 1000):
        """Initialize OpenAI provider
        
        Args:
            api_key: OpenAI API key
            model: Model name
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.client = None
        
        if self.api_key and OPENAI_AVAILABLE:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"Warning: Could not initialize OpenAI client: {e}")
    
    def is_available(self) -> bool:
        """Check if OpenAI is available"""
        return OPENAI_AVAILABLE and self.client is not None and self.api_key is not None
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 context: Optional[List[Dict[str, str]]] = None,
                 **kwargs) -> str:
        """Generate response using OpenAI API"""
        if not self.is_available():
            raise RuntimeError("OpenAI provider is not available")
        
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        if context:
            messages.extend(context)
        
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.client.chat.completions.create(
                model=kwargs.get("model", self.model),
                messages=messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens)
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {e}")


class OllamaProvider(LLMProvider):
    """Ollama local LLM provider"""
    
    def __init__(self, base_url: str = "http://localhost:11434", 
                 model: str = "llama3", temperature: float = 0.7,
                 max_tokens: int = 1000):
        """Initialize Ollama provider
        
        Args:
            base_url: Ollama server URL
            model: Model name
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        """
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        if OLLAMA_AVAILABLE:
            try:
                ollama.Client(host=base_url)
            except Exception as e:
                print(f"Warning: Could not connect to Ollama at {base_url}: {e}")
    
    def is_available(self) -> bool:
        """Check if Ollama is available"""
        if not OLLAMA_AVAILABLE:
            return False
        
        try:
            client = ollama.Client(host=self.base_url)
            # Try to list models to verify connection
            client.list()
            return True
        except Exception:
            return False
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 context: Optional[List[Dict[str, str]]] = None,
                 **kwargs) -> str:
        """Generate response using Ollama"""
        if not self.is_available():
            raise RuntimeError("Ollama provider is not available")
        
        try:
            client = ollama.Client(host=self.base_url)
            
            # Build messages for Ollama
            messages = []
            
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            
            if context:
                messages.extend(context)
            
            messages.append({"role": "user", "content": prompt})
            
            response = client.chat(
                model=kwargs.get("model", self.model),
                messages=messages,
                options={
                    "temperature": kwargs.get("temperature", self.temperature),
                    "num_predict": kwargs.get("max_tokens", self.max_tokens)
                }
            )
            
            return response["message"]["content"].strip()
        
        except Exception as e:
            raise RuntimeError(f"Ollama API error: {e}")


class Brain:
    """Hybrid AI brain with fallback support"""
    
    def __init__(self, config=None):
        """Initialize the brain with configured providers
        
        Args:
            config: Configuration object (default: get_config())
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.primary_provider: Optional[LLMProvider] = None
        self.fallback_provider: Optional[LLMProvider] = None
        
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize primary and fallback providers"""
        primary_model = self.config.get("ai.primary_model", "openai")
        fallback_enabled = self.config.get("ai.fallback_enabled", True)
        fallback_to_local = self.config.get("ai.fallback_to_local", True)
        
        # Initialize primary provider
        if primary_model == "openai":
            openai_config = self.config.get("ai.openai", {})
            self.primary_provider = OpenAIProvider(
                api_key=openai_config.get("api_key") or os.getenv("OPENAI_API_KEY"),
                model=openai_config.get("model", "gpt-4-turbo-preview"),
                temperature=openai_config.get("temperature", 0.7),
                max_tokens=openai_config.get("max_tokens", 1000)
            )
        elif primary_model == "local":
            local_config = self.config.get("ai.local", {})
            provider_type = local_config.get("provider", "ollama")
            
            if provider_type == "ollama":
                self.primary_provider = OllamaProvider(
                    base_url=local_config.get("base_url", "http://localhost:11434"),
                    model=local_config.get("model", "llama3"),
                    temperature=local_config.get("temperature", 0.7),
                    max_tokens=local_config.get("max_tokens", 1000)
                )
        
        # Initialize fallback provider
        if fallback_enabled and fallback_to_local:
            if primary_model == "openai":
                # Fallback to local
                local_config = self.config.get("ai.local", {})
                provider_type = local_config.get("provider", "ollama")
                
                if provider_type == "ollama":
                    self.fallback_provider = OllamaProvider(
                        base_url=local_config.get("base_url", "http://localhost:11434"),
                        model=local_config.get("model", "llama3"),
                        temperature=local_config.get("temperature", 0.7),
                        max_tokens=local_config.get("max_tokens", 1000)
                    )
            elif primary_model == "local":
                # Fallback to OpenAI
                openai_config = self.config.get("ai.openai", {})
                self.fallback_provider = OpenAIProvider(
                    api_key=openai_config.get("api_key") or os.getenv("OPENAI_API_KEY"),
                    model=openai_config.get("model", "gpt-4-turbo-preview"),
                    temperature=openai_config.get("temperature", 0.7),
                    max_tokens=openai_config.get("max_tokens", 1000)
                )
    
    def think(self, prompt: str, system_prompt: Optional[str] = None,
              context: Optional[List[Dict[str, str]]] = None,
              **kwargs) -> str:
        """Process a prompt and generate a response with fallback
        
        Args:
            prompt: User prompt
            system_prompt: System instructions
            context: Conversation history
            **kwargs: Additional parameters
        
        Returns:
            Generated response
        """
        # Default system prompt for Jarvis
        if system_prompt is None:
            system_prompt = """You are Jarvis, a helpful AI assistant. 
            You are designed to help users with various tasks including smart home control, 
            web searches, system automation, and general conversation. 
            Be concise, helpful, and professional in your responses."""
        
        # Try primary provider first
        if self.primary_provider and self.primary_provider.is_available():
            try:
                return self.primary_provider.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    context=context,
                    **kwargs
                )
            except Exception as e:
                print(f"Primary provider failed: {e}")
                if self.fallback_provider and self.fallback_provider.is_available():
                    print("Falling back to secondary provider...")
                    try:
                        return self.fallback_provider.generate(
                            prompt=prompt,
                            system_prompt=system_prompt,
                            context=context,
                            **kwargs
                        )
                    except Exception as e2:
                        raise RuntimeError(f"Both providers failed. Fallback error: {e2}")
                else:
                    raise RuntimeError(f"Primary provider failed and no fallback available: {e}")
        
        # Try fallback if primary not available
        if self.fallback_provider and self.fallback_provider.is_available():
            print("Primary provider not available, using fallback...")
            return self.fallback_provider.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                context=context,
                **kwargs
            )
        
        raise RuntimeError("No AI providers are available. Please check your configuration.")


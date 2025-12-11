"""
Unified Model Client
====================
Factory for creating AI clients (Gemini or OpenAI).
"""

from typing import Optional, Union, Protocol
from pathlib import Path
from PIL import Image


class VisionModelClient(Protocol):
    """Protocol for vision model clients."""
    
    model_name: str
    
    def analyze_image_sync(
        self,
        image: Union[str, Path, Image.Image],
        prompt: str
    ) -> str:
        """Analyze an image with a prompt."""
        ...


# Available providers and their models
PROVIDERS = {
    "gemini": {
        "models": ["gemini-3-pro", "gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash"],
        "default": "gemini-2.5-flash",
        "env_key": "GEMINI_API_KEY",
    },
    "openai": {
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "o1", "o3"],
        "default": "gpt-4o",
        "env_key": "OPENAI_API_KEY",
    }
}


def get_provider_for_model(model_name: str) -> str:
    """Determine provider from model name."""
    model_lower = model_name.lower()
    
    if any(x in model_lower for x in ["gemini", "gemma"]):
        return "gemini"
    elif any(x in model_lower for x in ["gpt", "o1", "o3"]):
        return "openai"
    else:
        # Default to gemini
        return "gemini"


def create_client(
    provider: str = "gemini",
    model_name: Optional[str] = None,
    api_key: Optional[str] = None
) -> VisionModelClient:
    """
    Create a vision model client.
    
    Args:
        provider: "gemini" or "openai"
        model_name: Specific model to use (defaults to provider's default)
        api_key: API key (falls back to environment variable)
        
    Returns:
        A vision model client instance
    """
    provider = provider.lower()
    
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}. Use 'gemini' or 'openai'.")
    
    if model_name is None:
        model_name = PROVIDERS[provider]["default"]
    
    if provider == "gemini":
        from .gemini_client import GeminiClient
        return GeminiClient(api_key=api_key, model_name=model_name)
    
    elif provider == "openai":
        from .openai_client import OpenAIClient
        return OpenAIClient(api_key=api_key, model_name=model_name)
    
    else:
        raise ValueError(f"Unsupported provider: {provider}")


def list_models(provider: Optional[str] = None) -> dict:
    """
    List available models.
    
    Args:
        provider: Optional - filter by provider
        
    Returns:
        Dictionary of providers and their available models
    """
    if provider:
        return {provider: PROVIDERS.get(provider, {})}
    return PROVIDERS


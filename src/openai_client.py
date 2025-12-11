"""
OpenAI API Client
==================
Handles all interactions with OpenAI's GPT-4 Vision models.
"""

import os
import base64
from pathlib import Path
from typing import Optional, Union
from PIL import Image
import io

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class OpenAIClient:
    """Client for interacting with OpenAI GPT-4 Vision API."""
    
    # Available OpenAI models with vision capabilities
    MODELS = {
        "gpt-5.1": "gpt-5.1",                  # Latest GPT-5.1 (Nov 2025)
        "gpt-5": "gpt-5",                      # GPT-5 (Aug 2025)
        "gpt-4o": "gpt-4o",                    # GPT-4o
        "gpt-4o-mini": "gpt-4o-mini",          # Fast and affordable
        "gpt-4-turbo": "gpt-4-turbo",          # Previous flagship
        "o1": "o1",                            # Reasoning model
        "o3": "o3-mini",                       # Latest reasoning
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gpt-4o"
    ):
        """
        Initialize the OpenAI client.
        
        Args:
            api_key: OpenAI API key. Falls back to OPENAI_API_KEY env var.
            model_name: Which GPT model to use.
        """
        if not OPENAI_AVAILABLE:
            raise ImportError(
                "OpenAI package not installed. Run: pip install openai"
            )
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API key required. Set OPENAI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.client = OpenAI(api_key=self.api_key)
        
        # Get the actual model identifier
        self.model_id = self.MODELS.get(model_name, model_name)
        self.model_name = model_name
    
    def load_image(self, image_path: Union[str, Path]) -> Image.Image:
        """Load an image from file path."""
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")
        return Image.open(path)
    
    def image_to_base64(self, image: Image.Image) -> str:
        """Convert PIL Image to base64 string."""
        buffer = io.BytesIO()
        # Convert to RGB if necessary
        if image.mode in ('RGBA', 'P'):
            image = image.convert('RGB')
        image.save(buffer, format="JPEG", quality=95)
        return base64.b64encode(buffer.getvalue()).decode()
    
    def analyze_image_sync(
        self,
        image: Union[str, Path, Image.Image],
        prompt: str
    ) -> str:
        """
        Analyze an image with a given prompt.
        
        Args:
            image: Image path or PIL Image object
            prompt: The analysis prompt
            
        Returns:
            Generated text response
        """
        # Load image if path provided
        if isinstance(image, (str, Path)):
            img = self.load_image(image)
        else:
            img = image
        
        # Convert to base64
        base64_image = self.image_to_base64(img)
        
        # Build API parameters
        api_params = {
            "model": self.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
        }
        
        # GPT-5 (not 5.1) doesn't support custom temperature
        # GPT-5.1 and GPT-4 support temperature
        if self.model_id == "gpt-5":
            # GPT-5 only supports default temperature (1)
            pass
        else:
            api_params["temperature"] = 0.3
        
        # GPT-5+ uses max_completion_tokens instead of max_tokens
        if "gpt-5" in self.model_id:
            api_params["max_completion_tokens"] = 16384
        else:
            api_params["max_tokens"] = 16384
        
        response = self.client.chat.completions.create(**api_params)
        
        return response.choices[0].message.content
    
    def analyze_multiple_images(
        self,
        images: list[Union[str, Path, Image.Image]],
        prompt: str
    ) -> str:
        """
        Analyze multiple images together (e.g., multi-page document).
        
        Args:
            images: List of image paths or PIL Image objects
            prompt: The analysis prompt
            
        Returns:
            Generated text response
        """
        # Build content array with text and images
        content = [{"type": "text", "text": prompt}]
        
        for img in images:
            if isinstance(img, (str, Path)):
                img = self.load_image(img)
            
            base64_image = self.image_to_base64(img)
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}",
                    "detail": "high"
                }
            })
        
        # Build API parameters
        api_params = {
            "model": self.model_id,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.3,
        }
        
        # GPT-5+ uses max_completion_tokens instead of max_tokens
        if "gpt-5" in self.model_id:
            api_params["max_completion_tokens"] = 16384
        else:
            api_params["max_tokens"] = 16384
        
        response = self.client.chat.completions.create(**api_params)
        
        return response.choices[0].message.content


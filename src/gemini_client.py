"""
Gemini API Client
=================
Handles all interactions with Google's Gemini Pro Vision model.
Uses google-genai library with service account authentication.
"""

import os
import base64
from pathlib import Path
from typing import Optional, Union
from PIL import Image
from dotenv import load_dotenv


class GeminiClient:
    """Client for interacting with Gemini Pro Vision API using service account."""
    
    # Available Gemini Pro models with vision capabilities
    # For Vertex AI, use just the model name (the SDK adds the publisher path)
    MODELS = {
        "gemini-3-pro": "gemini-3-pro-preview",
        "gemini-2.5-pro": "gemini-2.5-pro",
        "gemini-2.5-flash": "gemini-2.5-flash",
        "gemini-2.0-flash": "gemini-2.0-flash-001",
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gemini-2.5-flash",
        credentials_path: Optional[str] = None
    ):
        """
        Initialize the Gemini client.
        
        Args:
            api_key: Google AI API key (fallback if no service account)
            model_name: Which Gemini model to use
            credentials_path: Path to service account JSON file
        """
        load_dotenv()
        
        # Get credentials path
        creds_path = (
            credentials_path or 
            os.getenv("GOOGLE_GEMINI_CREDENTIALS") or 
            os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or
            os.getenv("GOOGLE_TTS_CREDENTIALS")
        )
        
        # Get model ID
        self.model_id = self.MODELS.get(model_name, model_name)
        self.model_name = model_name
        
        # Initialize client
        if creds_path and Path(creds_path).exists():
            # Set environment variable for service account
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = creds_path
            self._init_with_service_account(creds_path)
        else:
            # Fallback to API key
            self.api_key = api_key or os.getenv("GEMINI_API_KEY")
            if not self.api_key:
                raise ValueError("No API key or service account credentials found.")
            self._init_with_api_key()
    
    def _init_with_service_account(self, creds_path: str):
        """Initialize using service account credentials."""
        try:
            from google import genai
            from google.oauth2 import service_account
            
            # Load credentials
            credentials = service_account.Credentials.from_service_account_file(
                creds_path,
                scopes=['https://www.googleapis.com/auth/cloud-platform']
            )
            
            # Get project ID from credentials file
            import json
            with open(creds_path) as f:
                creds_data = json.load(f)
                project_id = creds_data.get('project_id')
            
            # Initialize client with Vertex AI
            # Try global location for newer models
            self.client = genai.Client(
                vertexai=True,
                project=project_id,
                location="global",
                credentials=credentials
            )
            self.using_service_account = True
            print(f"[Gemini] Using service account with project: {project_id}")
            
        except Exception as e:
            print(f"[Gemini] Service account init failed: {e}")
            raise
    
    def _init_with_api_key(self):
        """Initialize using API key."""
        try:
            from google import genai
            
            self.client = genai.Client(api_key=self.api_key)
            self.using_service_account = False
            print("[Gemini] Using API key")
            
        except Exception as e:
            print(f"[Gemini] API key init failed: {e}")
            raise
    
    def load_image(self, image_path: Union[str, Path]) -> Image.Image:
        """Load an image from file path."""
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")
        return Image.open(path)
    
    def image_to_base64(self, image: Image.Image) -> str:
        """Convert PIL Image to base64 string."""
        import io
        buffer = io.BytesIO()
        # Convert to RGB if necessary
        if image.mode in ('RGBA', 'P'):
            image = image.convert('RGB')
        image.save(buffer, format="JPEG")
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
        from google.genai import types
        
        # Load image if path provided
        if isinstance(image, (str, Path)):
            img = self.load_image(image)
        else:
            img = image
        
        # Convert image to base64
        img_base64 = self.image_to_base64(img)
        
        # Create image part
        image_part = types.Part.from_bytes(
            data=base64.b64decode(img_base64),
            mime_type="image/jpeg"
        )
        
        # Create content
        contents = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=prompt),
                    image_part
                ]
            )
        ]
        
        # Generate response
        response = self.client.models.generate_content(
            model=self.model_id,
            contents=contents,
            config=types.GenerateContentConfig(
                temperature=0.3,
                top_p=0.95,
                max_output_tokens=16384,
            )
        )
        
        return response.text
    
    async def analyze_image(
        self,
        image: Union[str, Path, Image.Image],
        prompt: str
    ) -> str:
        """Async version of analyze_image_sync."""
        return self.analyze_image_sync(image, prompt)
    
    def analyze_multiple_images(
        self,
        images: list[Union[str, Path, Image.Image]],
        prompt: str
    ) -> str:
        """
        Analyze multiple images together.
        
        Args:
            images: List of image paths or PIL Image objects
            prompt: The analysis prompt
            
        Returns:
            Generated text response
        """
        from google.genai import types
        
        parts = [types.Part.from_text(text=prompt)]
        
        for img in images:
            if isinstance(img, (str, Path)):
                img = self.load_image(img)
            
            img_base64 = self.image_to_base64(img)
            image_part = types.Part.from_bytes(
                data=base64.b64decode(img_base64),
                mime_type="image/jpeg"
            )
            parts.append(image_part)
        
        contents = [types.Content(role="user", parts=parts)]
        
        response = self.client.models.generate_content(
            model=self.model_id,
            contents=contents,
            config=types.GenerateContentConfig(
                temperature=0.3,
                top_p=0.95,
                max_output_tokens=16384,
            )
        )
        
        return response.text

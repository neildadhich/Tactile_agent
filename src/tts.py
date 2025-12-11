"""
Text-to-Speech Module
=====================
Converts audio scripts to MP3 files using Google Cloud Text-to-Speech.
Uses service account authentication for Neural2/Wavenet voices.
"""

import os
import re
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


# Audio length configurations (based on ~150 words per minute speaking rate)
AUDIO_LENGTH_CONFIG = {
    "short": {
        "name": "Short (1-2 min)",
        "max_words": 300,
        "description": "Brief overview, key facts only"
    },
    "medium": {
        "name": "Medium (3-5 min)",
        "max_words": 750,
        "description": "Balanced coverage with main details"
    },
    "long": {
        "name": "Long (5-10 min)",
        "max_words": 1500,
        "description": "Comprehensive narration with full details"
    },
    "full": {
        "name": "Full (10+ min)",
        "max_words": 2500,
        "description": "Complete detailed narration"
    }
}


# Content mode configurations
CONTENT_MODE_CONFIG = {
    "teaching": {
        "name": "Teaching Mode",
        "description": "Educational explanations, concepts, definitions",
        "icon": "📚"
    },
    "storytelling": {
        "name": "Storytelling Mode", 
        "description": "Narrative reading, story flow, character voices",
        "icon": "📖"
    }
}


# Voice options for Google Cloud TTS
VOICE_OPTIONS = {
    "en-US-Neural2-F": {
        "name": "US Female (Neural2-F)",
        "language_code": "en-US",
        "description": "Natural US English female voice"
    },
    "en-US-Neural2-D": {
        "name": "US Male (Neural2-D)",
        "language_code": "en-US",
        "description": "Natural US English male voice"
    },
    "en-US-Neural2-J": {
        "name": "US Male (Neural2-J)",
        "language_code": "en-US",
        "description": "Natural US English male voice (alt)"
    },
    "en-GB-Neural2-A": {
        "name": "UK Female (Neural2-A)",
        "language_code": "en-GB",
        "description": "Natural British English female voice"
    },
    "en-GB-Neural2-B": {
        "name": "UK Male (Neural2-B)",
        "language_code": "en-GB",
        "description": "Natural British English male voice"
    },
    "en-US-Wavenet-F": {
        "name": "US Female (Wavenet-F)",
        "language_code": "en-US",
        "description": "High-quality US female voice"
    },
    "en-US-Wavenet-D": {
        "name": "US Male (Wavenet-D)",
        "language_code": "en-US",
        "description": "High-quality US male voice"
    }
}

DEFAULT_VOICE = "en-US-Neural2-F"


class TTSGenerator:
    """Generates audio files from text using Google Cloud Text-to-Speech."""
    
    def __init__(
        self,
        credentials_path: Optional[str] = None,
        voice_name: Optional[str] = None
    ):
        """
        Initialize the TTS generator.
        
        Args:
            credentials_path: Path to Google Cloud service account JSON file
            voice_name: Voice to use (e.g., "en-US-Neural2-F")
        """
        load_dotenv()
        
        # Get credentials path from env if not provided
        self.credentials_path = (
            credentials_path or 
            os.getenv("GOOGLE_TTS_CREDENTIALS") or 
            os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        )
        
        # Set environment variable for Google Cloud SDK
        if self.credentials_path:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = self.credentials_path
        
        self.voice_name = voice_name or os.getenv("GOOGLE_TTS_VOICE", DEFAULT_VOICE)
        self._client = None
    
    @property
    def client(self):
        """Lazy-load the Google Cloud TTS client."""
        if self._client is None:
            try:
                from google.cloud import texttospeech
                self._client = texttospeech.TextToSpeechClient()
            except Exception as e:
                print(f"[TTS] Failed to initialize client: {e}")
                return None
        return self._client
    
    @property
    def is_available(self) -> bool:
        """Check if TTS is configured and available."""
        if not self.credentials_path:
            return False
        
        # Check if credentials file exists
        if not Path(self.credentials_path).exists():
            return False
        
        return True
    
    def clean_script_for_tts(self, script: str) -> str:
        """
        Clean the audio script for TTS processing.
        Removes markdown formatting and converts markers to natural pauses.
        """
        text = script
        
        # Remove markdown headers
        text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
        
        # Remove markdown emphasis but keep the text
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        
        # Convert [PAUSE] markers to periods for natural pauses
        text = re.sub(r'\[PAUSE\]', '. ', text)
        
        # Remove [EMPHASIS] markers
        text = re.sub(r'\[/?EMPHASIS\]', '', text)
        text = re.sub(r'\[EMPHASIS\](.+?)\[/EMPHASIS\]', r'\1', text)
        text = re.sub(r'\[EMPHASIS\](.+?)\[END EMPHASIS\]', r'\1', text)
        
        # Remove other bracketed instructions
        text = re.sub(r'\[.*?\]', '', text)
        
        # Remove markdown code blocks
        text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
        
        # Remove horizontal rules
        text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
        
        # Clean up extra whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'  +', ' ', text)
        
        return text.strip()
    
    def generate_audio(
        self,
        text: str,
        output_path: str,
        speaking_rate: float = 0.9,
        pitch: float = 0.0
    ) -> Optional[str]:
        """
        Generate audio from text using Google Cloud TTS.
        
        Args:
            text: The text to convert to speech
            output_path: Path to save the MP3 file
            speaking_rate: Speed of speech (0.25 to 4.0, default 0.9 for clarity)
            pitch: Voice pitch adjustment (-20.0 to 20.0)
            
        Returns:
            Path to the generated audio file, or None if failed
        """
        if not self.is_available:
            print("[TTS] Google Cloud TTS not configured.")
            print("[TTS] Set GOOGLE_TTS_CREDENTIALS=/path/to/service-account.json in .env")
            return None
        
        if not text or not text.strip():
            print("[TTS] No text provided for audio generation.")
            return None
        
        # Clean the script for TTS
        clean_text = self.clean_script_for_tts(text)
        
        # Google Cloud TTS has a 5000 byte limit per request
        max_chars = 3000  # Lower limit to avoid timeouts
        if len(clean_text) > max_chars:
            print(f"[TTS] Text is {len(clean_text)} chars, splitting into chunks...")
            return self._generate_chunked_audio(clean_text, output_path, speaking_rate, pitch)
        
        return self._generate_single_audio(clean_text, output_path, speaking_rate, pitch)
    
    def _generate_single_audio(
        self,
        text: str,
        output_path: str,
        speaking_rate: float,
        pitch: float
    ) -> Optional[str]:
        """Generate audio for a single text chunk."""
        try:
            from google.cloud import texttospeech
            
            client = self.client
            if client is None:
                return None
            
            # Get voice config
            voice_config = VOICE_OPTIONS.get(self.voice_name, VOICE_OPTIONS[DEFAULT_VOICE])
            language_code = voice_config["language_code"]
            
            print(f"[TTS] Generating audio with {self.voice_name} ({len(text)} chars)...")
            
            # Build the synthesis input
            synthesis_input = texttospeech.SynthesisInput(text=text)
            
            # Build the voice request
            voice = texttospeech.VoiceSelectionParams(
                language_code=language_code,
                name=self.voice_name
            )
            
            # Select the audio format
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=speaking_rate,
                pitch=pitch
            )
            
            # Perform the text-to-speech request
            response = client.synthesize_speech(
                request={"input": synthesis_input, "voice": voice, "audio_config": audio_config},
                timeout=120  # 2 minute timeout
            )
            
            # Save audio file
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, "wb") as audio_file:
                audio_file.write(response.audio_content)
            
            print(f"[TTS] ✓ Audio saved: {output_path}")
            return str(output_path)
            
        except Exception as e:
            print(f"[TTS] Error: {e}")
            return None
    
    def _generate_chunked_audio(
        self,
        text: str,
        output_path: str,
        speaking_rate: float,
        pitch: float
    ) -> Optional[str]:
        """Generate audio for long text by splitting into chunks and concatenating."""
        try:
            from pydub import AudioSegment
            import tempfile
            
            # Split text into chunks at sentence boundaries
            chunks = self._split_into_chunks(text, max_chars=4500)
            print(f"[TTS] Split into {len(chunks)} chunks")
            
            # Generate audio for each chunk
            audio_segments = []
            temp_files = []
            
            for i, chunk in enumerate(chunks):
                print(f"[TTS] Processing chunk {i+1}/{len(chunks)}...")
                
                # Create temp file for this chunk
                temp_file = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
                temp_files.append(temp_file.name)
                temp_file.close()
                
                result = self._generate_single_audio(chunk, temp_file.name, speaking_rate, pitch)
                if result:
                    segment = AudioSegment.from_mp3(temp_file.name)
                    audio_segments.append(segment)
            
            # Concatenate all segments
            if audio_segments:
                combined = audio_segments[0]
                for segment in audio_segments[1:]:
                    # Add a small pause between chunks
                    combined += AudioSegment.silent(duration=500)  # 500ms pause
                    combined += segment
                
                # Export combined audio
                output_path = Path(output_path)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                combined.export(str(output_path), format="mp3")
                print(f"[TTS] ✓ Combined audio saved: {output_path}")
                
                # Clean up temp files
                for temp_file in temp_files:
                    try:
                        os.unlink(temp_file)
                    except:
                        pass
                
                return str(output_path)
            
            return None
            
        except ImportError:
            print("[TTS] pydub not installed. Processing first chunk only.")
            chunks = self._split_into_chunks(text, max_chars=4500)
            if chunks:
                return self._generate_single_audio(chunks[0], output_path, speaking_rate, pitch)
            return None
        except Exception as e:
            print(f"[TTS] Chunked audio generation failed: {e}")
            return None
    
    def _split_into_chunks(self, text: str, max_chars: int = 3000) -> list[str]:
        """Split text into chunks at sentence boundaries."""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 1 <= max_chars:
                current_chunk += (" " if current_chunk else "") + sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks


def get_tts_generator(
    credentials_path: Optional[str] = None,
    voice_name: Optional[str] = None
) -> TTSGenerator:
    """Factory function to create a TTS generator."""
    return TTSGenerator(credentials_path=credentials_path, voice_name=voice_name)


def get_audio_length_prompt(length: str) -> str:
    """
    Get the prompt modifier for the specified audio length.
    STRICT word count enforcement based on speaking rate (~150 words/minute).
    """
    config = AUDIO_LENGTH_CONFIG.get(length, AUDIO_LENGTH_CONFIG["medium"])
    max_words = config["max_words"]
    
    if length == "short":
        return f"""
**⚠️ STRICT LENGTH REQUIREMENT: SHORT (MAXIMUM {max_words} WORDS)**

You MUST write between 150-{max_words} words. Count your words.
Speaking rate: ~150 words/minute → {max_words} words = ~1-2 minutes.

RULES:
- Only the 2-3 most essential facts
- ONE sentence per concept maximum
- NO extended explanations or elaboration
- Brief tactile reference: "Feel the large circle on the left - that's Jupiter."
- Omit secondary details entirely
"""
    elif length == "medium":
        return f"""
**⚠️ STRICT LENGTH REQUIREMENT: MEDIUM (MAXIMUM {max_words} WORDS)**

You MUST write between 400-{max_words} words. Count your words.
Speaking rate: ~150 words/minute → {max_words} words = ~3-5 minutes.

RULES:
- Cover main concepts with key details
- 2-3 sentences per major concept
- Include tactile guidance for each diagram element
- Skip minor details and extended examples
"""
    elif length == "long":
        return f"""
**⚠️ STRICT LENGTH REQUIREMENT: LONG (MAXIMUM {max_words} WORDS)**

You MUST write between 800-{max_words} words. Count your words.
Speaking rate: ~150 words/minute → {max_words} words = ~5-10 minutes.

RULES:
- Comprehensive coverage of all content
- Detailed tactile guidance with exploration steps
- Include examples and elaboration
- Full explanations for each concept
"""
    else:  # full
        return f"""
**LENGTH REQUIREMENT: FULL ({max_words}+ WORDS, 10+ minutes)**

Write at least {max_words} words. No maximum limit.
Speaking rate: ~150 words/minute.

RULES:
- Complete, detailed narration of ALL content
- Extensive tactile guidance with step-by-step exploration
- Full examples, context, and elaboration
- Leave nothing out - comprehensive coverage
"""


def get_length_options() -> dict:
    """Get available audio length options."""
    return AUDIO_LENGTH_CONFIG


def get_voice_options() -> dict:
    """Get available voice options."""
    return VOICE_OPTIONS


def get_content_mode_options() -> dict:
    """Get available content mode options."""
    return CONTENT_MODE_CONFIG


def get_content_mode_prompt(mode: str) -> str:
    """
    Get the prompt modifier for the specified content mode.
    
    Args:
        mode: "teaching" or "storytelling"
    """
    if mode == "storytelling":
        return """
**📖 CONTENT MODE: STORYTELLING**

You are a NARRATOR reading a story, NOT a teacher explaining concepts.

STORYTELLING RULES:
- Read the story naturally as written, preserving the author's voice
- Use expressive narration with character voices when dialogue appears
- Create atmosphere and emotion through pacing and emphasis
- Do NOT explain concepts, themes, or vocabulary
- Do NOT add educational commentary or teaching moments
- Let the story speak for itself - just narrate
- Use [PAUSE] for dramatic effect and scene transitions
- Use [EMPHASIS] for important story moments

TACTILE GUIDANCE (for illustrations):
- Briefly describe what the illustration shows
- "The picture shows the main character standing in the rain..."
- Then continue with the story narration

AVOID:
- "This teaches us that..."
- "The lesson here is..."
- "Let's learn about..."
- Any explanatory or didactic language
"""
    else:  # teaching (default)
        return """
**📚 CONTENT MODE: TEACHING**

You are an EDUCATOR teaching concepts to a student.

TEACHING RULES:
- Explain concepts clearly and thoroughly
- Define vocabulary and key terms
- Break down complex ideas into simple steps
- Ask rhetorical questions to engage the learner
- Provide context and background information
- Connect new concepts to prior knowledge
- Use [PAUSE] after introducing new concepts
- Use [EMPHASIS] for key vocabulary

TACTILE GUIDANCE (for diagrams):
- Guide the student's hands through the diagram
- "Feel the circle on the left - this represents..."
- Explain what each element means educationally
"""

"""
Accessibility Conversion Agent
==============================
Two-pass system: Generate diagram first, then sync audio to it.
Supports both Gemini and OpenAI vision models.
"""

import os
import re
from pathlib import Path
from typing import Optional, Union
from dataclasses import dataclass

from .model_client import create_client, get_provider_for_model, PROVIDERS
from .input_handler import InputHandler, ProcessedPage
from .prompts import get_pass1_prompt, get_pass2_prompt, get_simple_prompt
from .output_parser import (
    OutputParser,
    FileGenerator,
    AccessibilityOutput
)


@dataclass
class ConversionResult:
    """Result of a single page conversion."""
    page: ProcessedPage
    output: AccessibilityOutput
    generated_files: dict[str, Path]
    warnings: list[str]
    success: bool
    error: Optional[str] = None


class AccessibilityAgent:
    """
    Main agent for converting textbook pages to accessible formats.
    
    This agent:
    1. Takes PDF/image input
    2. Uses AI Vision models (Gemini or OpenAI) for analysis
    3. Produces accessible outputs (Plan, Audio Script, SVG, Braille Text)
    4. Generates output files
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gemini-2.5-flash",
        provider: Optional[str] = None,
        output_dir: Optional[str] = None
    ):
        """
        Initialize the accessibility agent.
        
        Args:
            api_key: API key (falls back to env var based on provider)
            model_name: Which model to use (e.g., "gemini-2.5-flash", "gpt-4o")
            provider: "gemini" or "openai" (auto-detected from model_name if not provided)
            output_dir: Directory for output files
        """
        # Auto-detect provider from model name if not specified
        if provider is None:
            provider = get_provider_for_model(model_name)
        
        self.provider = provider
        self.model_name = model_name
        self.client = create_client(
            provider=provider,
            model_name=model_name,
            api_key=api_key
        )
        self.input_handler = InputHandler()
        self.parser = OutputParser()
        self.file_generator = FileGenerator(output_dir)
    
    def convert_page(
        self,
        page: ProcessedPage,
        mode: str = "full",
        audio_length: str = "medium",
        use_two_pass: bool = True,
        output_mode: str = "full",
        content_mode: str = "teaching"
    ) -> ConversionResult:
        """
        Convert a single page to accessible formats.
        
        Uses two-pass system for diagram-audio sync:
        - Pass 1: Generate diagram and structure map
        - Pass 2: Generate audio synced to the diagram
        
        Args:
            page: ProcessedPage object to convert
            mode: "full" for complete conversion, "simple" for single-pass
            audio_length: "short", "medium", "long", or "full" for narration length
            use_two_pass: Whether to use two-pass system for diagram sync
            output_mode: "full" for diagram+audio, "audio_only" for just audio
            content_mode: "teaching" or "storytelling"
            
        Returns:
            ConversionResult with all outputs and files
        """
        try:
            if output_mode == "audio_only":
                return self._convert_audio_only(page, audio_length, content_mode)
            elif use_two_pass and mode == "full":
                return self._convert_two_pass(page, audio_length, content_mode)
            else:
                return self._convert_single_pass(page, audio_length)
            
        except Exception as e:
            return ConversionResult(
                page=page,
                output=AccessibilityOutput(),
                generated_files={},
                warnings=[str(e)],
                success=False,
                error=str(e)
            )
    
    def _convert_two_pass(
        self,
        page: ProcessedPage,
        audio_length: str,
        content_mode: str = "teaching"
    ) -> ConversionResult:
        """
        Two-pass conversion for diagram-audio sync.
        
        Pass 1: Generate diagram + structure map
        Pass 2: Generate audio synced to diagram
        """
        # ===== PASS 1: Generate Diagram =====
        print("[Agent] Pass 1: Generating diagram and structure...")
        pass1_prompt = get_pass1_prompt()
        
        pass1_response = self.client.analyze_image_sync(
            page.image,
            pass1_prompt
        )
        
        # Extract diagram map from pass 1
        diagram_map = self._extract_diagram_map(pass1_response)
        svg_code = self._extract_section(pass1_response, r'\[SVG CODE\]', r'\[/SVG CODE\]')
        plan = self._extract_section(pass1_response, r'\[PLAN\]', r'\[/PLAN\]')
        diagram_reasoning = self._extract_section(pass1_response, r'\[DIAGRAM REASONING\]', r'\[/DIAGRAM REASONING\]')
        
        # Check if diagram was created
        has_diagram = svg_code and "no diagram" not in svg_code.lower()
        
        # ===== PASS 2: Generate Synced Audio =====
        print(f"[Agent] Pass 2: Generating audio ({content_mode} mode)...")
        
        if has_diagram:
            # Pass the diagram map to audio generation
            pass2_prompt = get_pass2_prompt(diagram_map, audio_length, content_mode)
        else:
            # No diagram - use simpler prompt
            pass2_prompt = get_pass2_prompt("No tactile diagram was created for this content.", audio_length, content_mode)
        
        pass2_response = self.client.analyze_image_sync(
            page.image,
            pass2_prompt
        )
        
        # Extract audio script and braille text from pass 2
        audio_script = self._extract_section(pass2_response, r'\[AUDIO SCRIPT\]', r'\[/AUDIO SCRIPT\]')
        braille_text = self._extract_section(pass2_response, r'\[BRAILLE TEXT\]', r'\[/BRAILLE TEXT\]')
        
        # Combine results
        output = AccessibilityOutput(
            plan=plan,
            diagram_reasoning=diagram_reasoning,
            audio_script=audio_script,
            svg_code=svg_code,
            braille_text=braille_text,
            raw_response=f"=== PASS 1 ===\n{pass1_response}\n\n=== PASS 2 ===\n{pass2_response}",
            source_file=page.source_file,
            page_number=page.page_number,
            model_used=self.model_name
        )
        
        # Validate and generate files
        warnings = self.parser.validate_output(output)
        if has_diagram:
            warnings.append("✓ Two-pass sync: Audio is synced to diagram structure")
        
        generated_files = self.file_generator.generate_all(output)
        
        return ConversionResult(
            page=page,
            output=output,
            generated_files=generated_files,
            warnings=warnings,
            success=True
        )
    
    def _convert_single_pass(
        self,
        page: ProcessedPage,
        audio_length: str
    ) -> ConversionResult:
        """Single-pass conversion (simpler, faster)."""
        prompt = get_simple_prompt(audio_length)
        
        raw_response = self.client.analyze_image_sync(
            page.image,
            prompt
        )
        
        output = self.parser.parse(raw_response)
        output.source_file = page.source_file
        output.page_number = page.page_number
        output.model_used = self.model_name
        
        warnings = self.parser.validate_output(output)
        generated_files = self.file_generator.generate_all(output)
        
        return ConversionResult(
            page=page,
            output=output,
            generated_files=generated_files,
            warnings=warnings,
            success=True
        )
    
    def _convert_audio_only(
        self,
        page: ProcessedPage,
        audio_length: str,
        content_mode: str = "teaching"
    ) -> ConversionResult:
        """Audio-only conversion (no diagram generation)."""
        from .prompts import get_audio_only_prompt
        
        print(f"[Agent] Generating audio-only narration ({content_mode} mode)...")
        prompt = get_audio_only_prompt(audio_length, content_mode)
        
        raw_response = self.client.analyze_image_sync(
            page.image,
            prompt
        )
        
        output = self.parser.parse(raw_response)
        output.source_file = page.source_file
        output.page_number = page.page_number
        output.model_used = self.model_name
        
        # Clear SVG since we're in audio-only mode
        output.svg_code = ""
        
        warnings = self.parser.validate_output(output)
        warnings = [w for w in warnings if "SVG" not in w and "svg" not in w.lower()]
        warnings.append("✓ Audio-only mode: No diagram generated")
        
        generated_files = self.file_generator.generate_all(output)
        
        return ConversionResult(
            page=page,
            output=output,
            generated_files=generated_files,
            warnings=warnings,
            success=True
        )
    
    def _extract_section(self, text: str, start_pattern: str, end_pattern: str) -> str:
        """Extract content between markers."""
        pattern = f'{start_pattern}(.*?){end_pattern}'
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return ""
    
    def _extract_diagram_map(self, text: str) -> str:
        """Extract the DIAGRAM_MAP section from pass 1 response."""
        # Try to find DIAGRAM MAP section
        map_content = self._extract_section(text, r'\[DIAGRAM MAP\]', r'\[/DIAGRAM MAP\]')
        
        if map_content:
            return map_content
        
        # Fallback: try to extract any DIAGRAM_MAP: block
        match = re.search(r'DIAGRAM_MAP:(.*?)(?=\[|$)', text, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # If no map found, create a basic description from SVG
        svg = self._extract_section(text, r'\[SVG CODE\]', r'\[/SVG CODE\]')
        if svg and "no diagram" not in svg.lower():
            # Extract element IDs from SVG
            ids = re.findall(r'id="([^"]+)"', svg)
            if ids:
                return f"Diagram contains elements: {', '.join(ids)}"
        
        return "No diagram structure available."
    
    def convert_file(
        self,
        file_path: Union[str, Path],
        pages: Optional[list[int]] = None,
        mode: str = "full",
        audio_length: str = "medium",
        output_mode: str = "full",
        content_mode: str = "teaching"
    ) -> list[ConversionResult]:
        """
        Convert a PDF or image file to accessible formats.
        
        Args:
            file_path: Path to the input file
            pages: For PDFs, specific pages to convert (0-indexed). None = all pages.
            mode: Conversion mode ("full" or "step1"-"step4")
            audio_length: "short", "medium", "long", or "full" for narration length
            output_mode: "full" for diagram+audio, "audio_only" for just audio
            content_mode: "teaching" or "storytelling"
            
        Returns:
            List of ConversionResult objects, one per page
        """
        # Load the file
        processed_pages = self.input_handler.load(file_path, pages)
        
        results = []
        for page in processed_pages:
            result = self.convert_page(page, mode, audio_length=audio_length, output_mode=output_mode, content_mode=content_mode)
            results.append(result)
        
        return results
    
    def convert_directory(
        self,
        directory: Union[str, Path],
        recursive: bool = False,
        mode: str = "full"
    ) -> list[ConversionResult]:
        """
        Convert all supported files in a directory.
        
        Args:
            directory: Path to directory
            recursive: Whether to search subdirectories
            mode: Conversion mode
            
        Returns:
            List of ConversionResult objects
        """
        processed_pages = self.input_handler.load_directory(directory, recursive)
        
        results = []
        for page in processed_pages:
            result = self.convert_page(page, mode)
            results.append(result)
        
        return results
    
    def quick_analyze(
        self,
        file_path: Union[str, Path],
        page_number: int = 0
    ) -> str:
        """
        Quick analysis of a single page - returns raw response without parsing.
        
        Useful for testing and debugging.
        
        Args:
            file_path: Path to input file
            page_number: Page to analyze (0-indexed)
            
        Returns:
            Raw response text from Gemini
        """
        pages = self.input_handler.load(file_path, [page_number])
        if not pages:
            raise ValueError(f"No page found at index {page_number}")
        
        prompt = get_simple_prompt()
        return self.client.analyze_image_sync(pages[0].image, prompt)


def create_agent(
    api_key: Optional[str] = None,
    model_name: str = "gemini-2.5-flash",
    provider: Optional[str] = None,
    output_dir: Optional[str] = None
) -> AccessibilityAgent:
    """
    Factory function to create an AccessibilityAgent.
    
    Args:
        api_key: API key (or set GEMINI_API_KEY / OPENAI_API_KEY env var)
        model_name: Model to use:
            - Gemini: "gemini-2.5-flash", "gemini-2.5-pro", "gemini-3-pro"
            - OpenAI: "gpt-4o", "gpt-4o-mini", "gpt-4-turbo"
        provider: "gemini" or "openai" (auto-detected if not provided)
        output_dir: Output directory for generated files
        
    Returns:
        Configured AccessibilityAgent instance
    """
    return AccessibilityAgent(
        api_key=api_key,
        model_name=model_name,
        provider=provider,
        output_dir=output_dir
    )


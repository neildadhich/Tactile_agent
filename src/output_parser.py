"""
Output Parser
=============
Parses Gemini's response and extracts structured accessibility content.
Generates output files in various formats.
"""

import re
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class AccessibilityOutput:
    """Structured output from the accessibility conversion."""
    
    plan: str = ""
    diagram_reasoning: str = ""  # NEW: Reasoning about diagram suitability
    audio_script: str = ""
    svg_code: str = ""
    braille_text: str = ""
    raw_response: str = ""
    
    # Metadata
    source_file: str = ""
    page_number: int = 1
    processed_at: str = field(default_factory=lambda: datetime.now().isoformat())
    model_used: str = ""
    
    @property
    def has_svg(self) -> bool:
        """Check if SVG diagrams were generated."""
        if not self.svg_code:
            return False
        svg_lower = self.svg_code.lower()
        # Check for indicators that no diagram was created
        no_diagram_indicators = [
            "no tactile diagrams",
            "no diagram created",
            "no diagram needed",
            "no diagram -",
        ]
        return not any(indicator in svg_lower for indicator in no_diagram_indicators)
    
    @property
    def diagram_decision(self) -> str:
        """Extract the diagram decision from reasoning."""
        if not self.diagram_reasoning:
            return "unknown"
        reasoning_lower = self.diagram_reasoning.lower()
        if "no diagram" in reasoning_lower and "decision:" in reasoning_lower:
            return "no_diagram"
        elif "simplified diagram" in reasoning_lower:
            return "simplified"
        elif "create diagram" in reasoning_lower:
            return "create"
        return "unknown"
    
    @property
    def svg_diagrams(self) -> list[dict]:
        """Extract individual SVG diagrams from the SVG code section."""
        if not self.has_svg:
            return []
        
        diagrams = []
        # Match SVG blocks
        svg_pattern = r'<svg[^>]*>.*?</svg>'
        matches = re.findall(svg_pattern, self.svg_code, re.DOTALL)
        
        # Also try to extract figure titles
        title_pattern = r'### Figure (\d+):\s*([^\n]+)'
        titles = re.findall(title_pattern, self.svg_code)
        
        for i, svg in enumerate(matches):
            title = titles[i] if i < len(titles) else (str(i + 1), f"Diagram {i + 1}")
            diagrams.append({
                'figure_number': title[0],
                'title': title[1].strip(),
                'svg': svg
            })
        
        return diagrams


class OutputParser:
    """Parses the raw response from Gemini into structured output."""
    
    # Section markers
    SECTION_PATTERNS = {
        'plan': (r'\[PLAN\]', r'\[/PLAN\]'),
        'diagram_reasoning': (r'\[DIAGRAM REASONING\]', r'\[/DIAGRAM REASONING\]'),
        'audio_script': (r'\[AUDIO SCRIPT\]', r'\[/AUDIO SCRIPT\]'),
        'svg_code': (r'\[SVG CODE\]', r'\[/SVG CODE\]'),
        'braille_text': (r'\[BRAILLE TEXT\]', r'\[/BRAILLE TEXT\]'),
    }
    
    def parse(self, raw_response: str) -> AccessibilityOutput:
        """
        Parse the raw response into structured output.
        
        Args:
            raw_response: The raw text response from Gemini
            
        Returns:
            AccessibilityOutput with all sections extracted
        """
        output = AccessibilityOutput(raw_response=raw_response)
        
        for section_name, (start_marker, end_marker) in self.SECTION_PATTERNS.items():
            content = self._extract_section(raw_response, start_marker, end_marker)
            setattr(output, section_name, content)
        
        return output
    
    def _extract_section(
        self,
        text: str,
        start_marker: str,
        end_marker: str
    ) -> str:
        """Extract content between markers."""
        pattern = f'{start_marker}(.*?){end_marker}'
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        
        if match:
            return match.group(1).strip()
        return ""
    
    def validate_output(self, output: AccessibilityOutput) -> list[str]:
        """
        Validate that the output contains all required sections.
        
        Returns:
            List of validation warnings (empty if all valid)
        """
        warnings = []
        
        if not output.plan:
            warnings.append("Missing [PLAN] section")
        if not output.audio_script:
            warnings.append("Missing [AUDIO SCRIPT] section")
        
        # SVG is optional if diagram reasoning says it's not needed
        if not output.svg_code and output.diagram_decision != "no_diagram":
            warnings.append("Missing [SVG CODE] section")
        
        if not output.braille_text:
            warnings.append("Missing [BRAILLE TEXT] section")
        
        # Check for placeholder content
        placeholder_indicators = [
            "[insert",
            "[add",
            "[your",
            "lorem ipsum",
            "[placeholder",
        ]
        
        for indicator in placeholder_indicators:
            if indicator in output.braille_text.lower():
                warnings.append(f"Possible placeholder content detected in braille text: '{indicator}'")
            if indicator in output.audio_script.lower():
                warnings.append(f"Possible placeholder content detected in audio script: '{indicator}'")
        
        return warnings


class FileGenerator:
    """Generates output files from parsed accessibility content."""
    
    def __init__(self, output_dir: Optional[str] = None, enable_tts: bool = True):
        """
        Initialize the file generator.
        
        Args:
            output_dir: Directory for output files. Defaults to ./output
            enable_tts: Whether to generate audio files (requires Google Cloud TTS credentials)
        """
        self.output_dir = Path(output_dir) if output_dir else Path("./output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.enable_tts = enable_tts
        self._tts_generator = None
    
    @property
    def tts_generator(self):
        """Lazy-load the TTS generator."""
        if self._tts_generator is None:
            from .tts import get_tts_generator
            self._tts_generator = get_tts_generator()
        return self._tts_generator
    
    def _get_base_filename(self, source: str, page: int) -> str:
        """Generate base filename from source and page number."""
        source_name = Path(source).stem if source else "document"
        return f"{source_name}_page{page}"
    
    def generate_all(
        self,
        output: AccessibilityOutput,
        base_name: Optional[str] = None
    ) -> dict[str, Path]:
        """
        Generate all output files.
        
        Args:
            output: The parsed accessibility output
            base_name: Optional base name for files (defaults to source-based name)
            
        Returns:
            Dictionary mapping file type to generated file path
        """
        if base_name is None:
            base_name = self._get_base_filename(output.source_file, output.page_number)
        
        generated_files = {}
        
        # Generate each file type
        if output.plan:
            path = self.generate_plan(output.plan, base_name)
            generated_files['plan'] = path
        
        if output.audio_script:
            path = self.generate_audio_script(output.audio_script, base_name)
            generated_files['audio_script'] = path
            
            # Generate MP3 audio file if TTS is enabled
            if self.enable_tts:
                audio_path = self.generate_audio_file(output.audio_script, base_name)
                if audio_path:
                    generated_files['audio_mp3'] = audio_path
        
        if output.has_svg:
            paths = self.generate_svg_files(output, base_name)
            generated_files['svg'] = paths
        
        if output.braille_text:
            braille_paths = self.generate_braille_text(output.braille_text, base_name)
            generated_files['braille'] = braille_paths.get('md')
            if 'brf' in braille_paths:
                generated_files['brf'] = braille_paths.get('brf')
        
        # Generate combined file
        combined_path = self.generate_combined(output, base_name)
        generated_files['combined'] = combined_path
        
        return generated_files
    
    def generate_audio_file(self, audio_script: str, base_name: str) -> Optional[Path]:
        """Generate MP3 audio file from the audio script using TTS."""
        if not self.tts_generator.is_available:
            return None
        
        output_path = self.output_dir / f"{base_name}_narration.mp3"
        
        result = self.tts_generator.generate_audio(audio_script, str(output_path))
        
        if result:
            return Path(result)
        return None
    
    def generate_plan(self, plan: str, base_name: str) -> Path:
        """Generate the pedagogical plan file."""
        path = self.output_dir / f"{base_name}_plan.md"
        content = f"""# Pedagogical Plan

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

{plan}
"""
        path.write_text(content)
        return path
    
    def generate_audio_script(self, script: str, base_name: str) -> Path:
        """Generate the audio script file."""
        path = self.output_dir / f"{base_name}_audio_script.md"
        content = f"""# Audio Description Script

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

*This script is designed for Text-to-Speech (TTS) delivery.*
*Read slowly and clearly. Pause at [PAUSE] markers.*

---

{script}
"""
        path.write_text(content)
        return path
    
    def generate_svg_files(self, output: AccessibilityOutput, base_name: str) -> list[Path]:
        """Generate individual SVG files for each diagram."""
        paths = []
        
        for diagram in output.svg_diagrams:
            fig_num = diagram['figure_number']
            title = diagram['title']
            svg = diagram['svg']
            
            # Clean up SVG
            svg = self._clean_svg(svg)
            
            filename = f"{base_name}_figure{fig_num}.svg"
            path = self.output_dir / filename
            path.write_text(svg)
            paths.append(path)
        
        # If no individual diagrams found but SVG content exists,
        # save the raw SVG section for manual extraction
        if not paths and output.svg_code:
            path = self.output_dir / f"{base_name}_diagrams.md"
            path.write_text(f"# Tactile Diagrams\n\n{output.svg_code}")
            paths.append(path)
        
        return paths
    
    def _clean_svg(self, svg: str) -> str:
        """Clean and validate SVG code."""
        # Remove markdown code block markers if present
        svg = re.sub(r'```svg\s*', '', svg)
        svg = re.sub(r'```\s*$', '', svg)
        svg = svg.strip()
        
        # Ensure proper XML declaration
        if not svg.startswith('<?xml'):
            svg = '<?xml version="1.0" encoding="UTF-8"?>\n' + svg
        
        return svg
    
    def generate_braille_text(self, braille_text: str, base_name: str) -> dict[str, Path]:
        """
        Generate Braille text files in multiple formats.
        
        Returns:
            Dictionary with paths to:
            - 'md': Markdown version for reading
            - 'txt': Plain text version
            - 'brf': BRF file for hardware devices
        """
        paths = {}
        
        # Generate markdown version for reading
        md_path = self.output_dir / f"{base_name}_braille.md"
        md_path.write_text(braille_text)
        paths['md'] = md_path
        
        # Generate plain text version
        txt_path = self.output_dir / f"{base_name}_braille.txt"
        plain_text = self._markdown_to_plain(braille_text)
        txt_path.write_text(plain_text)
        paths['txt'] = txt_path
        
        # Generate BRF file for hardware braille devices
        try:
            from .braille_converter import BrailleConverter
            converter = BrailleConverter(line_width=40)
            brf_path = self.output_dir / f"{base_name}.brf"
            converter.save_brf(plain_text, str(brf_path))
            paths['brf'] = brf_path
            print(f"[BRF] ✓ Braille file saved: {brf_path}")
        except Exception as e:
            print(f"[BRF] Warning: Could not generate BRF file: {e}")
        
        return paths
    
    def _markdown_to_plain(self, markdown: str) -> str:
        """Convert markdown to plain text suitable for BRF conversion."""
        text = markdown
        
        # Convert headers to uppercase with underlines
        text = re.sub(r'^# (.+)$', r'\n\1\n' + '=' * 40, text, flags=re.MULTILINE)
        text = re.sub(r'^## (.+)$', r'\n\1\n' + '-' * 30, text, flags=re.MULTILINE)
        text = re.sub(r'^### (.+)$', r'\n\1\n' + '-' * 20, text, flags=re.MULTILINE)
        text = re.sub(r'^#### (.+)$', r'\n\1', text, flags=re.MULTILINE)
        
        # Remove emphasis markers but keep text
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        
        # Clean up extra whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def generate_combined(self, output: AccessibilityOutput, base_name: str) -> Path:
        """Generate a combined file with all sections."""
        path = self.output_dir / f"{base_name}_complete.md"
        
        # Build diagram reasoning section if available
        reasoning_section = ""
        if output.diagram_reasoning:
            reasoning_section = f"""

---

# Part 2: Diagram Reasoning

{output.diagram_reasoning}
"""

        content = f"""# Complete Accessibility Conversion

**Source:** {output.source_file or 'Unknown'}  
**Page:** {output.page_number}  
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Model:** {output.model_used or 'Gemini Pro Vision'}

---

# Part 1: Pedagogical Plan

{output.plan}
{reasoning_section}
---

# Part 3: Audio Description Script

{output.audio_script}

---

# Part 4: Tactile Diagrams (SVG)

{output.svg_code}

---

# Part 5: Braille-Ready Text

{output.braille_text}

---

*End of accessibility conversion.*
"""
        path.write_text(content)
        return path


def get_parser() -> OutputParser:
    """Factory function to get an OutputParser instance."""
    return OutputParser()


def get_file_generator(output_dir: Optional[str] = None) -> FileGenerator:
    """Factory function to get a FileGenerator instance."""
    return FileGenerator(output_dir)


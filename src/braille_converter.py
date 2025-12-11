"""
Braille Converter
=================
Converts text to Braille Ready Format (.brf) for hardware devices.
Uses ASCII Braille representation compatible with embossers.

BRF Format:
- Uses ASCII characters to represent 6-dot braille cells
- Standard North American ASCII Braille encoding
- Line length typically 40 characters (standard braille display width)
"""

import re
from pathlib import Path
from typing import Optional


# ASCII Braille mapping (North American Computer Braille Code)
# Each ASCII character maps to a braille pattern represented by dots 1-6
# The BRF format uses these ASCII characters directly

# Grade 1 (Uncontracted) Braille - Letter-by-letter translation
BRAILLE_MAP = {
    # Letters (lowercase)
    'a': 'A', 'b': 'B', 'c': 'C', 'd': 'D', 'e': 'E',
    'f': 'F', 'g': 'G', 'h': 'H', 'i': 'I', 'j': 'J',
    'k': 'K', 'l': 'L', 'm': 'M', 'n': 'N', 'o': 'O',
    'p': 'P', 'q': 'Q', 'r': 'R', 's': 'S', 't': 'T',
    'u': 'U', 'v': 'V', 'w': 'W', 'x': 'X', 'y': 'Y',
    'z': 'Z',
    
    # Numbers use number indicator (#) followed by letter
    '0': '#J', '1': '#A', '2': '#B', '3': '#C', '4': '#D',
    '5': '#E', '6': '#F', '7': '#G', '8': '#H', '9': '#I',
    
    # Punctuation
    '.': '4',      # Period (dots 2-5-6)
    ',': '1',      # Comma (dot 2)
    ';': '2',      # Semicolon (dots 2-3)
    ':': '3',      # Colon (dots 2-5)
    '!': '6',      # Exclamation (dots 2-3-5)
    '?': '8',      # Question mark (dots 2-3-6)
    "'": "'",      # Apostrophe (dot 3)
    '"': '0',      # Quote (dots 3-5-6) - opening
    '-': '-',      # Hyphen (dots 3-6)
    '(': '"',      # Open paren (dots 1-2-3-5-6)
    ')': '"',      # Close paren (dots 2-3-4-5-6)
    '/': '_',      # Slash
    
    # Special
    ' ': ' ',      # Space
    '\n': '\n',    # Newline
    '\t': '  ',    # Tab as double space
}

# Capital letter indicator
CAPITAL_INDICATOR = ','  # Dot 6

# Number indicator  
NUMBER_INDICATOR = '#'   # Dots 3-4-5-6


class BrailleConverter:
    """
    Converts plain text to BRF (Braille Ready Format).
    
    Supports:
    - Grade 1 (uncontracted) braille
    - ASCII Braille output for embossers
    - Standard 40-character line width
    """
    
    def __init__(self, line_width: int = 40, grade: int = 1):
        """
        Initialize the braille converter.
        
        Args:
            line_width: Characters per line (default 40 for standard displays)
            grade: Braille grade (1 = uncontracted, 2 = contracted)
                   Note: Grade 2 requires external library for full support
        """
        self.line_width = line_width
        self.grade = grade
    
    def text_to_braille(self, text: str) -> str:
        """
        Convert plain text to ASCII Braille.
        
        Args:
            text: Plain text to convert
            
        Returns:
            ASCII Braille string
        """
        result = []
        in_number = False
        
        for char in text:
            # Handle uppercase
            if char.isupper():
                result.append(CAPITAL_INDICATOR)
                char = char.lower()
            
            # Handle numbers
            if char.isdigit():
                if not in_number:
                    in_number = True
                braille_char = BRAILLE_MAP.get(char, char)
                result.append(braille_char)
            else:
                in_number = False
                
                # Look up character in map
                if char.lower() in BRAILLE_MAP:
                    result.append(BRAILLE_MAP[char.lower()])
                else:
                    # Unknown characters become space
                    if char not in ['\n', '\r']:
                        result.append(' ')
                    elif char == '\n':
                        result.append('\n')
        
        return ''.join(result)
    
    def format_brf(self, braille_text: str) -> str:
        """
        Format braille text for BRF file.
        
        Applies:
        - Line wrapping at word boundaries
        - Standard BRF formatting conventions
        
        Args:
            braille_text: ASCII Braille text
            
        Returns:
            Formatted BRF content
        """
        lines = []
        
        for paragraph in braille_text.split('\n'):
            if not paragraph.strip():
                lines.append('')
                continue
            
            # Word wrap
            words = paragraph.split(' ')
            current_line = []
            current_length = 0
            
            for word in words:
                word_len = len(word)
                
                if current_length + word_len + 1 <= self.line_width:
                    current_line.append(word)
                    current_length += word_len + 1
                else:
                    if current_line:
                        lines.append(' '.join(current_line))
                    current_line = [word]
                    current_length = word_len
            
            if current_line:
                lines.append(' '.join(current_line))
        
        return '\n'.join(lines)
    
    def convert(self, text: str) -> str:
        """
        Full conversion from plain text to formatted BRF.
        
        Args:
            text: Plain text to convert
            
        Returns:
            Formatted BRF content ready for file
        """
        # Clean up markdown formatting
        text = self._clean_markdown(text)
        
        # Convert to braille
        braille = self.text_to_braille(text)
        
        # Format for BRF
        brf = self.format_brf(braille)
        
        return brf
    
    def _clean_markdown(self, text: str) -> str:
        """Remove markdown formatting for plain text."""
        # Remove headers (keep text)
        text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
        
        # Remove bold/italic markers
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'__(.+?)__', r'\1', text)
        text = re.sub(r'_(.+?)_', r'\1', text)
        
        # Remove links [text](url) -> text
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        
        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', '', text)
        text = re.sub(r'`([^`]+)`', r'\1', text)
        
        # Remove horizontal rules
        text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
        
        # Clean up extra whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def save_brf(self, text: str, output_path: str) -> Path:
        """
        Convert text and save to BRF file.
        
        Args:
            text: Plain text to convert
            output_path: Path for output .brf file
            
        Returns:
            Path to saved file
        """
        brf_content = self.convert(text)
        
        path = Path(output_path)
        path.write_text(brf_content, encoding='ascii', errors='replace')
        
        return path


def get_braille_converter(line_width: int = 40) -> BrailleConverter:
    """Factory function to get a BrailleConverter instance."""
    return BrailleConverter(line_width=line_width)


# Quick conversion function
def text_to_brf(text: str, output_path: Optional[str] = None) -> str:
    """
    Quick function to convert text to BRF.
    
    Args:
        text: Plain text to convert
        output_path: Optional path to save .brf file
        
    Returns:
        BRF content as string
    """
    converter = BrailleConverter()
    brf = converter.convert(text)
    
    if output_path:
        Path(output_path).write_text(brf, encoding='ascii', errors='replace')
    
    return brf


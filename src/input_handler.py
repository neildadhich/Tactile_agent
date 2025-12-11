"""
Input Handler
=============
Processes various input formats: PDF, images, URLs.
Converts everything to PIL Images for Gemini analysis.
"""

import os
from pathlib import Path
from typing import Union, Optional
from dataclasses import dataclass
from PIL import Image
import fitz  # PyMuPDF


@dataclass
class ProcessedPage:
    """Represents a processed page ready for analysis."""
    image: Image.Image
    page_number: int
    source_file: str
    width: int
    height: int
    
    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height


class InputHandler:
    """Handles loading and preprocessing of input documents."""
    
    # Supported image formats
    IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'}
    
    # DPI for PDF to image conversion (higher = better quality but larger)
    DEFAULT_DPI = 200
    
    def __init__(self, dpi: int = DEFAULT_DPI):
        """
        Initialize the input handler.
        
        Args:
            dpi: Resolution for PDF rendering
        """
        self.dpi = dpi
    
    def is_pdf(self, path: Union[str, Path]) -> bool:
        """Check if file is a PDF."""
        return Path(path).suffix.lower() == '.pdf'
    
    def is_image(self, path: Union[str, Path]) -> bool:
        """Check if file is a supported image format."""
        return Path(path).suffix.lower() in self.IMAGE_EXTENSIONS
    
    def load_pdf(
        self,
        pdf_path: Union[str, Path],
        pages: Optional[list[int]] = None
    ) -> list[ProcessedPage]:
        """
        Load a PDF file and convert pages to images.
        
        Args:
            pdf_path: Path to PDF file
            pages: Optional list of page numbers to load (0-indexed).
                   If None, loads all pages.
        
        Returns:
            List of ProcessedPage objects
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        doc = fitz.open(pdf_path)
        processed_pages = []
        
        # Determine which pages to process
        page_indices = pages if pages is not None else range(len(doc))
        
        for page_num in page_indices:
            if page_num >= len(doc):
                continue
                
            page = doc[page_num]
            
            # Render page to image at specified DPI
            # zoom factor: dpi / 72 (PDF default is 72 DPI)
            zoom = self.dpi / 72
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            processed_pages.append(ProcessedPage(
                image=img,
                page_number=page_num + 1,  # 1-indexed for display
                source_file=str(pdf_path),
                width=pix.width,
                height=pix.height
            ))
        
        doc.close()
        return processed_pages
    
    def load_image(self, image_path: Union[str, Path]) -> ProcessedPage:
        """
        Load a single image file.
        
        Args:
            image_path: Path to image file
            
        Returns:
            ProcessedPage object
        """
        image_path = Path(image_path)
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        img = Image.open(image_path)
        
        # Convert to RGB if necessary (handles RGBA, palette modes, etc.)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        return ProcessedPage(
            image=img,
            page_number=1,
            source_file=str(image_path),
            width=img.width,
            height=img.height
        )
    
    def load(
        self,
        path: Union[str, Path],
        pages: Optional[list[int]] = None
    ) -> list[ProcessedPage]:
        """
        Load any supported file type.
        
        Args:
            path: Path to file (PDF or image)
            pages: For PDFs, optional list of pages to load
            
        Returns:
            List of ProcessedPage objects
        """
        path = Path(path)
        
        if self.is_pdf(path):
            return self.load_pdf(path, pages)
        elif self.is_image(path):
            return [self.load_image(path)]
        else:
            raise ValueError(
                f"Unsupported file type: {path.suffix}. "
                f"Supported: PDF, {', '.join(self.IMAGE_EXTENSIONS)}"
            )
    
    def load_directory(
        self,
        directory: Union[str, Path],
        recursive: bool = False
    ) -> list[ProcessedPage]:
        """
        Load all supported files from a directory.
        
        Args:
            directory: Path to directory
            recursive: Whether to search subdirectories
            
        Returns:
            List of ProcessedPage objects, sorted by filename
        """
        directory = Path(directory)
        if not directory.is_dir():
            raise NotADirectoryError(f"Not a directory: {directory}")
        
        pattern = '**/*' if recursive else '*'
        files = sorted(directory.glob(pattern))
        
        all_pages = []
        for f in files:
            if f.is_file() and (self.is_pdf(f) or self.is_image(f)):
                all_pages.extend(self.load(f))
        
        return all_pages
    
    def preprocess_for_tactile(
        self,
        image: Image.Image,
        enhance_contrast: bool = True
    ) -> Image.Image:
        """
        Preprocess image to help with tactile diagram extraction.
        
        Args:
            image: Input image
            enhance_contrast: Whether to enhance contrast
            
        Returns:
            Preprocessed image
        """
        from PIL import ImageEnhance, ImageFilter
        
        # Convert to grayscale for analysis
        gray = image.convert('L')
        
        if enhance_contrast:
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(gray)
            gray = enhancer.enhance(1.5)
        
        # Apply slight sharpening to help with edge detection
        gray = gray.filter(ImageFilter.SHARPEN)
        
        return gray.convert('RGB')


def get_input_handler() -> InputHandler:
    """Factory function to get configured InputHandler."""
    return InputHandler()


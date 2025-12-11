#!/usr/bin/env python3
"""
Example Usage of the Braille Accessibility Agent
=================================================

This script demonstrates how to use the agent programmatically.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent import create_agent
from src.input_handler import InputHandler


def example_basic_conversion():
    """Basic example: Convert a single file."""
    
    # Create the agent
    agent = create_agent(
        model_name="gemini-1.5-pro",
        output_dir="./output"
    )
    
    # Convert a file (replace with your actual file)
    input_file = "sample_page.png"
    
    if not Path(input_file).exists():
        print(f"Note: Create {input_file} to test this example")
        return
    
    results = agent.convert_file(input_file)
    
    for result in results:
        if result.success:
            print(f"✓ Converted page {result.page.page_number}")
            print(f"  Plan: {len(result.output.plan)} chars")
            print(f"  Audio: {len(result.output.audio_script)} chars")
            print(f"  SVG: {'Yes' if result.output.has_svg else 'No'}")
            print(f"  Braille: {len(result.output.braille_text)} chars")
            print(f"  Files: {list(result.generated_files.keys())}")
        else:
            print(f"✗ Failed: {result.error}")


def example_pdf_pages():
    """Example: Convert specific PDF pages."""
    
    agent = create_agent(
        model_name="gemini-1.5-flash",  # Faster model for batch
        output_dir="./output/pdf_example"
    )
    
    # Convert pages 1, 3, and 5 (0-indexed: 0, 2, 4)
    results = agent.convert_file(
        "textbook.pdf",
        pages=[0, 2, 4]
    )
    
    print(f"Converted {sum(1 for r in results if r.success)}/{len(results)} pages")


def example_quick_analyze():
    """Example: Quick analysis without file generation."""
    
    agent = create_agent()
    
    # Get raw response for debugging
    response = agent.quick_analyze("diagram.png")
    print(response)


def example_custom_processing():
    """Example: Custom processing with direct access to components."""
    
    from src.gemini_client import GeminiClient
    from src.input_handler import InputHandler
    from src.output_parser import OutputParser
    from src.prompts import get_full_prompt
    
    # Create components separately
    client = GeminiClient(model_name="gemini-1.5-pro")
    handler = InputHandler()
    parser = OutputParser()
    
    # Load a specific page
    pages = handler.load("textbook.pdf", pages=[0])
    page = pages[0]
    
    # Preprocess for tactile analysis
    enhanced = handler.preprocess_for_tactile(page.image, enhance_contrast=True)
    
    # Analyze with custom preprocessing
    prompt = get_full_prompt()
    response = client.analyze_image_sync(enhanced, prompt)
    
    # Parse response
    output = parser.parse(response)
    
    # Access specific sections
    print("=== PLAN ===")
    print(output.plan[:500])
    
    print("\n=== AUDIO SCRIPT ===")
    print(output.audio_script[:500])
    
    print("\n=== BRAILLE TEXT ===")
    print(output.braille_text[:500])


def example_batch_directory():
    """Example: Process all files in a directory."""
    
    agent = create_agent(
        model_name="gemini-1.5-flash",
        output_dir="./output/batch"
    )
    
    results = agent.convert_directory(
        "./input_pages",
        recursive=True
    )
    
    # Summary
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    print(f"\n{'='*50}")
    print(f"Batch Processing Complete")
    print(f"{'='*50}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")
    
    if failed:
        print("\nFailed files:")
        for r in failed:
            print(f"  - {r.page.source_file}: {r.error}")


if __name__ == '__main__':
    print("Braille Accessibility Agent - Example Usage")
    print("=" * 50)
    
    # Run the basic example
    example_basic_conversion()


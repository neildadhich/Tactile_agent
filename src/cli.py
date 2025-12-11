"""
Command Line Interface
======================
Beautiful CLI for the Accessibility Conversion Agent.
"""

import os
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.markdown import Markdown
from rich import print as rprint
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

console = Console()


def print_banner():
    """Print the application banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║   ██████╗ ██████╗  █████╗ ██╗██╗     ██╗     ███████╗           ║
║   ██╔══██╗██╔══██╗██╔══██╗██║██║     ██║     ██╔════╝           ║
║   ██████╔╝██████╔╝███████║██║██║     ██║     █████╗             ║
║   ██╔══██╗██╔══██╗██╔══██║██║██║     ██║     ██╔══╝             ║
║   ██████╔╝██║  ██║██║  ██║██║███████╗███████╗███████╗           ║
║   ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝╚══════╝╚══════╝╚══════╝           ║
║                                                                  ║
║   Accessibility Conversion Agent                                 ║
║   Making Textbooks Accessible for Visually Impaired Students    ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """
    Braille Accessibility Agent - Convert textbooks to accessible formats.
    
    This tool converts PDF and image files of textbook pages into:
    
    • Pedagogical Plans for instructors
    
    • Audio Description Scripts with tactile guidance
    
    • Tactile SVG Diagrams for embossing
    
    • Braille-Ready Text for BRF conversion
    """
    pass


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), default='./output',
              help='Output directory for generated files')
@click.option('--model', '-m', default='gemini-1.5-pro',
              type=click.Choice(['gemini-1.5-pro', 'gemini-1.5-flash', 'gemini-2.0-flash']),
              help='Gemini model to use')
@click.option('--pages', '-p', default=None,
              help='Pages to convert (e.g., "1,3,5" or "1-5"). PDF only.')
@click.option('--api-key', envvar='GEMINI_API_KEY',
              help='Gemini API key (or set GEMINI_API_KEY env var)')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def convert(input_file: str, output: str, model: str, pages: Optional[str], 
            api_key: Optional[str], verbose: bool):
    """
    Convert a textbook page to accessible formats.
    
    INPUT_FILE: Path to PDF or image file to convert.
    
    Examples:
    
        braille convert textbook.pdf
        
        braille convert page.png --output ./accessible
        
        braille convert textbook.pdf --pages 1,3,5
    """
    print_banner()
    
    if not api_key:
        console.print("\n[bold red]Error:[/] No API key provided.", style="red")
        console.print("Set the GEMINI_API_KEY environment variable or use --api-key option.")
        console.print("\nGet your API key at: https://makersuite.google.com/app/apikey")
        sys.exit(1)
    
    # Parse pages if provided
    page_list = None
    if pages:
        page_list = parse_page_range(pages)
    
    # Import here to avoid slow startup
    from .agent import create_agent
    
    try:
        console.print(f"\n[bold]Input:[/] {input_file}")
        console.print(f"[bold]Output:[/] {output}")
        console.print(f"[bold]Model:[/] {model}\n")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            
            # Create agent
            task = progress.add_task("Initializing agent...", total=100)
            agent = create_agent(
                api_key=api_key,
                model_name=model,
                output_dir=output
            )
            progress.update(task, completed=20)
            
            # Load and convert
            progress.update(task, description="Loading input file...")
            progress.update(task, completed=40)
            
            progress.update(task, description="Analyzing with Gemini Pro Vision...")
            results = agent.convert_file(input_file, page_list)
            progress.update(task, completed=100)
        
        # Display results
        console.print("\n")
        
        for result in results:
            if result.success:
                display_success(result, verbose)
            else:
                display_error(result)
        
        # Summary
        successful = sum(1 for r in results if r.success)
        console.print(Panel(
            f"[bold green]✓[/] Converted {successful}/{len(results)} pages successfully",
            title="Summary",
            border_style="green"
        ))
        
    except Exception as e:
        console.print(f"\n[bold red]Error:[/] {str(e)}", style="red")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--api-key', envvar='GEMINI_API_KEY',
              help='Gemini API key')
def analyze(input_file: str, api_key: Optional[str]):
    """
    Quick analysis of a page - outputs raw response.
    
    Useful for testing and debugging.
    """
    print_banner()
    
    if not api_key:
        console.print("\n[bold red]Error:[/] No API key provided.", style="red")
        sys.exit(1)
    
    from .agent import create_agent
    
    console.print(f"\n[bold]Analyzing:[/] {input_file}\n")
    
    with console.status("[bold green]Analyzing with Gemini..."):
        agent = create_agent(api_key=api_key)
        response = agent.quick_analyze(input_file)
    
    console.print(Markdown(response))


@cli.command()
def models():
    """List available Gemini models."""
    print_banner()
    
    table = Table(title="Available Models")
    table.add_column("Model Name", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("Best For", style="green")
    
    table.add_row(
        "gemini-1.5-pro",
        "Most capable model with large context",
        "Complex pages, detailed analysis"
    )
    table.add_row(
        "gemini-1.5-flash",
        "Fast and efficient",
        "Quick conversions, batch processing"
    )
    table.add_row(
        "gemini-2.0-flash",
        "Latest experimental flash model",
        "Cutting-edge capabilities"
    )
    
    console.print("\n")
    console.print(table)


@cli.command()
def setup():
    """Interactive setup wizard."""
    print_banner()
    
    console.print("\n[bold]Welcome to the Accessibility Agent Setup![/]\n")
    
    # Check for API key
    api_key = os.getenv('GEMINI_API_KEY')
    
    if api_key:
        console.print("[green]✓[/] GEMINI_API_KEY environment variable is set")
    else:
        console.print("[yellow]![/] GEMINI_API_KEY not found")
        console.print("\nTo get an API key:")
        console.print("  1. Visit https://makersuite.google.com/app/apikey")
        console.print("  2. Create a new API key")
        console.print("  3. Set it as an environment variable:")
        console.print("     [cyan]export GEMINI_API_KEY='your-key-here'[/]")
        console.print("\n  Or create a .env file with:")
        console.print("     [cyan]GEMINI_API_KEY=your-key-here[/]")
    
    # Check dependencies
    console.print("\n[bold]Checking dependencies...[/]\n")
    
    deps = [
        ('google.generativeai', 'Google Generative AI'),
        ('PIL', 'Pillow (Image Processing)'),
        ('fitz', 'PyMuPDF (PDF Processing)'),
        ('rich', 'Rich (CLI Interface)'),
        ('click', 'Click (CLI Framework)'),
    ]
    
    for module, name in deps:
        try:
            __import__(module)
            console.print(f"  [green]✓[/] {name}")
        except ImportError:
            console.print(f"  [red]✗[/] {name} - not installed")
    
    console.print("\n[bold]Setup complete![/]")
    console.print("\nTry: [cyan]braille convert your-file.pdf[/]")


def parse_page_range(pages_str: str) -> list[int]:
    """Parse a page range string like '1,3,5' or '1-5' into a list of page numbers."""
    pages = []
    for part in pages_str.split(','):
        part = part.strip()
        if '-' in part:
            start, end = part.split('-')
            pages.extend(range(int(start) - 1, int(end)))  # Convert to 0-indexed
        else:
            pages.append(int(part) - 1)  # Convert to 0-indexed
    return pages


def display_success(result, verbose: bool):
    """Display successful conversion results."""
    from .output_parser import AccessibilityOutput
    
    console.print(Panel(
        f"[bold]Page {result.page.page_number}[/] from {Path(result.page.source_file).name}",
        title="[green]✓ Conversion Successful[/]",
        border_style="green"
    ))
    
    # Files generated
    table = Table(show_header=True, header_style="bold")
    table.add_column("Output Type")
    table.add_column("File")
    
    for output_type, path in result.generated_files.items():
        if isinstance(path, list):
            for p in path:
                table.add_row(output_type, str(p))
        else:
            table.add_row(output_type, str(path))
    
    console.print(table)
    
    # Warnings
    if result.warnings:
        console.print("\n[yellow]Warnings:[/]")
        for warning in result.warnings:
            console.print(f"  • {warning}")
    
    # Verbose output
    if verbose:
        console.print("\n[bold]Plan Preview:[/]")
        console.print(result.output.plan[:500] + "..." if len(result.output.plan) > 500 else result.output.plan)
    
    console.print("")


def display_error(result):
    """Display error information for failed conversion."""
    console.print(Panel(
        f"[bold red]Page {result.page.page_number}[/] from {Path(result.page.source_file).name}\n\n"
        f"Error: {result.error}",
        title="[red]✗ Conversion Failed[/]",
        border_style="red"
    ))


def main():
    """Main entry point."""
    cli()


if __name__ == '__main__':
    main()


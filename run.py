#!/usr/bin/env python3
"""
Interactive Braille Accessibility Converter
============================================
Drop your PDF/image into the 'input' folder, then run this script.
Supports both Gemini and OpenAI models.
"""

import os
import sys
from pathlib import Path
from typing import Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

console = Console()

# Directories
INPUT_DIR = Path(__file__).parent / "input"
OUTPUT_DIR = Path(__file__).parent / "output"

# Supported file extensions
SUPPORTED_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'}

# Model configurations
MODEL_CONFIG = {
    "gemini": {
        "models": [
            ("gemini-3-pro", "Gemini 3 Pro - Latest (recommended)"),
            ("gemini-2.5-pro", "Gemini 2.5 Pro - High quality"),
            ("gemini-2.5-flash", "Gemini 2.5 Flash - Fast"),
            ("gemini-2.0-flash", "Gemini 2.0 Flash - Stable"),
        ],
        "env_key": "GEMINI_API_KEY",
        "display_name": "Google Gemini",
    },
    "openai": {
        "models": [
            ("gpt-5.1", "Latest GPT-5.1 (recommended)"),
            ("gpt-5", "GPT-5 - Advanced reasoning"),
            ("gpt-4o", "GPT-4o - Fast & capable"),
            ("gpt-4o-mini", "GPT-4o Mini - Affordable"),
        ],
        "env_key": "OPENAI_API_KEY",
        "display_name": "OpenAI",
    }
}

# TTS Configuration (Google Cloud Text-to-Speech)
TTS_CONFIG = {
    "env_key": "GOOGLE_TTS_CREDENTIALS",
    "voice_env_key": "GOOGLE_TTS_VOICE",
}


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


def list_input_files() -> list[Path]:
    """List all supported files in the input directory."""
    if not INPUT_DIR.exists():
        INPUT_DIR.mkdir(parents=True, exist_ok=True)
        return []
    
    files = []
    for f in INPUT_DIR.iterdir():
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(f)
    
    return sorted(files, key=lambda x: x.name.lower())


def display_available_files(files: list[Path]):
    """Display available files in a nice table."""
    if not files:
        console.print(Panel(
            "[yellow]No files found in the input folder.[/]\n\n"
            f"Please drop your PDF or image files into:\n"
            f"[cyan]{INPUT_DIR}[/]",
            title="📁 Input Folder Empty",
            border_style="yellow"
        ))
        return
    
    table = Table(title="📄 Available Files in Input Folder")
    table.add_column("#", style="dim", width=4)
    table.add_column("Filename", style="cyan")
    table.add_column("Type", style="green")
    table.add_column("Size", style="dim")
    
    for i, f in enumerate(files, 1):
        size = f.stat().st_size
        if size < 1024:
            size_str = f"{size} B"
        elif size < 1024 * 1024:
            size_str = f"{size / 1024:.1f} KB"
        else:
            size_str = f"{size / (1024 * 1024):.1f} MB"
        
        file_type = "PDF" if f.suffix.lower() == '.pdf' else "Image"
        table.add_row(str(i), f.name, file_type, size_str)
    
    console.print(table)


def get_file_choice(files: list[Path]) -> Path:
    """Prompt user to select a file."""
    console.print("\n[bold]Enter the filename or number to convert:[/]")
    console.print("[dim](or type 'quit' to exit)[/]\n")
    
    while True:
        choice = Prompt.ask("📎 File").strip()
        
        if choice.lower() in ('quit', 'q', 'exit'):
            console.print("\n[dim]Goodbye![/]")
            sys.exit(0)
        
        # Check if it's a number
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(files):
                return files[idx]
            else:
                console.print(f"[red]Invalid number. Please enter 1-{len(files)}[/]")
                continue
        
        # Check if it's a filename
        for f in files:
            if f.name.lower() == choice.lower() or f.stem.lower() == choice.lower():
                return f
        
        # Check if file exists with that name
        potential_path = INPUT_DIR / choice
        if potential_path.exists():
            return potential_path
        
        console.print(f"[red]File not found: {choice}[/]")
        console.print("[dim]Please enter a valid filename or number from the list.[/]")


def get_env_file_path() -> Path:
    """Get the path to the .env file."""
    return Path(__file__).parent / ".env"


def load_api_key(provider: str) -> Optional[str]:
    """Load API key from environment or .env file."""
    env_key = MODEL_CONFIG[provider]["env_key"]
    return os.getenv(env_key)


def save_api_key(provider: str, api_key: str):
    """Save API key to .env file."""
    env_file = get_env_file_path()
    env_key = MODEL_CONFIG[provider]["env_key"]
    
    # Read existing content
    existing_lines = []
    if env_file.exists():
        existing_lines = env_file.read_text().strip().split('\n')
    
    # Update or add the key
    key_found = False
    new_lines = []
    for line in existing_lines:
        if line.startswith(f"{env_key}="):
            new_lines.append(f"{env_key}={api_key}")
            key_found = True
        elif line.strip():  # Keep non-empty lines
            new_lines.append(line)
    
    if not key_found:
        new_lines.append(f"{env_key}={api_key}")
    
    # Write back
    env_file.write_text('\n'.join(new_lines) + '\n')
    
    # Also set in current environment
    os.environ[env_key] = api_key
    
    console.print(f"[green]✓ API key saved to .env file[/]")


def prompt_for_api_key(provider: str) -> str:
    """Prompt user for API key and save it."""
    display_name = MODEL_CONFIG[provider]["display_name"]
    env_key = MODEL_CONFIG[provider]["env_key"]
    
    console.print(f"\n[yellow]No {display_name} API key found.[/]")
    
    if provider == "gemini":
        console.print("[dim]Get your key at: https://makersuite.google.com/app/apikey[/]")
    else:
        console.print("[dim]Get your key at: https://platform.openai.com/api-keys[/]")
    
    api_key = Prompt.ask(f"\n🔑 Enter your {display_name} API key").strip()
    
    if api_key:
        save_api_key(provider, api_key)
        return api_key
    else:
        console.print("[red]No API key provided. Exiting.[/]")
        sys.exit(1)


def check_tts_setup() -> bool:
    """Check and optionally setup TTS (Google Cloud Text-to-Speech)."""
    tts_creds = os.getenv(TTS_CONFIG["env_key"]) or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    if not tts_creds:
        console.print("\n[dim]💡 Tip: Set GOOGLE_TTS_CREDENTIALS to enable audio narration[/]")
        console.print("[dim]   See setup instructions below[/]")
        return False
    
    # Check if credentials file exists
    if not Path(tts_creds).exists():
        console.print(f"\n[yellow]⚠️ TTS credentials file not found: {tts_creds}[/]")
        return False
    
    return True


def select_output_mode() -> str:
    """Let user select output mode (with or without diagram)."""
    console.print("\n[bold]What would you like to generate?[/]\n")
    
    table = Table(show_header=False, box=None)
    table.add_column("", style="dim", width=4)
    table.add_column("Mode", style="cyan")
    table.add_column("Description", style="white")
    
    modes = [
        ("full", "Full Package", "Audio + Tactile Diagram + Braille text"),
        ("audio_only", "Audio Only", "Just audio narration (no diagram)"),
    ]
    
    for i, (key, name, desc) in enumerate(modes, 1):
        table.add_row(f"[{i}]", name, desc)
    
    console.print(table)
    
    while True:
        choice = Prompt.ask("\n📦 Mode", default="1").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(modes):
            selected = modes[int(choice) - 1]
            console.print(f"[green]✓ Selected: {selected[1]}[/]")
            return selected[0]
        console.print(f"[red]Please enter 1-{len(modes)}[/]")


def select_audio_length() -> str:
    """Let user select desired audio narration length."""
    from src.tts import AUDIO_LENGTH_CONFIG
    
    console.print("\n[bold]How long should the audio narration be?[/]\n")
    
    table = Table(show_header=False, box=None)
    table.add_column("", style="dim", width=4)
    table.add_column("Length", style="cyan")
    table.add_column("Description", style="white")
    
    options = list(AUDIO_LENGTH_CONFIG.items())
    for i, (key, config) in enumerate(options, 1):
        table.add_row(f"[{i}]", config["name"], config["description"])
    
    console.print(table)
    
    while True:
        choice = Prompt.ask("\n⏱️ Length", default="2").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            selected = options[int(choice) - 1][0]
            console.print(f"[green]✓ Selected: {AUDIO_LENGTH_CONFIG[selected]['name']}[/]")
            return selected
        console.print(f"[red]Please enter 1-{len(options)}[/]")


def select_content_mode() -> str:
    """Let user select content mode (teaching vs storytelling)."""
    from src.tts import CONTENT_MODE_CONFIG
    
    console.print("\n[bold]What type of content is this?[/]\n")
    
    table = Table(show_header=False, box=None)
    table.add_column("", style="dim", width=4)
    table.add_column("Mode", style="cyan")
    table.add_column("Description", style="white")
    
    options = list(CONTENT_MODE_CONFIG.items())
    for i, (key, config) in enumerate(options, 1):
        table.add_row(f"[{i}]", f"{config['icon']} {config['name']}", config["description"])
    
    console.print(table)
    
    while True:
        choice = Prompt.ask("\n🎯 Content Mode", default="1").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            selected = options[int(choice) - 1][0]
            config = CONTENT_MODE_CONFIG[selected]
            console.print(f"[green]✓ Selected: {config['icon']} {config['name']}[/]")
            return selected
        console.print(f"[red]Please enter 1-{len(options)}[/]")


def select_provider() -> tuple[str, str]:
    """Let user select AI provider and model."""
    
    # Always ask which provider to use
    console.print("\n[bold]Which AI provider would you like to use?[/]\n")
    
    table = Table(show_header=False, box=None)
    table.add_column("", style="dim", width=4)
    table.add_column("Provider", style="cyan")
    table.add_column("Status", style="white")
    
    providers = list(MODEL_CONFIG.keys())
    for i, provider in enumerate(providers, 1):
        has_key = bool(load_api_key(provider))
        status = "[green]✓ API key saved[/]" if has_key else "[dim]No key yet[/]"
        table.add_row(
            f"[{i}]",
            MODEL_CONFIG[provider]['display_name'],
            status
        )
    
    console.print(table)
    
    while True:
        choice = Prompt.ask("\n🤖 Provider", default="1").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(providers):
            provider = providers[int(choice) - 1]
            break
        console.print(f"[red]Please enter 1-{len(providers)}[/]")
    
    # Check if we have the API key, prompt if not
    api_key = load_api_key(provider)
    if not api_key:
        api_key = prompt_for_api_key(provider)
    else:
        console.print(f"[green]✓ Using saved {MODEL_CONFIG[provider]['display_name']} API key[/]")
    
    # Let user choose model
    console.print(f"\n[bold]Select {MODEL_CONFIG[provider]['display_name']} Model:[/]\n")
    
    models = MODEL_CONFIG[provider]["models"]
    table = Table(show_header=False, box=None)
    table.add_column("", style="dim", width=4)
    table.add_column("Model", style="cyan")
    table.add_column("Description", style="white")
    
    for i, (model, desc) in enumerate(models, 1):
        table.add_row(f"[{i}]", model, desc)
    
    console.print(table)
    
    while True:
        choice = Prompt.ask("\n🧠 Model", default="1").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(models):
            model_name = models[int(choice) - 1][0]
            break
        console.print(f"[red]Please enter 1-{len(models)}[/]")
    
    return provider, model_name


def convert_file(file_path: Path, provider: str, model_name: str, audio_length: str = "medium", output_mode: str = "full", content_mode: str = "teaching"):
    """Convert the selected file."""
    from src.agent import create_agent
    from src.tts import AUDIO_LENGTH_CONFIG, CONTENT_MODE_CONFIG
    
    api_key = os.getenv(MODEL_CONFIG[provider]["env_key"])
    
    # Check if TTS credentials are available
    tts_creds = os.getenv(TTS_CONFIG["env_key"]) or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    tts_available = bool(tts_creds and Path(tts_creds).exists())
    
    mode_display = "Audio Only" if output_mode == "audio_only" else "Full Package"
    content_config = CONTENT_MODE_CONFIG[content_mode]
    
    console.print(f"\n[bold green]Converting:[/] {file_path.name}")
    console.print(f"[dim]Using {model_name} ({MODEL_CONFIG[provider]['display_name']})[/]")
    console.print(f"[dim]📦 Output mode: {mode_display}[/]")
    console.print(f"[dim]🎯 Content mode: {content_config['icon']} {content_config['name']}[/]")
    console.print(f"[dim]📝 Narration length: {AUDIO_LENGTH_CONFIG[audio_length]['name']}[/]")
    if tts_available:
        console.print(f"[dim]🔊 Audio generation: enabled[/]\n")
    else:
        console.print(f"[dim]🔇 Audio generation: disabled (set GOOGLE_TTS_CREDENTIALS to enable)[/]\n")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        task = progress.add_task("Initializing agent...", total=None)
        agent = create_agent(
            api_key=api_key,
            model_name=model_name,
            provider=provider,
            output_dir=str(OUTPUT_DIR)
        )
        
        progress.update(task, description=f"Processing page with {model_name}...")
        results = agent.convert_file(str(file_path), audio_length=audio_length, output_mode=output_mode, content_mode=content_mode)
    
    # Display results
    console.print("\n")
    
    for result in results:
        if result.success:
            console.print(Panel(
                f"[bold green]✓ Page {result.page.page_number} converted successfully![/]",
                border_style="green"
            ))
            
            # Show generated files
            table = Table(title="📁 Generated Files", show_header=True)
            table.add_column("Type", style="cyan")
            table.add_column("File", style="white")
            
            for output_type, path in result.generated_files.items():
                if isinstance(path, list):
                    for p in path:
                        table.add_row(output_type, str(p))
                else:
                    table.add_row(output_type, str(path))
            
            console.print(table)
            
            # Show preview of plan
            if result.output.plan:
                console.print("\n[bold]📋 Plan Preview:[/]")
                preview = result.output.plan[:500]
                if len(result.output.plan) > 500:
                    preview += "..."
                console.print(Panel(preview, border_style="dim"))
            
            # Show warnings if any
            if result.warnings:
                console.print("\n[yellow]⚠️ Warnings:[/]")
                for w in result.warnings:
                    console.print(f"  • {w}")
        else:
            console.print(Panel(
                f"[red]✗ Failed to convert page {result.page.page_number}[/]\n\n"
                f"Error: {result.error}",
                title="Error",
                border_style="red"
            ))
    
    console.print(f"\n[bold green]✓ Output files saved to:[/] {OUTPUT_DIR}\n")


def main():
    """Main entry point."""
    print_banner()
    
    # Check for input folder
    if not INPUT_DIR.exists():
        INPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Check TTS setup
    tts_available = check_tts_setup()
    
    # Select provider and model first
    provider, model_name = select_provider()
    
    # Select output mode (full or audio only)
    output_mode = select_output_mode()
    
    # Select content mode (teaching or storytelling)
    content_mode = select_content_mode()
    
    # Select audio length
    audio_length = select_audio_length()
    
    # List available files
    files = list_input_files()
    display_available_files(files)
    
    if not files:
        console.print("\n[dim]Add files to the input folder and run this script again.[/]")
        sys.exit(0)
    
    # Get user's choice
    selected_file = get_file_choice(files)
    
    # Convert the file
    convert_file(selected_file, provider, model_name, audio_length, output_mode, content_mode)
    
    # Ask if user wants to convert another
    console.print("\n")
    another = Prompt.ask("Convert another file?", choices=["y", "n"], default="n")
    if another.lower() == 'y':
        main()


if __name__ == '__main__':
    main()


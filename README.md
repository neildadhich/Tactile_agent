# 📖 Braille Accessibility Agent

An AI-powered agent that converts textbook pages into accessible formats for visually impaired students, using Google's Gemini Pro Vision models.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Gemini](https://img.shields.io/badge/Gemini-Pro%20Vision-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Features

- **Pedagogical Analysis** - Intelligent layout analysis with logical reading order
- **Audio Scripts** - TTS-optimized scripts with tactile exploration guidance
- **Tactile SVG Diagrams** - High-contrast, embossing-ready vector graphics
- **Braille-Ready Text** - Linearized content formatted for BRF conversion

## 🎯 What It Does

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────────┐
│   Input         │     │  Gemini Pro      │     │   Outputs               │
│                 │────▶│  Vision Agent    │────▶│                         │
│  • PDF          │     │                  │     │  • [PLAN] Analysis      │
│  • Images       │     │  ┌────────────┐  │     │  • [AUDIO] Script       │
│  • Scans        │     │  │ Analyze    │  │     │  • [SVG] Diagrams       │
│                 │     │  │ Generate   │  │     │  • [BRAILLE] Text       │
│                 │     │  │ Format     │  │     │                         │
└─────────────────┘     │  └────────────┘  │     └─────────────────────────┘
                        └──────────────────┘
```

## 📦 Installation

### 1. Clone and Setup

```bash
cd /Users/neildadhich/Desktop/Braille
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get Your Gemini API Key

1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Set it as an environment variable:

```bash
export GEMINI_API_KEY='your-api-key-here'
```

Or create a `.env` file:

```
GEMINI_API_KEY=your-api-key-here
```

## 🚀 Quick Start

### Command Line

```bash
# Convert a PDF page
python main.py convert textbook.pdf --output ./accessible

# Convert an image
python main.py convert page.png

# Convert specific pages
python main.py convert textbook.pdf --pages 1,3,5

# Use a faster model for large batches
python main.py convert textbook.pdf --model gemini-1.5-flash

# Quick analysis (raw output)
python main.py analyze diagram.png
```

### Python API

```python
from src.agent import create_agent

# Initialize the agent
agent = create_agent(
    api_key="your-api-key",  # Or set GEMINI_API_KEY env var
    model_name="gemini-1.5-pro",
    output_dir="./output"
)

# Convert a file
results = agent.convert_file("textbook.pdf", pages=[0, 1, 2])

# Process results
for result in results:
    if result.success:
        print(f"Page {result.page.page_number}: Success!")
        print(f"Files: {result.generated_files}")
        
        # Access individual outputs
        print(result.output.plan)
        print(result.output.audio_script)
        print(result.output.braille_text)
    else:
        print(f"Error: {result.error}")
```

## 📄 Output Formats

### 1. Pedagogical Plan (`*_plan.md`)
```markdown
## Page Overview
This page introduces photosynthesis...

## Content Inventory
| Element | Type | Classification |
|---------|------|----------------|
| Title | header | TEXT_DESCRIPTION |
| Cell diagram | figure | TACTILE_REQUIRED |

## Logical Reading Order
1. Page title
2. Introduction paragraph
3. Figure 1 with description...
```

### 2. Audio Script (`*_audio_script.md`)
```markdown
[Main heading:] [PAUSE]

Chapter 3: Cell Structure

[PAUSE]

Today we explore the fascinating world of cells. [PAUSE]

[Figure 1 description:] 
Place your hands on Figure 1. In the top-left corner, 
you will feel a solid border - this is the cell membrane...
```

### 3. Tactile SVG (`*_figure1.svg`)
```xml
<svg viewBox="0 0 612 792">
  <rect fill="white" stroke="black" stroke-width="4"/>
  <polygon points="10,10 40,10 10,40" fill="black"/> <!-- Orientation marker -->
  <circle cx="306" cy="396" r="200" stroke-width="4"/>
  <!-- High-contrast, thick-stroke elements -->
</svg>
```

### 4. Braille Text (`*_braille.md`)
```markdown
# Chapter 3: Cell Structure

## Introduction

Cells are the basic unit of life...

[FIGURE 1: Cell Diagram]
The cell is shown as a large circle. Inside, you find...
[END FIGURE]
```

## ⚙️ Configuration

### Available Models

| Model | Speed | Quality | Best For |
|-------|-------|---------|----------|
| `gemini-1.5-pro` | Medium | Highest | Complex pages, detailed diagrams |
| `gemini-1.5-flash` | Fast | High | Batch processing, simple pages |
| `gemini-2.0-flash` | Fast | High | Experimental, latest features |

### Environment Variables

```bash
GEMINI_API_KEY=your-key    # Required: Your Gemini API key
```

## 🏗️ Project Structure

```
Braille/
├── main.py                 # Entry point
├── requirements.txt        # Dependencies
├── README.md
├── .env                    # API keys (create this)
├── src/
│   ├── __init__.py
│   ├── agent.py           # Main agent orchestrator
│   ├── gemini_client.py   # Gemini API wrapper
│   ├── input_handler.py   # PDF/image processing
│   ├── output_parser.py   # Response parsing & file generation
│   ├── prompts.py         # Carefully crafted prompts
│   └── cli.py             # Command-line interface
├── output/                 # Generated files go here
└── examples/               # Example inputs and outputs
```

## 🧠 How It Works

### The Four-Step Process

1. **Pedagogical Plan** - Analyzes the page layout, identifies all elements, determines logical reading order, and classifies which visuals need tactile diagrams vs. text descriptions.

2. **Audio Script** - Creates a TTS-optimized script with:
   - Verbatim text transcription (no summarization)
   - [PAUSE] and [EMPHASIS] markers
   - Seamlessly woven visual descriptions
   - Tactile guidance ("Place your hands on Figure 1...")

3. **SVG Diagrams** - Generates embossing-ready graphics:
   - High-contrast black & white only
   - Thick strokes (3-4px minimum)
   - Orientation markers for touch navigation
   - Pattern fills to distinguish regions

4. **Braille Text** - Produces linearized, BRF-ready content:
   - All sidebars moved into main flow
   - Visual references removed
   - Markdown hierarchy preserved
   - Special content markers ([FIGURE], [SIDEBAR], etc.)

## 🤝 Contributing

Contributions welcome! Areas of interest:

- Additional Braille format support (UEB, Nemeth Code)
- Local TTS integration
- Web interface
- Batch processing improvements
- Additional language support

## 📜 License

MIT License - See LICENSE file for details.

## 🙏 Acknowledgments

- Google Gemini team for the powerful vision models
- BANA (Braille Authority of North America) for tactile graphics guidelines
- WCAG for accessibility standards


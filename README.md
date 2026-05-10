# Gemini to Word Equation Optimizer

A lightweight Python tool designed to bridge the gap between AI-generated LaTeX and Microsoft Word. This utility monitors your clipboard and automatically converts LaTeX formulas from Gemini/ChatGPT into MathML, allowing for seamless pasting as native, editable Word equations.

## ✨ Features
- **Auto-Fix (Live Monitoring):** Automatically detects and converts LaTeX when you copy text.
- **Manual Mode:** Provides a button for on-demand conversion.
- **HTML Entity Decoding:** Handles characters like `<` and `>` correctly for reliable conversion.
- **Preview Panel:** See exactly which formulas were processed.
- **Native Word Support:** Pastes as professional Office Math objects, not images.

## 🚀 Getting Started

### Prerequisites
- Windows OS (Required for `win32clipboard`)
- Python 3.10+

### Installation
1. Clone the repository:
   ```bash
   git clone [https://github.com/your-username/gemini-to-word-optimizer.git](https://github.com/your-username/gemini-to-word-optimizer.git)
   cd gemini-to-word-optimizer
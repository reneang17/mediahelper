# mediahelper

A CLI Agent for `yt-dlp` & `ffmpeg` powered by local LLMs (Ollama).

`mediahelper` is a terminal-based conversational agent that helps you download videos and process media files using natural language. It translates your requests into safe `yt-dlp` and `ffmpeg` commands, executes them for you, and even handles errors gracefully.

## Features

-   **Natural Language Interface**: Just describe what you want (e.g., "Download this video as mp3" or "Convert all mkv files in this folder to mp4").
-   **Local Intelligence**: precise command generation using local LLMs via [Ollama](https://ollama.com/) (default: `mistral`).
-   **Safety First**: Always previews commands and asks for confirmation before execution.
-   **Self-Healing**: Automatically detects `yt-dlp` errors (like outdated versions), updates the tool, and retries the command.
-   **Interactive & Scriptable**: Run commands immediately or save them as shell scripts for later use.
-   **Isolated Environment**: Runs in a dedicated Python virtual environment, keeping your system clean.

## Prerequisites

-   **macOS** (Optimized for Apple Silicon).
-   **[Ollama](https://ollama.com/)**: Must be installed and running (`ollama serve`).
-   **[ffmpeg](https://ffmpeg.org/)**: Must be installed (e.g., `brew install ffmpeg`).
-   **Python 3**: Pre-installed on macOS.

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/reneang17/mediahelper.git
cd mediahelper
```

### 2. Install globally (Recommended)
This script creates the virtual environment, installs dependencies, and creates a global `mediahelper` command in `/usr/local/bin`.

```bash
./install.sh
```

You can now run `mediahelper` from anywhere in your terminal.

### 3. Development Setup
If you want to run it without installing globally:

```bash
python3 run.py
```

## Configuration

The tool uses a configuration file at `~/.mediahelper/config.json`. It is created automatically on the first run.

**Default Configuration:**
```json
{
  "model": "mistral",
  "ollama_host": "http://localhost:11434"
}
```

**Environment Variables:**
You can override the model using an environment variable:
```bash
MEDIAHELPER_MODEL=llama3 mediahelper
```

## Usage

Start the agent:
```bash
mediahelper
```

### Example: Downloading Audio
```
mediahelper> Download https://youtu.be/example as best quality mp3

[mediahelper] Thinking...

[mediahelper] I'll download the video as audio-only in mp3 format with the best quality.

Command:
  yt-dlp -x --audio-format mp3 --audio-quality 0 -o "%(title)s.%(ext)s" "https://youtu.be/example"

→ What would you like to do? [execute / script / refine / cancel / exit]
```

### Example: Batch Conversion
```
mediahelper> Convert all mkv files in this folder to mp4

[mediahelper] Thinking...

Command:
  for f in *.mkv; do ffmpeg -i "$f" -c copy "${f%.*}.mp4"; done

→ What would you like to do? [execute / script / refine / cancel / exit]
```

## Project Structure

```
mediahelper/
├── install.sh              # Global installer script
├── run.py                  # Development launcher
├── requirements.txt        # Python dependencies
└── mediahelper/            # Source code
    ├── cli.py              # Main interactive loop
    ├── llm.py              # Ollama integration
    ├── executor.py         # Command execution & self-healing
    ├── config.py           # Configuration management
    └── setup.py            # Environment setup & checks
```

## License

[MIT](LICENSE)

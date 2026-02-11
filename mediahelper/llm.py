"""Ollama LLM integration for generating yt-dlp/ffmpeg commands."""

import json
import os

SYSTEM_PROMPT = """\
You are a media processing assistant. Your job is to translate natural language \
requests into shell commands using yt-dlp (for downloading) and ffmpeg (for \
media conversion/processing).

Rules:
- Only generate yt-dlp and ffmpeg commands. Never use rm, mv to destructive ends, \
or any other dangerous shell commands.
- Output files should go to the current directory unless the user specifies otherwise.
- For yt-dlp downloads, use -o "%(title)s.%(ext)s" as the default output template.
- For ffmpeg, prefer simple and safe flags. Do not overwrite files without -y unless asked.
- If the request involves multiple files (batch), use a bash for loop.

Common yt-dlp patterns:
- Download video: yt-dlp -o "%(title)s.%(ext)s" "URL"
- Download as mp3: yt-dlp -x --audio-format mp3 -o "%(title)s.%(ext)s" "URL"
- Download as mp3 with quality: yt-dlp -x --audio-format mp3 --audio-quality 0 -o "%(title)s.%(ext)s" "URL"
- Download playlist: yt-dlp -o "%(playlist_title)s/%(title)s.%(ext)s" "URL"
- Download with cookies: yt-dlp --cookies-from-browser safari -o "%(title)s.%(ext)s" "URL"
- Best quality video: yt-dlp -f "bestvideo+bestaudio" -o "%(title)s.%(ext)s" "URL"

Common ffmpeg patterns:
- Convert to mp3: ffmpeg -i "input.mp4" -q:a 2 "output.mp3"
- Extract audio: ffmpeg -i "input.mp4" -vn -acodec copy "output.aac"
- Convert format: ffmpeg -i "input.mkv" -c copy "output.mp4"
- Batch convert all videos to mp3: for f in *.mp4 *.mkv *.webm; do ffmpeg -i "$f" -q:a 2 "${f%.*}.mp3"; done

Always respond with valid JSON in this exact format:

{
  "explanation": "Brief explanation of what the command does",
  "command": "the shell command to run"
}

Only output the JSON object, nothing else. No markdown, no code fences.\
"""


def generate_command(user_request: str, config: dict, context: str = "") -> dict | None:
    """Send a request to Ollama and parse the command response.

    Args:
        user_request: The natural language request from the user.
        config: The app config dict (must have 'model' key).
        context: Optional additional context (e.g., previous error info).

    Returns:
        A dict with 'explanation' and 'command' keys, or None on failure.
    """
    import ollama as ollama_client

    model = config["model"]

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    if context:
        messages.append({
            "role": "user",
            "content": f"Context: {context}",
        })

    messages.append({
        "role": "user",
        "content": user_request,
    })

    try:
        response = ollama_client.chat(
            model=model,
            messages=messages,
            options={"temperature": 0.1},
        )
    except Exception as e:
        return {"error": f"Ollama request failed: {e}"}

    raw = response["message"]["content"].strip()

    # Try to extract JSON from the response, handling potential markdown fences
    json_str = raw
    if "```" in raw:
        # Extract content between code fences
        lines = raw.split("\n")
        in_block = False
        block_lines = []
        for line in lines:
            if line.strip().startswith("```"):
                if in_block:
                    break
                in_block = True
                continue
            if in_block:
                block_lines.append(line)
        if block_lines:
            json_str = "\n".join(block_lines)

    try:
        result = json.loads(json_str)
        if "command" not in result or "explanation" not in result:
            return {"error": f"LLM response missing required fields. Raw response:\n{raw}"}
        return result
    except json.JSONDecodeError:
        return {"error": f"Could not parse LLM response as JSON. Raw response:\n{raw}"}


def generate_error_analysis(
    command: str, error_output: str, config: dict
) -> dict | None:
    """Ask the LLM to analyze a command error and suggest a fix.

    Returns a dict with 'analysis' and optionally 'suggested_command'.
    """
    import ollama as ollama_client

    model = config["model"]

    prompt = f"""\
The following command failed:

Command: {command}

Error output:
{error_output}

Analyze the error and respond with JSON in this exact format:
{{
  "analysis": "Brief explanation of what went wrong",
  "is_dependency_error": true/false,
  "dependency_to_update": "package-name or null",
  "suggestion": "What the user could try next",
  "suggested_command": "a corrected command if applicable, or null"
}}

Only output the JSON object, nothing else.\
"""

    try:
        response = ollama_client.chat(
            model=model,
            messages=[
                {"role": "system", "content": "You are a helpful assistant that analyzes command errors."},
                {"role": "user", "content": prompt},
            ],
            options={"temperature": 0.1},
        )
    except Exception as e:
        return None

    raw = response["message"]["content"].strip()

    json_str = raw
    if "```" in raw:
        lines = raw.split("\n")
        in_block = False
        block_lines = []
        for line in lines:
            if line.strip().startswith("```"):
                if in_block:
                    break
                in_block = True
                continue
            if in_block:
                block_lines.append(line)
        if block_lines:
            json_str = "\n".join(block_lines)

    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return None

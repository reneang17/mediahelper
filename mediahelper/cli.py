"""Main interactive CLI loop for mediahelper."""

import os
import readline
import sys
from pathlib import Path

from .config import load_config
from .setup import ensure_setup, log
from .llm import generate_command, generate_error_analysis
from .executor import execute_with_recovery, save_script


def prompt_input(prompt_text: str = "mediahelper> ") -> str | None:
    """Read a line of input from the user. Returns None on EOF."""
    try:
        return input(prompt_text).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def prompt_choice(options: list[str]) -> str:
    """Prompt the user to pick from a list of options."""
    options_str = " / ".join(options)
    while True:
        choice = prompt_input(f"\n\u2192 What would you like to do? [{options_str}]\n\nmediahelper> ")
        if choice is None:
            return "exit"
        choice = choice.lower().strip()
        if choice in [o.lower() for o in options]:
            return choice
        # Allow prefix matching
        matches = [o for o in options if o.lower().startswith(choice)]
        if len(matches) == 1:
            return matches[0].lower()
        print(f"[mediahelper] Please choose one of: {options_str}")


def suggest_script_name(command: str) -> str:
    """Generate a reasonable default script filename from the command."""
    if "yt-dlp" in command:
        return "./download.sh"
    elif "ffmpeg" in command:
        if "for " in command:
            return "./batch_convert.sh"
        return "./convert.sh"
    return "./mediahelper_script.sh"


def handle_execution(command: str, config: dict) -> bool:
    """Execute a command with recovery. Returns True if should exit (success)."""
    success, output = execute_with_recovery(command, config)

    if success:
        log("\u2713 Done! Goodbye!")
        return True

    # Execution failed — analyze and stay in session
    log(f"\u2717 Error running command.")

    # Try to get LLM analysis of the error
    analysis = generate_error_analysis(command, output, config)
    if analysis:
        if analysis.get("analysis"):
            log(analysis["analysis"])
        if analysis.get("suggestion"):
            log(f"You could try:\n             {analysis['suggestion']}")
    else:
        # Show raw error if LLM analysis failed
        error_preview = output.strip()
        if len(error_preview) > 500:
            error_preview = error_preview[:500] + "..."
        log(f"Error output:\n{error_preview}")

    return False


def handle_script(command: str) -> bool:
    """Handle script generation flow. Returns True if should exit."""
    default_name = suggest_script_name(command)

    print(f"\n[mediahelper] Here's the script:\n")
    print(f"--- {Path(default_name).name} ---")
    print(f"#!/bin/bash")
    print(command)
    print(f"---{'--' * len(Path(default_name).name)}---")

    save_choice = prompt_input(
        f"\n\u2192 Save to {default_name}? [yes / no / custom path]\n\nmediahelper> "
    )

    if save_choice is None or save_choice.lower() in ("no", "n"):
        log("Script not saved.")
        return False

    if save_choice.lower() in ("yes", "y"):
        save_path = default_name
    else:
        save_path = save_choice

    if save_script(command, save_path):
        log(f"\u2713 Script saved to {save_path} (made executable). Goodbye!")
        return True
    return False


def main() -> None:
    """Entry point for mediahelper."""
    # Load config
    config = load_config()

    # Run setup checks
    print()
    if not ensure_setup(config):
        sys.exit(1)

    # Welcome
    print()
    log("Welcome! Describe what you need \u2014 I'll handle yt-dlp and ffmpeg for you.")
    log('Type "exit" to quit at any time.')
    print()

    # Main conversation loop
    current_command = None
    current_explanation = None

    while True:
        user_input = prompt_input()

        if user_input is None:
            log("Goodbye!")
            break

        if user_input.lower() in ("exit", "quit"):
            log("Goodbye!")
            break

        if not user_input:
            continue

        # Send to LLM to generate command
        log("Thinking...")
        result = generate_command(user_input, config)

        if result is None:
            log("Failed to get a response from the LLM. Please try again.")
            continue

        if "error" in result:
            log(result["error"])
            continue

        current_command = result["command"]
        current_explanation = result["explanation"]

        # Display the generated command
        print(f"\n[mediahelper] {current_explanation}\n")
        print(f"Command:")
        print(f"  {current_command}")

        # Action loop for this command
        while True:
            choice = prompt_choice(["execute", "script", "refine", "cancel", "exit"])

            if choice == "exit":
                log("Goodbye!")
                return

            elif choice == "execute":
                if handle_execution(current_command, config):
                    return  # Success — exit
                # Failed — offer options
                post_fail = prompt_choice(["refine", "cancel", "exit"])
                if post_fail == "exit":
                    log("Goodbye!")
                    return
                elif post_fail == "cancel":
                    print()
                    break  # Back to main prompt
                elif post_fail == "refine":
                    # Stay in this inner section, user will type refinement
                    refinement = prompt_input("\nmediahelper> ")
                    if refinement and refinement.lower() not in ("exit", "quit"):
                        log("Thinking...")
                        context = f"Previous command that failed: {current_command}"
                        result = generate_command(refinement, config, context=context)
                        if result and "error" not in result:
                            current_command = result["command"]
                            current_explanation = result["explanation"]
                            print(f"\n[mediahelper] {current_explanation}\n")
                            print(f"Command:")
                            print(f"  {current_command}")
                            continue  # Show action choices again
                        elif result and "error" in result:
                            log(result["error"])
                    elif refinement and refinement.lower() in ("exit", "quit"):
                        log("Goodbye!")
                        return
                    break

            elif choice == "script":
                if handle_script(current_command):
                    return  # Script saved — exit
                break  # Back to main prompt

            elif choice == "refine":
                refinement = prompt_input("\nmediahelper> ")
                if refinement and refinement.lower() not in ("exit", "quit"):
                    log("Thinking...")
                    context = f"Previous command: {current_command}"
                    result = generate_command(refinement, config, context=context)
                    if result and "error" not in result:
                        current_command = result["command"]
                        current_explanation = result["explanation"]
                        print(f"\n[mediahelper] {current_explanation}\n")
                        print(f"Command:")
                        print(f"  {current_command}")
                        continue  # Show action choices again
                    elif result and "error" in result:
                        log(result["error"])
                elif refinement and refinement.lower() in ("exit", "quit"):
                    log("Goodbye!")
                    return
                break

            elif choice == "cancel":
                print()
                break  # Back to main prompt


if __name__ == "__main__":
    main()

"""
Utility Functions
Helper functions used across the Periyappa Memorial AI application
"""

import re
from typing import Dict, List, Optional
from datetime import datetime
import os


def clean_text(text: str) -> str:
    """
    Clean and normalize text input.

    Args:
        text: Input text to clean

    Returns:
        Cleaned text string
    """
    # Remove extra whitespace
    text = " ".join(text.split())
    # Remove stray XML/template artifacts
    text = re.sub(r'<\|.*?\|>', '', text)
    # Keep Tamil unicode block (U+0B80-U+0BFF), English, numbers, basic punctuation
    text = re.sub(r'[^\w\s\u0B80-\u0BFF.,!?;:\-\'\"()\n]', '', text)
    return text.strip()


def format_timestamp() -> str:
    """
    Get formatted timestamp for filenames.

    Returns:
        Timestamp string: YYYYMMDD_HHMMSS
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def ensure_dir(path: str) -> None:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to ensure
    """
    os.makedirs(path, exist_ok=True)


def format_conversation_history(history: List) -> List[Dict]:
    """
    Convert Gradio chat history format to LLM message format.

    Args:
        history: Gradio chat history as list of (user_msg, assistant_msg) tuples

    Returns:
        List of {"role": ..., "content": ...} dicts
    """
    messages = []
    for entry in history:
        if isinstance(entry, (list, tuple)) and len(entry) == 2:
            user_msg, assistant_msg = entry
            if user_msg:
                messages.append({"role": "user", "content": str(user_msg)})
            if assistant_msg:
                messages.append({"role": "assistant", "content": str(assistant_msg)})
    return messages


def get_speaker_display_name(speaker_info: Dict) -> str:
    """
    Build a human-readable display name for a speaker.

    Args:
        speaker_info: Speaker information dictionary from config

    Returns:
        Formatted name string e.g. "Abi (மகள்)"
    """
    name = speaker_info.get("name", "Unknown")
    tamil_relation = speaker_info.get("tamil_relation", "")
    if tamil_relation:
        return f"{name} ({tamil_relation})"
    return name


def estimate_audio_duration(text: str) -> float:
    """
    Rough estimate of audio duration based on word count.
    Periyappa speaks ~25% slower than average Tamil speaker (~150 wpm → ~112 wpm).

    Args:
        text: Tamil/English text to estimate duration for

    Returns:
        Estimated duration in seconds
    """
    words = len(text.split())
    duration_seconds = (words / 112) * 60
    return duration_seconds


def apply_contractions(text: str, contractions: Dict[str, str]) -> str:
    """
    Replace formal Tamil forms with village/spoken contractions.

    Args:
        text: Input text to process
        contractions: Dictionary of {formal: contracted} mappings

    Returns:
        Text with contractions applied
    """
    for formal, contracted in contractions.items():
        text = text.replace(formal, contracted)
    return text


def limit_exclamations(text: str) -> str:
    """
    Reduce excessive exclamation marks to match Periyappa's calm demeanor.

    Args:
        text: Input text

    Returns:
        Text with at most one exclamation mark per sentence
    """
    text = text.replace("!!!", "!")
    text = text.replace("!!", "!")
    return text

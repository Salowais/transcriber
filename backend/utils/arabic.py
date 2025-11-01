"""
Arabic Text Handling Utilities

Provides utilities for:
- RTL/LTR detection
- Code-switching detection
- Text normalization
"""

import re
from typing import Literal


def detect_text_direction(text: str) -> Literal["rtl", "ltr"]:
    """
    Detect if text is RTL (Arabic) or LTR (Latin)

    Args:
        text: Input text

    Returns:
        "rtl" or "ltr"
    """
    # Count Arabic characters (Unicode range U+0600 to U+06FF)
    arabic_count = len(re.findall(r'[\u0600-\u06FF]', text))

    # Count Latin characters
    latin_count = len(re.findall(r'[a-zA-Z]', text))

    # Determine direction based on majority
    if arabic_count > latin_count:
        return "rtl"
    else:
        return "ltr"


def is_code_switching(text: str, threshold: float = 0.2) -> bool:
    """
    Detect if text contains code-switching (Arabic + English mixing)

    Args:
        text: Input text
        threshold: Minimum ratio of minority language to be considered code-switching

    Returns:
        True if code-switching detected
    """
    arabic_count = len(re.findall(r'[\u0600-\u06FF]', text))
    latin_count = len(re.findall(r'[a-zA-Z]', text))

    total = arabic_count + latin_count
    if total == 0:
        return False

    # Calculate minority language ratio
    minority_ratio = min(arabic_count, latin_count) / total

    return minority_ratio >= threshold


def normalize_arabic(text: str) -> str:
    """
    Normalize Arabic text

    - Remove diacritics (tashkeel)
    - Normalize alef variants
    - Normalize yaa/taa marbuta

    Args:
        text: Arabic text

    Returns:
        Normalized text
    """
    # Remove Arabic diacritics (U+064B to U+065F)
    text = re.sub(r'[\u064B-\u065F]', '', text)

    # Normalize Alef variants to plain Alef
    text = re.sub(r'[إأآا]', 'ا', text)

    # Normalize Yaa
    text = text.replace('ى', 'ي')

    # Normalize Taa Marbuta
    text = text.replace('ة', 'ه')

    return text


def split_code_switched_segments(text: str):
    """
    Split text into Arabic and English segments

    Args:
        text: Mixed language text

    Returns:
        List of (language, text) tuples
    """
    segments = []

    # Pattern to match Arabic or Latin character sequences
    pattern = r'([\u0600-\u06FF\s]+|[a-zA-Z\s]+)'

    matches = re.finditer(pattern, text)

    for match in matches:
        segment = match.group(0).strip()
        if not segment:
            continue

        # Determine segment language
        if re.search(r'[\u0600-\u06FF]', segment):
            language = "ar"
        else:
            language = "en"

        segments.append((language, segment))

    return segments


def format_arabic_time(seconds: float, locale: str = "ar") -> str:
    """
    Format timestamp for Arabic locale

    Args:
        seconds: Timestamp in seconds
        locale: Locale code

    Returns:
        Formatted time string
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if locale == "ar":
        # Use Arabic-Indic numerals (U+0660 to U+0669)
        time_str = f"{hours:02d}:{minutes:02d}:{secs:02d}"

        # Convert to Arabic-Indic numerals
        arabic_numerals = "٠١٢٣٤٥٦٧٨٩"
        for i, digit in enumerate("0123456789"):
            time_str = time_str.replace(digit, arabic_numerals[i])

        return time_str
    else:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

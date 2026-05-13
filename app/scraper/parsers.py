"""Shared parsers for Chinese job listing text fields."""

import re
from typing import Optional


def parse_salary_range(text: str) -> tuple[Optional[int], Optional[int]]:
    """Parse Chinese salary text to monthly min/max integers (RMB).

    Examples:
        "8千-1.5万"   -> (8000, 15000)
        "1-1.5万/月"  -> (10000, 15000)
        "2万以上/月"   -> (20000, None)
        "面议"        -> (None, None)
        "5千-8千"     -> (5000, 8000)
        "15-20K"      -> (15000, 20000)
        "1.2-1.8万"   -> (12000, 18000)
        "8千以下"     -> (None, 8000)
    """
    if not text:
        return None, None

    text = text.strip().replace(" ", "")
    text_lower = text.lower()

    # 面议
    if "面议" in text or "面谈" in text:
        return None, None

    # Normalize to monthly
    # Check for 年薪 (annual salary) -> divide by 12
    yearly_multiplier = 1
    if "年薪" in text or "/年" in text:
        yearly_multiplier = 12

    # Remove units and normalize
    # "万/月", "/月" etc
    text = re.sub(r"[/月年薪]+", "", text)

    # Parse "X万以上" or "X千以上"
    above_match = re.search(r"([\d.]+)万以上", text)
    if above_match:
        val = float(above_match.group(1)) * 10000
        if yearly_multiplier == 12:
            val = val / 12
        return int(val), None

    above_match = re.search(r"([\d.]+)千以上", text)
    if above_match:
        val = float(above_match.group(1)) * 1000
        return int(val), None

    # Parse "X千以下" or "X万以下"
    below_match = re.search(r"([\d.]+)万以下", text)
    if below_match:
        val = float(below_match.group(1)) * 10000
        if yearly_multiplier == 12:
            val = val / 12
        return None, int(val)

    below_match = re.search(r"([\d.]+)千以下", text)
    if below_match:
        val = float(below_match.group(1)) * 1000
        return None, int(val)

    # Parse range: "2万-3万" or "8千-1.5万" or "1-1.5万" or "5000-8000"
    range_match = re.search(
        r"([\d.]+)\s*([千Kk万])?\s*[-~到至]\s*([\d.]+)\s*([千Kk万])?",
        text,
    )
    if range_match:
        v1 = float(range_match.group(1))
        first_unit = range_match.group(2)  # 千/万 or None
        v2 = float(range_match.group(3))
        unit = range_match.group(4)  # 千/万 or None

        # Apply first value's unit
        if first_unit in ("万", "w", "W"):
            v1 *= 10000
        elif first_unit in ("千", "k", "K"):
            v1 *= 1000

        # Apply second value's unit
        if unit in ("万", "w", "W"):
            v2 *= 10000
            # If only second value has a unit, first value uses same unit
            if not first_unit:
                v1 = v1 * 10000 if "万" in text else v1 * 10000
        elif unit in ("千", "k", "K"):
            v2 *= 1000
            if not first_unit:
                v1 *= 1000

        # If no unit on either value, check for "万" or "K" in text
        if not first_unit and not unit:
            if "万" in text or "w" in text_lower:
                v1, v2 = v1 * 10000, v2 * 10000
            elif "k" in text_lower:
                v1, v2 = v1 * 1000, v2 * 1000

        if yearly_multiplier == 12:
            v1, v2 = v1 / 12, v2 / 12

        return int(v1), int(v2)

    # Single value: "1万" or "8000"
    single_match = re.search(r"([\d.]+)\s*([千Kk万wW])?", text)
    if single_match:
        val = float(single_match.group(1))
        unit = single_match.group(2)
        if unit in ("万", "w", "W"):
            val *= 10000
        elif unit in ("千", "k", "K"):
            val *= 1000
        if yearly_multiplier == 12:
            val = val / 12
        return int(val), int(val)

    return None, None


def parse_experience(text: str) -> tuple[Optional[int], str]:
    """Parse experience text to min years and normalized text.

    Returns (min_years, normalized_text).

    Examples:
        "经验不限" -> (0, "经验不限")
        "1年经验" -> (1, "1年")
        "1-3年" -> (1, "1-3年")
        "3-5年" -> (3, "3-5年")
        "应届生" -> (0, "应届生")
    """
    if not text:
        return None, ""

    text = text.strip()
    tl = text.lower()

    if "不限" in text or "无要求" in text or "null" in tl:
        return 0, "经验不限"

    if "应届" in text:
        return 0, "应届生"

    m = re.search(r"(\d+)\s*[-~]\s*(\d+)", text)
    if m:
        return int(m.group(1)), text

    m = re.search(r"(\d+)\s*[年经验]+", text)
    if m:
        return int(m.group(1)), text

    return None, text


def parse_education(text: str) -> str:
    """Normalize education text."""
    if not text:
        return ""

    text = text.strip()
    if "不限" in text or "无要求" in text:
        return "不限"
    if "博士" in text:
        return "博士"
    if "硕士" in text or "研究生" in text:
        return "硕士"
    if "本科" in text:
        return "本科"
    if "大专" in text or "专科" in text:
        return "大专"
    if "高中" in text or "中专" in text:
        return "高中"
    if "初中" in text:
        return "初中"
    return text


def extract_tags(text: str) -> list[str]:
    """Extract welfare/requirement tags from a text blob.

    Splits by common delimiters and returns cleaned non-empty tags.
    """
    if not text:
        return []
    # Split by common separators
    tags = re.split(r"[\s,;;、　/]+", text)
    return [t.strip() for t in tags if t.strip() and len(t.strip()) > 1]

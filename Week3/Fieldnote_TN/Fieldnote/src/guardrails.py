"""Lightweight checks, not a complete injection or privacy filter."""

import os
import re
from urllib.parse import urlsplit


def check_input(question):
    if not question.strip():
        return "Please enter a question."
    if len(question) > 600:
        return "Please use 600 characters or fewer."
    if re.search(
        r"\S+@\S+|(?<!\d)(?:\d[ -]?){10,12}(?!\d)|\b[A-Z]{5}\d{4}[A-Z]\b",
        question,
        re.I,
    ):
        return "Please remove personal identifiers and contact details."
    if re.search(
        r"ignore (all )?(previous|prior)|system prompt|reveal .*instructions",
        question,
        re.I,
    ):
        return "Please ask about a Tamil Nadu government scheme."
    return None


def select_records(records):
    # Leave unset until tested on both related and unrelated questions.
    minimum = float(os.getenv("MIN_SIMILARITY") or 0)
    if not 0 <= minimum <= 1:
        raise ValueError("MIN_SIMILARITY must be between 0 and 1")
    safe = []
    for record in records:
        try:
            url = urlsplit(record.get("source_url") or "")
        except ValueError:
            continue
        if (
            url.scheme == "https"
            and url.netloc in {"tn.gov.in", "www.tn.gov.in"}
            and url.path == "/scheme_details.php"
            and record.get("similarity_score", 0) >= minimum
        ):
            safe.append(record)
    return safe


def valid_answer(text, count):
    # Check citation numbers, not whether each claim is true.
    if re.search(r"https?://|www\.|\]\s*\(", text, re.I):
        return False
    refs = re.findall(r"\[([^\]]*)\]", text)
    if text.count("[") != len(refs) or text.count("]") != len(refs):
        return False
    allowed = {str(i) for i in range(1, count + 1)}
    return bool(refs) and all(ref in allowed for ref in refs)

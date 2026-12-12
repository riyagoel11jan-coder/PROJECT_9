"""Audience settings -> one instruction block appended to every AI prompt:
reading level, output language and subject focus. Pure text; no API calls."""

LEVELS = {
    "Simple": "Write for a complete beginner: short sentences, everyday words, no jargon. If a technical term is "
              "unavoidable, explain it in brackets in a few words. Add a one-line 'In plain words:' summary at the end.",
    "Standard": "Write for an informed general reader. Define uncommon terms briefly.",
    "Expert": "Write for a specialist: precise, compact, technical terms allowed without explanation.",
}
LANGUAGES = ["English", "Hindi", "Spanish", "French", "German", "Portuguese", "Arabic", "Bengali",
             "Tamil", "Telugu", "Marathi", "Gujarati", "Japanese", "Chinese (Simplified)", "Indonesian"]
FOCUS = {
    "Finance & markets": "",
    "Any topic": "The topic may not be about business or finance. Wherever the instructions mention business or "
                 "market implications, describe the broader impact instead (people, policy, industry, society), "
                 "labelled as interpretation. Do not force a financial angle.",
}


def build(level: str = "Standard", language: str = "English", focus: str = "Finance & markets") -> str:
    parts = [LEVELS.get(level, LEVELS["Standard"])]
    if language and language != "English" and language in LANGUAGES:
        parts.append(f"Write the entire response in {language}. Keep source IDs such as [S1] or [D2], URLs, numbers, "
                     "ticker symbols and company names exactly as given.")
    parts.append(FOCUS.get(focus, ""))
    body = " ".join(p for p in parts if p)
    return ("Output style (follow it, but never relax the grounding rules above): " + body) if body else ""

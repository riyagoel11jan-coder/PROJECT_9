"""Citation checking for grounded answers: [S3] (articles), [D2] (document passages)."""
import re


def cited_ids(text: str, prefix: str = "S") -> set[int]:
    return {int(x) for x in re.findall(rf"\[{prefix}(\d+)\]", text or "")}


def check(text: str, valid: set[int], prefix: str = "S") -> tuple[set[int], list[int], str | None]:
    """(cited, invalid_ids, warning). Warns on invented IDs and on answers with no citations."""
    cited = cited_ids(text, prefix)
    bad = sorted(cited - valid)
    msgs = []
    if bad:
        msgs.append("Invalid citation(s): " + ", ".join(f"{prefix}{b}" for b in bad) + " - these sources were not provided.")
    if not cited:
        msgs.append("No citations in this answer; treat it with caution.")
    return cited, bad, " ".join(msgs) or None

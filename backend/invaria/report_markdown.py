import re


def plain_text(value: str) -> str:
    """Render untrusted prose as literal Markdown text."""
    return re.sub(r"([\\`*_{}\[\]()<>#+.!|~&:>=-])", r"\\\1", value)


def fenced(value: str, language: str) -> str:
    fence = "`" * max(4, max((len(run) for run in re.findall(r"`+", value)), default=0) + 1)
    return f"{fence}{language}\n{value}\n{fence}"

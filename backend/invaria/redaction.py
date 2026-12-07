"""Deterministic, idempotent redaction at all untrusted text boundaries."""

import re

REDACTED = "[REDACTED]"
SECRET = r"(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|token|snmp[_-]?community)"


def redact(value: str) -> str:
    value = re.sub(
        r"-----BEGIN ([A-Z ]*PRIVATE KEY)-----.*?-----END \1-----",
        REDACTED, value, flags=re.S,
    )
    value = re.sub(r"(?i)(\b[a-z][a-z0-9+.-]{0,31}://[^\s/:@]+:)[^\s/@]+(@)", r"\1[REDACTED]\2", value)
    value = re.sub(r"(?i)(\bBearer\s+)(?!\[REDACTED\])[^\s'\";,}]+", r"\1[REDACTED]", value)
    value = re.sub(
        rf"(?is)((?:\b[\w.-]{{0,80}}{SECRET}[\w.-]{{0,80}})(?:['\"])?\s*[:=]\s*)(['\"])(.*?)\2",
        lambda m: m[1] + m[2] + REDACTED + m[2], value,
    )
    value = re.sub(
        rf"(?im)(\b[\w.-]{{0,80}}{SECRET}[\w.-]{{0,80}}\s*[:=]\s*)(?!['\"\[\s])[^\s,;}}]+",
        r"\1[REDACTED]", value,
    )
    value = re.sub(
        rf"(?i)(os\.(?:getenv|environ\.get)\(\s*['\"][^'\"]*{SECRET}[^'\"]*['\"]\s*,\s*)(['\"])(.*?)\2",
        lambda m: m[1] + m[2] + REDACTED + m[2], value,
    )
    return re.sub(
        rf"(?i)(Field\(\s*default\s*=\s*)(['\"])(.*?)\2(?=\s*,\s*alias\s*=\s*['\"][^'\"]*{SECRET}[^'\"]*['\"])",
        lambda m: m[1] + m[2] + REDACTED + m[2], value,
    )


def scrub(value):
    """Redact free text without rewriting schema keys or numeric metadata."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: REDACTED if re.fullmatch(SECRET, str(key), re.I) and isinstance(item, str)
                else scrub(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(item) for item in value]
    return value

import re

STEP_PREFIX_RE = re.compile(r"^(given|when|then|and|but)\s+", re.I)

def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_")
    return text.lower() or "generated"

def to_js_identifier(text: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", text) if p]
    if not parts:
        return "generatedName"
    name = parts[0].lower() + "".join(p[:1].upper() + p[1:] for p in parts[1:])
    if name[0].isdigit():
        name = "n" + name
    return name

def normalize_step_line(line: str) -> str:
    return STEP_PREFIX_RE.sub("", line.strip()).strip()

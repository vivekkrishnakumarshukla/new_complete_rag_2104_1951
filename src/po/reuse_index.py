import re
from pathlib import Path
from typing import Dict, List

def load_pageobject_index(framework_root: str, patched_root: str = "") -> List[Dict]:
    roots = []
    if patched_root:
        roots.append(Path(patched_root))
    roots.append(Path(framework_root))
    seen = set()
    pageobjects: List[Dict] = []
    for root in roots:
        if not root.exists():
            continue
        for p in root.rglob("*.js"):
            if p.name in seen:
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            cls_match = re.search(r"export class (\w+)|class (\w+)", txt)
            if not cls_match:
                continue
            cls = cls_match.group(1) or cls_match.group(2)
            methods = [m.group(1) for m in re.finditer(r"async (\w+)\(", txt) if m.group(1) != "open"]
            pageobjects.append({"file": p.name, "path": str(p), "class": cls, "var": cls[0].lower() + cls[1:], "methods": methods})
            seen.add(p.name)
    return pageobjects

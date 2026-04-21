import re
from pathlib import Path
from typing import List
from src.utils.fs import write_text

def _find_class_body_bounds(text: str):
    class_match = re.search(r"(export\s+class\s+\w+\s*\{)|(class\s+\w+\s*\{)", text)
    if not class_match:
        return None
    start = class_match.end() - 1
    depth = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return start, idx
    return None

def insert_methods_into_class(source: str, method_blocks: List[str]) -> str:
    bounds = _find_class_body_bounds(source)
    if not bounds:
        return source
    start, end = bounds
    body = source[start+1:end].rstrip()
    for method in method_blocks:
        method_name_match = re.search(r"async\s+(\w+)\(", method)
        if method_name_match and re.search(rf"async\s+{re.escape(method_name_match.group(1))}\(", body):
            continue
        body += "\n\n" + method.rstrip() + "\n"
    return source[:start+1] + body + source[end:]

def ensure_locator_map(source: str, page_name: str, locators: dict) -> str:
    export_name = f"{page_name}Locators"
    if f"export const {export_name}" in source:
        pattern = re.compile(rf"export const {re.escape(export_name)} = \{{(.*?)\}};", re.S)
        m = pattern.search(source)
        if not m:
            return source
        existing = m.group(1)
        additions = []
        for key, val in locators.items():
            if re.search(rf"\b{re.escape(key)}\b\s*:", existing):
                continue
            additions.append(f"  {key}: {val},")
        if not additions:
            return source
        new_block = "export const " + export_name + " = {\n" + existing.strip() + ("\n" if existing.strip() else "") + "\n".join(additions) + "\n};"
        return source[:m.start()] + new_block + source[m.end():]
    block = "export const " + export_name + " = {\n" + "\n".join([f"  {k}: {v}," for k, v in locators.items()]) + "\n};\n\n"
    return block + source

def ensure_constructor_locators(source: str, page_name: str) -> str:
    export_name = f"{page_name}Locators"
    if "this.locators =" in source:
        return source
    pattern = re.compile(r"constructor\((.*?)\)\s*\{(.*?)\}", re.S)
    m = pattern.search(source)
    if not m:
        return source
    ctor_body = m.group(2).rstrip()
    insertion = f"\n    this.locators = Object.fromEntries(Object.entries({export_name}).map(([k, v]) => [k, this.page.locator(v)]));"
    new_ctor = f"constructor({m.group(1)}) {{{ctor_body}{insertion}\n  }}"
    return source[:m.start()] + new_ctor + source[m.end():]

def patch_pageobject_file(source_path: str, output_path: str, page_name: str, locators: dict, method_blocks: List[str]) -> str:
    source = Path(source_path).read_text(encoding="utf-8", errors="ignore")
    source = ensure_locator_map(source, page_name, locators)
    source = ensure_constructor_locators(source, page_name)
    source = insert_methods_into_class(source, method_blocks)
    write_text(output_path, source)
    return output_path

import subprocess
from pathlib import Path
from typing import Dict

def launch_code_gen(base_url: str, state_file: str, output_file: str) -> Dict:
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "npx", "playwright", "codegen", base_url,
        "--output", output_file,
    ]
    if state_file:
        cmd.extend(["--load-storage", state_file])
    return {"command": cmd, "note": "Run this command interactively to record real Playwright JS."}

def merge_codegen_to_pageobject(codegen_file: str, pageobject_file: str, method_name: str) -> Dict:
    code = Path(codegen_file).read_text(encoding="utf-8", errors="ignore")
    steps = []
    for line in code.splitlines():
        stripped = line.strip()
        if stripped.startswith("await page.") or stripped.startswith("await context.") or stripped.startswith("await expect("):
            steps.append("    " + stripped.replace("page.", "this.page."))
    method = "  async " + method_name + "() {\n" + "\n".join(steps) + "\n  }\n"
    po_path = Path(pageobject_file)
    src = po_path.read_text(encoding="utf-8", errors="ignore")
    if method_name not in src:
        src = src.rstrip()[:-1] + "\n\n" + method + "}\n"
    po_path.write_text(src, encoding="utf-8")
    return {"merged_method": method_name, "pageobject_file": pageobject_file}

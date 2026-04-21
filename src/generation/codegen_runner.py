import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict


def _find_npx() -> str | None:
    candidates = []

    if os.name == "nt":
        candidates.extend(["npx.cmd", "npx.exe", "npx"])
    else:
        candidates.extend(["npx"])

    for name in candidates:
        resolved = shutil.which(name)
        if resolved:
            return resolved

    return None


def launch_code_gen(
    base_url: str,
    state_file: str,
    output_file: str,
    execute: bool = True,
) -> Dict:
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)

    npx_path = _find_npx()
    if not npx_path:
        return {
            "error": "npx_not_found",
            "message": "Could not find npx on PATH. Install Node.js or open a terminal where npm/npx is available.",
            "manual_checks": [
                "where npx",
                "node -v",
                "npm -v",
            ],
        }

    base_cmd = [
        npx_path,
        "playwright",
        "codegen",
        base_url,
        "--output",
        output_file,
    ]

    if state_file:
        base_cmd.extend(["--load-storage", state_file])

    if not execute:
        return {
            "command": base_cmd,
            "note": "Run this command interactively to record real Playwright JS.",
        }

    try:
        if os.name == "nt":
            # On Windows, .cmd launch is safest through cmd /c
            cmd = ["cmd", "/c"] + base_cmd
            creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            process = subprocess.Popen(
                cmd,
                shell=False,
                creationflags=creationflags,
            )
        else:
            process = subprocess.Popen(base_cmd, shell=False)

        return {
            "command": base_cmd,
            "pid": process.pid,
            "note": "Playwright codegen launched. Perform actions in the opened browser, then close it to save the file.",
        }

    except FileNotFoundError as e:
        return {
            "error": "launch_failed",
            "message": str(e),
            "command": base_cmd,
            "note": "Executable could not be launched. Verify Node.js / npm / npx installation and PATH.",
        }


def merge_codegen_to_pageobject(codegen_file: str, pageobject_file: str, method_name: str) -> Dict:
    code = Path(codegen_file).read_text(encoding="utf-8", errors="ignore")
    steps = []

    for line in code.splitlines():
        stripped = line.strip()
        if stripped.startswith("await page.") or stripped.startswith("await expect("):
            steps.append("    " + stripped.replace("page.", "this.page."))

    method = f"  async {method_name}() {{\n" + "\n".join(steps) + "\n  }\n"

    po_path = Path(pageobject_file)
    src = po_path.read_text(encoding="utf-8", errors="ignore")

    if method_name not in src:
        if src.rstrip().endswith("}"):
            src = src.rstrip()[:-1] + "\n\n" + method + "}\n"
        else:
            src += "\n\n" + method

    po_path.write_text(src, encoding="utf-8")

    return {
        "merged_method": method_name,
        "pageobject_file": pageobject_file,
    }
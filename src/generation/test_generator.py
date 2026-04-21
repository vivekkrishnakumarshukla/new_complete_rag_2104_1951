import json
from pathlib import Path
from src.utils.fs import ensure_dir
from src.utils.text import slugify
from src.po.reuse_index import load_pageobject_index
from src.generation.step_trace_mapper import build_trace_plan, save_trace_plan

def _render_imports(pageobjects, import_root: str) -> str:
    return "\n".join([f"import {{ {po['class']} }} from '{import_root}/{po['file']}';" for po in pageobjects])

def _render_inits(pageobjects) -> str:
    return "\n".join([f"  const {po['var']} = new {po['class']}(page);" for po in pageobjects])

def _render_step(step: dict) -> str:
    label = step.get("raw", "").replace("'", "")
    if step.get("mapped"):
        args = step.get("args", "")
        call = f"{step['pageObjectVar']}.{step['method']}({args})" if args else f"{step['pageObjectVar']}.{step['method']}()"
        return (
            f"  await test.step('{step['step_id']} - {label}', async () => {{\n"
            f"    await {call};\n"
            f"  }});"
        )
    reason = step.get("reason", "Unmapped step")
    return (
        f"  await test.step('{step['step_id']} - {label}', async () => {{\n"
        f"    throw new Error({json.dumps(reason + ': ' + step.get('raw', ''))});\n"
        f"  }});"
    )

def generate_tests(framework_root: str, testcase_file: str, base_url: str, output_dir: str, page_routes: str = "", page_routes_path: str = ""):
    if not page_routes and page_routes_path:
        page_routes = page_routes_path

    out_root = Path(output_dir)
    tests_dir = out_root / "generated_tests"
    ensure_dir(str(tests_dir))

    patched_root = str(Path(output_dir) / "patched_framework" / "pageObjects")
    pageobjects = load_pageobject_index(str(Path(framework_root) / "pageObjects"), patched_root)
    if not pageobjects:
        return {"generated_tests": [], "warning": "Run complete-pageobjects first.", "trace_file": "", "unmapped_steps_file": ""}

    trace_plan = build_trace_plan(testcase_file, framework_root, patched_root)
    trace_file = save_trace_plan(trace_plan, output_dir)

    unmapped_file = out_root / "unmapped_steps.json"
    unmapped_file.write_text(json.dumps(trace_plan.get("unmapped_steps", []), indent=2), encoding="utf-8")

    coverage = {
        "scenarios": len(trace_plan.get("scenarios", [])),
        "total_steps": sum(len(s.get("steps", [])) for s in trace_plan.get("scenarios", [])),
        "unmapped_steps": len(trace_plan.get("unmapped_steps", [])),
    }
    (out_root / "coverage_report.json").write_text(json.dumps(coverage, indent=2), encoding="utf-8")

    generated = []
    imports = _render_imports(pageobjects, "../patched_framework/pageObjects")
    inits = _render_inits(pageobjects)

    for idx, scenario in enumerate(trace_plan.get("scenarios", []), start=1):
        title = scenario.get("title", f"Scenario {idx}").replace("'", "")
        step_blocks = "\n".join(_render_step(step) for step in scenario.get("steps", []))

        code = f"""import {{ test, expect }} from '@playwright/test';
{imports}

const baseUrl = {base_url!r};
const testData = {{
  username: 'standard_user',
  password: 'secret_sauce',
  invalidUsername: 'locked_out_user',
  invalidPassword: 'wrong_password',
  firstName: 'John',
  lastName: 'Doe',
  postalCode: '500081'
}};

test('TC_{idx:03d} - {title}', async ({{ page }}) => {{
{inits}
{step_blocks}
}});
"""
        file_name = f"TC_{idx:03d}_{slugify(scenario.get('title', f'scenario_{idx}'))}.spec.js"
        file_path = tests_dir / file_name
        file_path.write_text(code, encoding="utf-8")
        generated.append(str(file_path))

    return {
        "generated_tests": generated,
        "trace_file": trace_file,
        "unmapped_steps_file": str(unmapped_file),
        "coverage_report": str(out_root / "coverage_report.json"),
        "page_routes_used": page_routes,
    }

import json
import typer
from pathlib import Path

from src.utils.fs import ensure_dir
from src.indexing.framework_indexer import index_framework
from src.dom.authenticated_scanner import save_auth_state, scan_pages
from src.generation.pageobject_generator import complete_pageobjects
from src.generation.test_generator import generate_tests
from src.generation.codegen_runner import launch_code_gen, merge_codegen_to_pageobject
from src.orchestration.pipeline import run_pipeline

app = typer.Typer(no_args_is_help=True)

@app.command("index-framework")
def index_framework_cmd(framework_root: str, index_dir: str = typer.Option(".rag_index", "--index-dir")):
    typer.echo(json.dumps(index_framework(framework_root, index_dir), indent=2))

@app.command("save-auth-state")
def save_auth_state_cmd(base_url: str = typer.Option(..., "--base-url"), auth_config: str = typer.Option(..., "--auth-config"), state_file: str = typer.Option(".playwright/auth.json", "--state-file")):
    typer.echo(json.dumps(save_auth_state(base_url, auth_config, state_file), indent=2))

@app.command("scan-dom")
def scan_dom_cmd(base_url: str = typer.Option(..., "--base-url"), auth_config: str = typer.Option(..., "--auth-config"), page_routes: str = typer.Option(..., "--page-routes"), state_file: str = typer.Option(".playwright/auth.json", "--state-file"), output_dir: str = typer.Option("output/generated", "--output-dir")):
    ensure_dir(output_dir)
    out = str(Path(output_dir) / "dom_inventory.json")
    typer.echo(json.dumps(scan_pages(base_url, auth_config, page_routes, state_file, out), indent=2))

@app.command("complete-pageobjects")
def complete_pageobjects_cmd(framework_root: str, testcase_file: str = typer.Option(..., "--testcase-file"), base_url: str = typer.Option(..., "--base-url"), auth_config: str = typer.Option(..., "--auth-config"), page_routes: str = typer.Option(..., "--page-routes"), state_file: str = typer.Option(".playwright/auth.json", "--state-file"), output_dir: str = typer.Option("output/generated", "--output-dir")):
    ensure_dir(output_dir)
    dom_inventory = str(Path(output_dir) / "dom_inventory.json")
    if not Path(dom_inventory).exists():
        scan_pages(base_url, auth_config, page_routes, state_file, dom_inventory)
    typer.echo(json.dumps(complete_pageobjects(framework_root, testcase_file, dom_inventory, output_dir), indent=2))

@app.command("generate-tests")
def generate_tests_cmd(framework_root: str, testcase_file: str = typer.Option(..., "--testcase-file"), base_url: str = typer.Option(..., "--base-url"), page_routes: str = typer.Option("", "--page-routes"), output_dir: str = typer.Option("output/generated", "--output-dir")):
    ensure_dir(output_dir)
    typer.echo(json.dumps(generate_tests(framework_root, testcase_file, base_url, output_dir, page_routes=page_routes), indent=2))

@app.command("generate-e2e")
def generate_e2e_cmd(framework_root: str, testcase_file: str = typer.Option(..., "--testcase-file"), base_url: str = typer.Option(..., "--base-url"), auth_config: str = typer.Option(..., "--auth-config"), page_routes: str = typer.Option(..., "--page-routes"), state_file: str = typer.Option(".playwright/auth.json", "--state-file"), index_dir: str = typer.Option(".rag_index", "--index-dir"), output_dir: str = typer.Option("output/generated", "--output-dir")):
    ensure_dir(output_dir)
    summary = run_pipeline(framework_root, testcase_file, base_url, auth_config, page_routes, state_file, index_dir, output_dir)
    Path(output_dir, "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    typer.echo(json.dumps(summary, indent=2))

@app.command("assisted-codegen")
def assisted_codegen_cmd(
    base_url: str = typer.Option(..., "--base-url"),
    state_file: str = typer.Option(".playwright/auth.json", "--state-file"),
    output_file: str = typer.Option("output/generated/manual_codegen.js", "--output-file")
):
    typer.echo(json.dumps(launch_code_gen(base_url, state_file, output_file, execute=True), indent=2))
#def assisted_codegen_cmd(base_url: str = typer.Option(..., "--base-url"), state_file: str = typer.Option(".playwright/auth.json", "--state-file"), output_file: str = typer.Option("output/generated/manual_codegen.js", "--output-file")):
#    typer.echo(json.dumps(launch_code_gen(base_url, state_file, output_file), indent=2))

@app.command("merge-codegen")
def merge_codegen_cmd(codegen_file: str = typer.Option(..., "--codegen-file"), pageobject_file: str = typer.Option(..., "--pageobject-file"), method_name: str = typer.Option(..., "--method-name")):
    typer.echo(json.dumps(merge_codegen_to_pageobject(codegen_file, pageobject_file, method_name), indent=2))

if __name__ == "__main__":
    app()

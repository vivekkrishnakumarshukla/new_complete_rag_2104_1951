from pathlib import Path
from src.indexing.framework_indexer import index_framework
from src.dom.authenticated_scanner import scan_pages
from src.generation.pageobject_generator import complete_pageobjects
from src.generation.test_generator import generate_tests

def run_pipeline(framework_root: str, testcase_file: str, base_url: str, auth_config: str, page_routes: str, state_file: str, index_dir: str, output_dir: str):
    index_result = index_framework(framework_root, index_dir)
    dom_inventory_path = str(Path(output_dir) / "dom_inventory.json")
    scan_result = scan_pages(base_url, auth_config, page_routes, state_file, dom_inventory_path)
    patch_result = complete_pageobjects(framework_root, testcase_file, dom_inventory_path, output_dir)
    tests_result = generate_tests(framework_root, testcase_file, base_url, output_dir, page_routes=page_routes)
    return {
        "index": index_result,
        "dom_inventory": dom_inventory_path,
        "pageobjects": patch_result,
        "tests": tests_result,
    }

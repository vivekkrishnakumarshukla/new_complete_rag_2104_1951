import json
import re
from pathlib import Path
from typing import Dict, List

from src.dom.locator_resolver import load_inventory, resolve_hint_from_inventory
from src.planning.flow_parser import parse_scenarios_from_file, canonicalize_step
from src.po.reuse_index import load_pageobject_index
from src.po.js_class_patcher import patch_pageobject_file
from src.utils.fs import ensure_dir

ACTION_METHOD_NAME = {
    "open_login": "open",
    "login_valid": "login",
    "login_invalid": "login",
    "submit_login": "clickLogin",
    "verify_dashboard": "verifyDashboard",
    "add_to_cart": "addItemToCart",
    "open_cart": "openCart",
    "start_checkout": "checkout",
    "fill_checkout_info": "fillCheckoutInfo",
    "continue_checkout": "continueCheckout",
    "finish_checkout": "finishCheckout",
    "verify_checkout_complete": "verifyCheckoutComplete",
    "logout": "logout",
}

ACTION_CLASS_HINTS = {
    "login": "LoginPage",
    "inventory": "InventoryPage",
    "cart": "CartPage",
    "checkout": "CheckoutPage",
    "complete": "CheckoutCompletePage",
}

def _locator_key_from_hint(hint: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", hint) if p]
    if not parts:
        return "element"
    name = parts[0].lower() + "".join(p[:1].upper() + p[1:] for p in parts[1:])
    return name

def _build_method(action: str, locator_key: str) -> str:
    if action == "login_valid":
        return f"""  async login(username, password) {{
    await this.locators.usernameInput.fill(username);
    await this.locators.passwordInput.fill(password);
    await this.locators.loginButton.click();
  }}"""
    if action == "login_invalid":
        return f"""  async login(username, password) {{
    await this.locators.usernameInput.fill(username);
    await this.locators.passwordInput.fill(password);
    await this.locators.loginButton.click();
  }}"""
    if action == "submit_login":
        return """  async clickLogin() {
    await this.locators.loginButton.click();
  }"""
    if action == "verify_dashboard":
        return f"""  async verifyDashboard() {{
    await this.locators.{locator_key}.waitFor();
  }}"""
    if action == "add_to_cart":
        return f"""  async addItemToCart() {{
    await this.locators.{locator_key}.click();
  }}"""
    if action == "open_cart":
        return f"""  async openCart() {{
    await this.locators.{locator_key}.click();
  }}"""
    if action == "start_checkout":
        return f"""  async checkout() {{
    await this.locators.{locator_key}.click();
  }}"""
    if action == "fill_checkout_info":
        return """  async fillCheckoutInfo(firstName, lastName, postalCode) {
    await this.locators.firstNameInput.fill(firstName);
    await this.locators.lastNameInput.fill(lastName);
    await this.locators.postalCodeInput.fill(postalCode);
  }"""
    if action == "continue_checkout":
        return f"""  async continueCheckout() {{
    await this.locators.{locator_key}.click();
  }}"""
    if action == "finish_checkout":
        return f"""  async finishCheckout() {{
    await this.locators.{locator_key}.click();
  }}"""
    if action == "verify_checkout_complete":
        return f"""  async verifyCheckoutComplete() {{
    await this.locators.{locator_key}.waitFor();
  }}"""
    if action == "logout":
        return f"""  async logout() {{
    await this.locators.{locator_key}.click();
  }}"""
    return f"""  async {ACTION_METHOD_NAME.get(action, 'performStep')}() {{
    await this.locators.{locator_key}.click();
  }}"""

def _ensure_login_locators(locators: dict, inventory: dict):
    for hint, key in [("username input", "usernameInput"), ("password input", "passwordInput"), ("login button", "loginButton")]:
        if key in locators:
            continue
        resolved = resolve_hint_from_inventory(inventory, hint, "login")
        if resolved.get("best_locator"):
            locators[key] = json.dumps(resolved["best_locator"].replace("page.", "", 1))

def _ensure_checkout_inputs(locators: dict, inventory: dict):
    for hint, key in [("first name input", "firstNameInput"), ("last name input", "lastNameInput"), ("postal code input", "postalCodeInput")]:
        if key in locators:
            continue
        resolved = resolve_hint_from_inventory(inventory, hint, "checkout")
        if resolved.get("best_locator"):
            locators[key] = json.dumps(resolved["best_locator"].replace("page.", "", 1))

def complete_pageobjects(framework_root: str, testcase_file: str, dom_inventory_path: str, output_dir: str) -> Dict:
    inventory = load_inventory(dom_inventory_path)
    scenarios = parse_scenarios_from_file(testcase_file)
    patched_root = Path(output_dir) / "patched_framework" / "pageObjects"
    ensure_dir(str(patched_root))
    pageobjects = load_pageobject_index(str(Path(framework_root) / "pageObjects"))
    by_class = {po["class"]: po for po in pageobjects}

    patches = {}
    for scenario in scenarios:
        for step in scenario["steps"]:
            canon = canonicalize_step(step["normalized"])
            action = canon["action"]
            if action == "unmapped":
                continue
            route_hint = canon.get("route_hint")
            class_name = ACTION_CLASS_HINTS.get(route_hint)
            if not class_name:
                continue
            source_po = by_class.get(class_name)
            if not source_po:
                # synthesize target file if absent
                source_path = Path(framework_root) / "pageObjects" / f"{class_name}.js"
                if not source_path.exists():
                    source_path.write_text(f"export class {class_name} {{\n  constructor(page) {{\n    this.page = page;\n  }}\n}}\n", encoding="utf-8")
                source_po = {"class": class_name, "path": str(source_path), "file": f"{class_name}.js", "methods": []}
                by_class[class_name] = source_po

            target = patches.setdefault(class_name, {"source": source_po["path"], "locators": {}, "methods": []})
            hint = canon.get("hint", "")
            resolved = resolve_hint_from_inventory(inventory, hint, route_hint)
            method_name = ACTION_METHOD_NAME.get(action)
            if action in {"login_valid", "login_invalid", "submit_login"}:
                _ensure_login_locators(target["locators"], inventory)
            if action == "fill_checkout_info":
                _ensure_checkout_inputs(target["locators"], inventory)

            if resolved.get("best_locator"):
                locator_key = _locator_key_from_hint(hint)
                target["locators"].setdefault(locator_key, json.dumps(resolved["best_locator"].replace("page.", "", 1)))
                method_block = _build_method(action, locator_key)
                if method_block not in target["methods"]:
                    target["methods"].append(method_block)

    patched_files = []
    for class_name, patch in patches.items():
        page_name = class_name[0].lower() + class_name[1:].replace("Page", "")
        output_path = patched_root / Path(patch["source"]).name
        patch_pageobject_file(patch["source"], str(output_path), page_name, patch["locators"], patch["methods"])
        patched_files.append(str(output_path))

    return {"patched_files": patched_files, "patched_root": str(patched_root)}

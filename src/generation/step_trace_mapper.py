import json
from pathlib import Path
from typing import Dict, List
from src.planning.flow_parser import parse_scenarios_from_file, canonicalize_step
from src.po.reuse_index import load_pageobject_index

ACTION_METHOD_PREFERENCE = {
    "open_login": ["open"],
    "login_valid": ["login"],
    "login_invalid": ["login"],
    "submit_login": ["clickLogin", "login"],
    "verify_dashboard": ["verifyDashboard", "verifyInventory"],
    "add_to_cart": ["addItemToCart", "addProductToCart"],
    "open_cart": ["openCart", "goToCart"],
    "start_checkout": ["checkout", "startCheckout"],
    "fill_checkout_info": ["fillCheckoutInfo", "enterCheckoutInformation"],
    "continue_checkout": ["continueCheckout", "clickContinue"],
    "finish_checkout": ["finishCheckout", "clickFinish"],
    "verify_checkout_complete": ["verifyCheckoutComplete", "verifyOrderComplete"],
    "logout": ["logout"],
}

CLASS_HINT_BY_ROUTE = {
    "login": ["LoginPage"],
    "inventory": ["InventoryPage", "DashboardPage", "HomePage"],
    "cart": ["CartPage"],
    "checkout": ["CheckoutPage"],
    "complete": ["CheckoutCompletePage", "CompletePage"],
}

def _choose_pageobject(action: str, route_hint: str, pageobjects: List[Dict]):
    for hint in CLASS_HINT_BY_ROUTE.get(route_hint or "", []):
        for po in pageobjects:
            if po["class"] == hint or hint.lower() in po["class"].lower():
                return po
    preferred = ACTION_METHOD_PREFERENCE.get(action, [])
    for po in pageobjects:
        for method in po["methods"]:
            if method in preferred:
                return po
    return pageobjects[0] if pageobjects else None

def _choose_method(action: str, po: Dict):
    preferred = ACTION_METHOD_PREFERENCE.get(action, [])
    lower_map = {m.lower(): m for m in po["methods"]}
    for wanted in preferred:
        if wanted.lower() in lower_map:
            return lower_map[wanted.lower()]
    return None

def _args_for_action(action: str) -> str:
    if action == "login_valid":
        return "testData.username, testData.password"
    if action == "login_invalid":
        return "testData.invalidUsername, testData.invalidPassword"
    if action == "fill_checkout_info":
        return "testData.firstName, testData.lastName, testData.postalCode"
    return ""

def build_trace_plan(testcase_file: str, framework_root: str, patched_root: str) -> Dict:
    scenarios = parse_scenarios_from_file(testcase_file)
    pageobjects = load_pageobject_index(str(Path(framework_root) / "pageObjects"), patched_root)
    plan = {"scenarios": [], "unmapped_steps": []}

    for scenario in scenarios:
        trace_steps = []
        for step in scenario["steps"]:
            canon = canonicalize_step(step["normalized"])
            action = canon["action"]
            route_hint = canon.get("route_hint")
            if action == "unmapped":
                item = {"scenario": scenario["title"], "step_id": step["id"], "raw": step["raw"], "reason": "No canonical action matched", "mapped": False}
                trace_steps.append(item)
                plan["unmapped_steps"].append(item)
                continue
            po = _choose_pageobject(action, route_hint, pageobjects)
            method = _choose_method(action, po) if po else None
            if not po or not method:
                item = {"scenario": scenario["title"], "step_id": step["id"], "raw": step["raw"], "action": action, "reason": "No matching pageObject/method found", "mapped": False}
                trace_steps.append(item)
                plan["unmapped_steps"].append(item)
                continue
            trace_steps.append({
                "step_id": step["id"],
                "raw": step["raw"],
                "normalized": step["normalized"],
                "action": action,
                "mapped": True,
                "pageObjectClass": po["class"],
                "pageObjectVar": po["var"],
                "method": method,
                "args": _args_for_action(action),
            })
        plan["scenarios"].append({"title": scenario["title"], "steps": trace_steps})
    return plan

def save_trace_plan(plan: Dict, output_dir: str) -> str:
    out = Path(output_dir) / "step_trace_plan.json"
    out.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return str(out)

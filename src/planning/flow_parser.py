import re
from pathlib import Path
from typing import Dict, List
from src.utils.text import normalize_step_line

def parse_scenarios_from_file(testcase_file: str) -> List[Dict]:
    text = Path(testcase_file).read_text(encoding="utf-8", errors="ignore")
    lines = [line.rstrip() for line in text.splitlines()]
    scenarios = []
    current_title = None
    current_steps = []

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("scenario:"):
            if current_title:
                scenarios.append({"title": current_title, "steps": current_steps[:]})
            current_title = line.split(":", 1)[1].strip() or "Scenario"
            current_steps = []
            continue
        normalized = normalize_step_line(line)
        if current_title is None:
            current_title = normalized
            continue
        current_steps.append({"id": f"S{len(current_steps)+1:02d}", "raw": line, "normalized": normalized})

    if current_title:
        scenarios.append({"title": current_title, "steps": current_steps[:]})

    if not scenarios:
        blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
        for block in blocks:
            lines = [x.strip() for x in block.splitlines() if x.strip()]
            title = lines[0]
            steps = [{"id": f"S{idx:02d}", "raw": s, "normalized": s} for idx, s in enumerate(lines[1:], start=1)]
            scenarios.append({"title": title, "steps": steps})
    return scenarios

def canonicalize_step(step_text: str) -> Dict:
    s = step_text.lower().strip()
    mapping = [
        (r"user is on login page|navigate to login|open login", ("open_login", "login page", "login")),
        (r"enter[s]? valid username and password|login with valid", ("login_valid", "username password", "login")),
        (r"enter[s]? invalid username and password|login with invalid", ("login_invalid", "username password", "login")),
        (r"clicks? login button|click login", ("submit_login", "login button", "login")),
        (r"dashboard should be displayed|inventory should be displayed|verify dashboard|verify inventory", ("verify_dashboard", "inventory title", "inventory")),
        (r"add.*cart|click.*add to cart", ("add_to_cart", "add to cart button", "inventory")),
        (r"cart page should be displayed|open cart|click cart|navigate to cart", ("open_cart", "shopping cart link", "cart")),
        (r"click.*checkout|checkout page should be displayed|navigate to checkout", ("start_checkout", "checkout button", "checkout")),
        (r"enter.*first name.*last name.*postal code|fill checkout information|provide shipping information", ("fill_checkout_info", "first name input", "checkout")),
        (r"click.*continue|continue to overview", ("continue_checkout", "continue button", "checkout")),
        (r"click.*finish|complete checkout", ("finish_checkout", "finish button", "checkout")),
        (r"order should be completed|checkout complete|thank you for your order|verify checkout complete", ("verify_checkout_complete", "checkout complete container", "complete")),
        (r"logout", ("logout", "logout link", "login")),
    ]
    for pattern, payload in mapping:
        if re.search(pattern, s):
            return {"action": payload[0], "hint": payload[1], "route_hint": payload[2]}
    return {"action": "unmapped", "hint": step_text, "route_hint": None}

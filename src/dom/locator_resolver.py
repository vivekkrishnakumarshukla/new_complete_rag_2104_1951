import json
import re
from pathlib import Path
from typing import Dict, List, Optional

TEST_ID_ATTRS = ["data-testid", "data-test", "data-qa", "data-cy"]


def _escape_js_text(s: str) -> str:
    return s.replace("\\", "\\\\").replace("'", "\\'")


def load_inventory(path: str) -> Dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def stable_id(value: str) -> bool:
    if not value:
        return False
    if re.search(r"\d{5,}", value):
        return False
    return True


def candidate_rank(strategy: str) -> int:
    return {
        "testid": 100,
        "id": 95,
        "name": 90,
        "label": 85,
        "placeholder": 80,
        "role": 75,
        "text": 70,
        "css": 60,
    }.get(strategy, 0)


def _js_call(function_name: str, arg: str) -> str:
    return f"{function_name}({json.dumps(arg)})"


def build_candidates(el: Dict) -> List[Dict]:
    cands: List[Dict] = []
    attrs = el.get("attrs", {})
    tag = el.get("tag", "")
    etype = el.get("type", "")
    text = el.get("text", "")
    elem_id = el.get("id", "")
    name = el.get("name", "")
    placeholder = el.get("placeholder", "")
    aria = el.get("ariaLabel", "")
    role = el.get("role", "")

    for attr in TEST_ID_ATTRS:
        if attrs.get(attr):
            selector = f'[{attr}="{attrs[attr]}"]'
            cands.append({
                "strategy": "testid",
                "locator": _js_call("page.locator", selector),
                "reason": attr,
            })

    if stable_id(elem_id):
        selector = f"#{elem_id}"
        cands.append({
            "strategy": "id",
            "locator": _js_call("page.locator", selector),
            "reason": "stable id",
        })

    if name:
        selector = f'[name="{name}"]'
        cands.append({
            "strategy": "name",
            "locator": _js_call("page.locator", selector),
            "reason": "name",
        })

    if aria:
        cands.append({
            "strategy": "label",
            "locator": _js_call("page.getByLabel", aria),
            "reason": "aria-label",
        })

    if placeholder:
        cands.append({
            "strategy": "placeholder",
            "locator": _js_call("page.getByPlaceholder", placeholder),
            "reason": "placeholder",
        })

    if role and text:
        safe_text = re.escape(text[:40])
        cands.append({
            "strategy": "role",
            "locator": f"page.getByRole({json.dumps(role)}, {{ name: /{safe_text}/i }})",
            "reason": "role + name",
        })

    if tag == "button" and text:
        safe_text = re.escape(text[:40])
        cands.append({
            "strategy": "role",
            "locator": f"page.getByRole('button', {{ name: /{safe_text}/i }})",
            "reason": "button text",
        })

    if tag == "a" and text:
        safe_text = re.escape(text[:40])
        cands.append({
            "strategy": "role",
            "locator": f"page.getByRole('link', {{ name: /{safe_text}/i }})",
            "reason": "link text",
        })

    if text:
        cands.append({
            "strategy": "text",
            "locator": _js_call("page.getByText", text[:60]),
            "reason": "visible text",
        })

    css = tag or "*"
    if etype:
        css += f'[type="{etype}"]'

    cands.append({
        "strategy": "css",
        "locator": _js_call("page.locator", css),
        "reason": "css fallback",
    })

    return cands


def score_hint_against_element(hint: str, el: Dict) -> int:
    hint_tokens = [t for t in re.split(r"[\s_]+", hint.lower()) if t]
    hay = " ".join([
        (el.get("text") or "").lower(),
        (el.get("id") or "").lower(),
        (el.get("name") or "").lower(),
        (el.get("placeholder") or "").lower(),
        (el.get("ariaLabel") or "").lower(),
        (el.get("role") or "").lower(),
        (el.get("type") or "").lower(),
        " ".join([f"{k} {v}".lower() for k, v in (el.get("attrs") or {}).items()]),
    ])
    return sum(1 for t in hint_tokens if t in hay)


def resolve_hint_from_inventory(inventory: Dict, hint: str, route_name: Optional[str] = None) -> Dict:
    candidates: List[Dict] = []
    pages = inventory.get("pages", [])

    for page in pages:
        if route_name and page.get("name") != route_name:
            continue

        for el in page.get("elements", []):
            score = score_hint_against_element(hint, el)
            if score <= 0:
                continue

            for cand in build_candidates(el):
                candidates.append({
                    "score": score + (candidate_rank(cand["strategy"]) / 100.0),
                    "page": page.get("name"),
                    **cand,
                })

    candidates.sort(key=lambda x: x["score"], reverse=True)

    if not candidates:
        return {
            "hint": hint,
            "best_locator": None,
            "route_name": route_name,
            "alternatives": [],
        }

    best = candidates[0]
    return {
        "hint": hint,
        "best_locator": best["locator"],
        "route_name": best["page"],
        "best_strategy": best["strategy"],
        "alternatives": [
            {
                "locator": x["locator"],
                "strategy": x["strategy"],
                "page": x["page"],
            }
            for x in candidates[:5]
        ],
    }

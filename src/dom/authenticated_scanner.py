import json
import os
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from src.utils.fs import write_text


def load_json(path: str) -> Dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def perform_login(page, auth_cfg: Dict) -> None:
    load_dotenv()

    username = os.getenv(auth_cfg.get("username_env", "DOM_USERNAME"), "")
    password = os.getenv(auth_cfg.get("password_env", "DOM_PASSWORD"), "")
    username_selector = auth_cfg.get("username_selector")
    password_selector = auth_cfg.get("password_selector")
    submit_selector = auth_cfg.get("submit_selector")

    if username_selector and username:
        page.locator(username_selector).wait_for(state="visible", timeout=15000)
        page.locator(username_selector).fill(username)

    if password_selector and password:
        page.locator(password_selector).wait_for(state="visible", timeout=15000)
        page.locator(password_selector).fill(password)

    clicked = False
    if submit_selector:
        try:
            page.locator(submit_selector).wait_for(state="visible", timeout=10000)
            page.locator(submit_selector).click(timeout=10000)
            clicked = True
        except Exception:
            clicked = False

    if not clicked and password_selector:
        try:
            page.locator(password_selector).press("Enter")
        except Exception:
            pass

    wait_for_url = auth_cfg.get("post_login_wait_for_url")
    if wait_for_url:
        try:
            page.wait_for_url(wait_for_url, timeout=30000)
        except PlaywrightTimeoutError:
            pass

    page.wait_for_timeout(int(auth_cfg.get("extra_wait_ms", 1000)))


def save_auth_state(base_url: str, auth_config_path: str, state_file: str) -> Dict:
    auth_cfg = load_json(auth_config_path)

    state_path = Path(state_file)
    state_path.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(auth_cfg.get("login_url", base_url), wait_until="domcontentloaded", timeout=60000)
        perform_login(page, auth_cfg)
        page.context.storage_state(path=str(state_path))
        browser.close()

    return {"state_file": str(state_path)}


def _collect_elements(page) -> List[Dict]:
    js = r"""
() => {
  function attrs(el) {
    const out = {};
    for (const a of Array.from(el.attributes || [])) out[a.name] = a.value;
    return out;
  }

  function norm(s) {
    return (s || '').replace(/\s+/g, ' ').trim();
  }

  const nodes = Array.from(document.querySelectorAll(
    'input, textarea, select, button, a, label, [role], [data-testid], [data-test], [data-qa], [data-cy]'
  ));

  return nodes.map((el, idx) => ({
    index: idx,
    tag: (el.tagName || '').toLowerCase(),
    type: el.getAttribute('type') || '',
    role: el.getAttribute('role') || '',
    id: el.id || '',
    name: el.getAttribute('name') || '',
    placeholder: el.getAttribute('placeholder') || '',
    ariaLabel: el.getAttribute('aria-label') || '',
    text: norm(el.innerText || el.textContent || ''),
    attrs: attrs(el)
  }));
}
"""
    return page.evaluate(js)


def scan_pages(
    base_url: str,
    auth_config_path: str,
    page_routes_path: str,
    state_file: str,
    save_to: str,
) -> Dict:
    auth_cfg = load_json(auth_config_path) if auth_config_path else {}
    routes_cfg = load_json(page_routes_path) if page_routes_path else {"routes": [{"name": "base", "url": base_url}]}
    routes = routes_cfg.get("routes", [])
    inventory = {"base_url": base_url, "pages": []}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        if state_file and Path(state_file).exists():
            context = browser.new_context(storage_state=state_file)
        else:
            context = browser.new_context()

        page = context.new_page()

        first_url = auth_cfg.get("login_url", base_url) or base_url
        page.goto(first_url, wait_until="domcontentloaded", timeout=60000)

        should_login = bool(
            auth_cfg.get("username_selector") and auth_cfg.get("password_selector")
        ) and not (state_file and Path(state_file).exists())

        if should_login:
            perform_login(page, auth_cfg)

        for route in routes:
            name = route.get("name", "page")
            url = route.get("url", base_url)

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(int(route.get("wait_ms", 800)))
            except PlaywrightTimeoutError:
                pass

            inventory["pages"].append({
                "name": name,
                "url": page.url,
                "keywords": route.get("keywords", []),
                "elements": _collect_elements(page),
            })

        context.close()
        browser.close()

    write_text(save_to, json.dumps(inventory, indent=2))
    return inventory
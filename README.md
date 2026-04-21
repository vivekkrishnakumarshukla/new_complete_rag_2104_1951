# Enterprise RAG Playwright Generator - Consolidated Final Build

This repository consolidates the full progression of the solution requested across the chat into one runnable codebase.

## What this build includes

- Python CLI orchestration
- Framework indexing with token-safe scanning
- OpenAI / Azure OpenAI switchable provider config
- Authenticated DOM scanning with Playwright storage state
- Multi-page route scanning
- Live DOM inventory and locator resolution
- Reuse-first pageObject completion
- Missing method generation backed by live DOM locators
- Strict functional-step traceability into generated tests
- Codegen-assisted fallback launcher
- Codegen merge helper for converting recorded actions into pageObject methods
- Output coverage and unmapped-step reports

## Design rules

1. Reuse existing pageObjects/methods first
2. If reusable components are missing, derive real locators from live DOM
3. Create or patch pageObjects with those locators and methods
4. Generate Playwright JS tests that follow every functional step in order
5. Do not silently skip unmapped steps

## Setup

```bash
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install
cp .env.example .env
```

## SauceDemo quick start

Set in `.env`:
```text
DOM_USERNAME=standard_user
DOM_PASSWORD=secret_sauce
```

Save auth state:
```bash
python -m src.cli save-auth-state --base-url https://www.saucedemo.com/ --auth-config samples/config/auth_scan.json --state-file .playwright/auth.json
```

Build DOM inventory:
```bash
python -m src.cli scan-dom --base-url https://www.saucedemo.com/ --auth-config samples/config/auth_scan.json --page-routes samples/config/page_routes.json --state-file .playwright/auth.json --output-dir output/generated
```

Complete / patch pageObjects:
```bash
python -m src.cli complete-pageobjects samples/framework --testcase-file samples/FunctionalTestcases/testcases.txt --base-url https://www.saucedemo.com/ --auth-config samples/config/auth_scan.json --page-routes samples/config/page_routes.json --state-file .playwright/auth.json --output-dir output/generated
```

Generate Playwright JS tests:
```bash
python -m src.cli generate-tests samples/framework --testcase-file samples/FunctionalTestcases/testcases.txt --base-url https://www.saucedemo.com/ --output-dir output/generated
```

Run everything:
```bash
python -m src.cli generate-e2e samples/framework --testcase-file samples/FunctionalTestcases/testcases.txt --base-url https://www.saucedemo.com/ --auth-config samples/config/auth_scan.json --page-routes samples/config/page_routes.json --state-file .playwright/auth.json --index-dir .rag_index --output-dir output/generated
```

Assisted Playwright codegen fallback:
```bash
python -m src.cli assisted-codegen --base-url https://www.saucedemo.com/ --state-file .playwright/auth.json --output-file output/generated/manual_codegen.js
```
OR
'''bash
npx playwright codegen https://www.saucedemo.com/ --output output/generated/manual_codegen.js --load-storage .playwright/auth.jsonenv venv
'''

Merge recorded codegen into a pageObject:
```bash
python -m src.cli merge-codegen --codegen-file output/generated/manual_codegen.js --pageobject-file output/generated/patched_framework/pageObjects/InventoryPage.js --method-name recordedInventoryFlow
```

## Output folders

- `output/generated/dom_inventory.json`
- `output/generated/patched_framework/pageObjects/*.js`
- `output/generated/generated_tests/*.spec.js`
- `output/generated/step_trace_plan.json`
- `output/generated/unmapped_steps.json`
- `output/generated/coverage_report.json`

## Notes

- This build uses live DOM-backed selectors as the source of truth.
- LLM provider configuration is included as an extension point, but generation is intentionally deterministic and traceable by default.
- Playwright codegen is used as an assisted fallback path when live resolution and reuse are insufficient.

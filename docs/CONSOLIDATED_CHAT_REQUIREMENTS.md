# Consolidated requirements and upgrade history

This file summarizes the requirements gathered across the full conversation and folds them into one implementation target.

## Initial requirement
- Build a Python-based RAG system
- Generate Playwright automation scripts in JavaScript from functional testcases
- Understand an existing enterprise automation framework
- Reuse pageObjects, data, fixtures, utils, tests, reporting
- Generate missing locators and methods when reusable components do not exist
- Support OpenAI API for personal use and Azure OpenAI for official use

## First refinements
- Better code indexing and chunking
- Skip huge folders like node_modules, reports, test-results
- Use token-safe indexing and batching
- Keep framework indexing separate from generation

## PageObject-first upgrade
- Do not jump straight from testcase to script
- First complete incomplete pageObject classes
- Read NLP comments inside pageObjects
- Convert comments into executable methods
- Add missing locators and methods to the pageObjects before generating tests

## DOM-backed locator upgrade
- Do not guess locators from prompts only
- Fetch locators from live DOM
- Rank selectors with enterprise-safe preference
- Persist locators in pageObjects
- If not reusable, generate and add them to pageObjects

## Authentication and multi-page flow upgrade
- Support authenticated DOM scanning
- Save and reuse storage state
- Scan multiple routes/pages
- Build DOM inventory across the flow
- Map testcase steps to specific pageObject classes

## Traceability upgrade
- Every functional testcase step must appear in the generated test
- Do not silently skip steps
- Generate test.step(...) blocks in order
- Report unmapped steps explicitly

## Codegen-style upgrade
- Expect Playwright codegen-like locator quality
- Use reusable methods/functions and locators from pageObjects where available
- If reusable components do not exist, use live DOM / codegen-style generation and add that into pageObjects as well

## Final consolidated expectation
- Full end-to-end source code in one package
- Includes all upgrades from start to end
- Includes executable instructions
- Provides a practical foundation for enterprise hardening

---
name: dao-generator-sync
description: Update MyBatis Generator DAO configuration and regenerate DAO artifacts when database table changes affect the DAO layer. Use when Codex needs to review planned table or column changes, ask the user to confirm the field design, wait for the user to manually finish the database schema change, modify `generatorConfig.xml`, run `mvn mybatis-generator:generate`, and then verify that generated mapper methods are complete and that manually added methods were not lost.
---

# DAO Generator Sync

## Overview

Use this skill for DAO-layer regeneration workflows driven by database schema changes. The skill is intentionally semi-automatic: inspect the requested schema change, prepare the `generatorConfig.xml` update, require the user to confirm the field plan, wait for the user to manually complete the database table change, then execute regeneration and verify that mapper methods and custom DAO changes still match expectations.

## Guardrails

Follow these constraints every time:

1. Never run MyBatis Generator before the user confirms the proposed DAO mapping change.
2. Never assume the database table has already been changed. Require an explicit user confirmation that the manual schema change is complete before touching generator config or running Maven.
3. Never infer critical mapping details silently when they are ambiguous.
4. Treat `generatorConfig.xml` as source code, not as disposable generated output.
5. Prefer minimal edits: add or update only the target `<table>` block and avoid reformatting unrelated sections.
6. Before regeneration, capture the current mapper interface and mapper XML method list so post-generation comparison is possible.
7. After regeneration, verify not only the generated field mappings but also whether manual mapper methods or XML statements were removed or altered.
8. If the schema change implies handwritten mapper, XML, type handler, or service-layer adjustments, say so explicitly before generation.

## Required Inputs

Collect or derive these items before editing:

- Project root containing the Maven module.
- Path to `generatorConfig.xml`.
- Target database table name.
- Intended `domainObjectName`.
- Whether an `alias` is required.
- Primary key generation strategy such as `<generatedKey column="id" sqlStatement="MySql" identity="true"/>`.
- Any `columnOverride` entries.
- Any generator properties such as `excludedColumns` or `batchInsertMethod`.
- Expected mapper files affected by regeneration.
- Any known manual mapper methods or XML statements that must be preserved.

If any of these are unclear, inspect nearby table entries in `generatorConfig.xml` and ask the user to confirm the missing decisions before execution.

## Workflow

### 1. Review the intended schema change

Start from the user's planned field or table change, not from an assumption that the database is already updated.

Open `generatorConfig.xml` and locate:

- The active `<context>`.
- Existing `<table>` entries with similar naming patterns.
- Reusable conventions for aliasing, `domainObjectName`, `generatedKey`, and `columnOverride`.

If the file contains commented historical entries, use them as hints, not truth.

### 2. Build the proposed table block

Create the exact XML block to add or replace. Keep the proposal narrow and explicit.

Use `scripts/update_generator_config.py` when the change is a straightforward add or replace of one `<table>` block. The script can:

- Insert a new `<table>` entry before `</context>`.
- Replace an existing active `<table>` entry by `tableName`.
- Emit a preview diff payload before writing.

For unusual XML layouts or multi-table refactors, edit manually instead of forcing the script.

### 3. First confirmation: field design and generator plan

Before any database change, XML write, or Maven execution, show the user:

- The target file path.
- Whether this is an add or replace.
- The exact `<table>` block to be written.
- Any assumptions, especially aliasing, primary key strategy, overridden columns, and special Java type mappings.
- Expected generated outputs such as DO, Mapper, and XML files.
- Any mapper methods or XML statements at risk during regeneration.

Require an explicit user confirmation that the planned field mapping is correct.

### 4. Wait for manual database change

After the first confirmation, stop and instruct the user to manually apply the database table change.

Do not proceed until the user explicitly confirms that:

- The database schema change has been completed.
- The final table structure matches the approved field plan.
- It is safe to continue with generator configuration and code regeneration.

This is the second required confirmation gate.

### 5. Snapshot mapper methods before regeneration

Before changing files or running Maven, capture a baseline of existing mapper methods.

Use `scripts/compare_mapper_methods.py` in snapshot mode or inspect manually to record:

- Java mapper interface method signatures.
- Mapper XML statement ids for `select`, `insert`, `update`, `delete`, and reusable SQL fragments.

This baseline is required for post-generation verification.

### 6. Apply the configuration change

After both confirmations, update `generatorConfig.xml`.

Prefer the helper script for deterministic single-table edits:

```powershell
python scripts/update_generator_config.py --file <generatorConfig.xml> --table-name <table> --domain-object-name <name> [other flags] --mode preview
python scripts/update_generator_config.py --file <generatorConfig.xml> --table-name <table> --domain-object-name <name> [other flags] --mode apply
```

If the helper script cannot model the required change, patch the XML manually and keep unrelated formatting intact.

### 7. Run generator only after both approvals

From the correct Maven module root, run the generator command only after:

- the field plan is approved, and
- the user confirms the manual database change is complete.

Typical command:

```powershell
mvn mybatis-generator:generate
```

If the project uses a wrapper or profile, prefer the project-local convention.

### 8. Verify the result

After generation:

- Inspect the generated DO, Mapper interface, and Mapper XML files.
- Check that new or changed fields are mapped as intended.
- Compare pre-generation and post-generation mapper methods.
- Confirm expected generated methods exist.
- Identify missing mapper interface methods.
- Identify missing XML statement ids.
- Identify whether previously manual methods or custom XML statements were removed or overwritten.
- Report any overwritten custom code risk.
- Summarize the files changed by generation.

Use `scripts/compare_mapper_methods.py` to compare the before and after method inventory when the affected mapper paths are known.

If generation fails, capture the relevant Maven error and explain whether the cause is configuration, schema mismatch, or environment.

## Decision Rules

Use the helper script when all of the following are true:

- Only one `<table>` block needs to change.
- The target file is standard MyBatis Generator XML.
- Required fields can be expressed through script arguments.

Edit manually when any of the following are true:

- Multiple related tables must be updated together.
- The target block contains custom nested elements not supported by the script.
- The file structure is unusual enough that preserving layout matters more than automation.

## Communication Pattern

When preparing the first confirmation, use a compact structure like this:

```text
Planned change
- File: <path>
- Action: add|replace table config
- Table: <table_name>
- Domain object: <domain_object_name>
- Assumptions: <...>
- Risk to custom mapper methods: <...>

Proposed table block
<table ...>
  ...
</table>

Pending confirmation
Reply to confirm the field design. After that, manually update the database table and tell me when the DB change is complete.
```

When requesting the second confirmation, use a compact structure like this:

```text
Pending database confirmation
- Approved field design: yes
- Manual DB change required: yes

Reply after the database table has been updated and verified. I will only then modify generatorConfig.xml and run MyBatis Generator.
```

## References

Read [references/workflow.md](references/workflow.md) when you need the full workflow rationale and failure cases.

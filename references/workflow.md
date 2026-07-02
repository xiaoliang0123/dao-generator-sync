# DAO Generator Sync Workflow Reference

## Purpose

This skill exists to reduce repetitive DAO regeneration work while keeping humans in the approval loop for risky mapping changes.

## Core process

The workflow has two required confirmation gates:

1. Confirm the intended field and mapper design.
2. Wait for the user to manually complete the database schema change and confirm it is done.

Only after both gates may Codex edit `generatorConfig.xml` and run MyBatis Generator.

## Why the skill is reasonable

- `generatorConfig.xml` changes are structured and repetitive.
- MyBatis Generator execution is deterministic once configuration is correct.
- Existing table entries provide local conventions that Codex can mirror.
- Requiring confirmation before execution prevents silent propagation of a wrong mapping.
- Requiring the user to complete the DB change first prevents generator runs against stale schema.

## Known limitations

- Database DDL alone may not reveal the intended `domainObjectName`, alias, or custom Java type mapping.
- Generator output may overwrite files that contain manual edits.
- Some changes require more than generator updates, such as custom SQL, result maps, handlers, indexes, or service code.
- Maven execution may depend on local profiles, database connectivity, or module-specific working directories.
- Comparing mapper methods can show method or statement loss, but it cannot prove semantic correctness of SQL.

## Recommended confirmation checklist

Confirm these items with the user before execution:

- Correct table name.
- Correct DO class name.
- Whether alias is needed and what it should be.
- Whether `id` is auto-increment.
- Whether `is_delete` or similar columns need a fixed `columnOverride`.
- Whether any JSON, enum, or custom handler fields need explicit overrides.
- Whether existing generated files may contain manual changes that should be backed up or reviewed.
- Whether the user has already completed the manual database table change.

## Suggested prompts to the user

Use prompts like:

- "I found the target generator file and prepared the new `<table>` block. Please confirm the field design, DO name, and key strategy first."
- "After you manually finish the database table change, tell me the DB update is complete. I will only then modify `generatorConfig.xml` and run generation."
- "Generation may overwrite DAO artifacts for this table. Please confirm I should proceed after your DB change is complete."

## Post-generation review checklist

Always inspect these items after generation:

- Whether the expected new fields appear in the DO and result mappings.
- Whether the mapper interface still contains manual methods that existed before generation.
- Whether the mapper XML still contains custom `select`, `update`, `delete`, `insert`, `resultMap`, or `sql` fragments.
- Whether any expected generated CRUD methods are missing.
- Whether any removed methods were intentional or accidental.

## Failure handling

If XML update fails:

- Stop and show the exact parsing or replacement issue.
- Avoid partial writes when possible.

If Maven generation fails:

- Capture the failing module and command.
- Quote only the relevant error lines.
- Distinguish configuration problems from environment problems.

If mapper comparison shows missing methods or XML statements:

- Stop and report the missing items explicitly.
- Separate likely generated methods from likely manual custom methods.
- Ask the user whether to restore or re-add the missing manual methods.

## Script notes

- `../scripts/update_generator_config.py` is intended for simple add or replace cases. It is not a general XML refactoring engine.
- `../scripts/compare_mapper_methods.py` snapshots and compares mapper interface methods and mapper XML ids before and after generation.

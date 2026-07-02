# dao-generator-sync

A Codex / Claude Code skill for safely updating MyBatis Generator DAO configuration after database schema changes.

This skill is designed for teams that use `generatorConfig.xml` plus `mvn mybatis-generator:generate`, but do not want fully automatic regeneration without human checkpoints.

## What it does

The skill helps an agent:

- review the planned database field or table change
- prepare the `<table>` block to add or update in `generatorConfig.xml`
- ask the user to confirm the field design first
- wait for the user to manually finish the database schema change
- update `generatorConfig.xml`
- run MyBatis Generator
- verify the generated DAO result
- compare mapper interface methods and mapper XML statements before and after regeneration
- detect whether custom mapper methods or XML statements may have been removed

## Why this skill exists

Blindly regenerating DAO artifacts after a schema change is risky.

Typical failure modes include:

- wrong `domainObjectName`
- wrong alias or key strategy
- missing `columnOverride` rules
- generation against an outdated database schema
- loss of handwritten mapper methods
- loss of handwritten mapper XML statements

This skill enforces a safer workflow with explicit approval gates.

## Core workflow

The skill uses two mandatory confirmation gates.

### Gate 1: confirm the field plan

Before touching the generator config or running Maven, the agent must show:

- target `generatorConfig.xml`
- proposed `<table>` block
- assumptions about alias, key strategy, and overrides
- expected generated files
- risk to existing mapper methods or XML

The user must confirm the planned change is correct.

### Gate 2: confirm the database change is already done

After Gate 1, the user must manually update the database table.

Only after the user explicitly confirms that the DB schema change is finished may the agent:

- modify `generatorConfig.xml`
- run `mvn mybatis-generator:generate`

## Post-generation verification

After generation, the skill checks:

- whether new or changed fields appear in generated artifacts
- whether expected mapper methods exist
- whether previous mapper interface methods disappeared
- whether previous XML `select`, `insert`, `update`, `delete`, `sql`, or `resultMap` items disappeared
- whether manual custom methods may have been overwritten

## Included files

- `SKILL.md`: main skill instructions
- `agents/openai.yaml`: UI metadata for Codex skill discovery
- `references/workflow.md`: workflow rationale and review checklist
- `scripts/update_generator_config.py`: preview or apply a single `<table>` block change while preserving surrounding XML text
- `scripts/compare_mapper_methods.py`: snapshot and compare mapper methods / XML ids before and after generation

## Installation

### Codex

Copy this folder into your Codex skills directory:

```text
$CODEX_HOME/skills/dao-generator-sync
```

On Windows in this environment, that looked like:

```text
C:\Users\<user>\.config\ept\codex\skills\dao-generator-sync
```

### Claude Code

Copy this folder into your Claude Code skills directory:

```text
~/.claude/skills/dao-generator-sync
```

On Windows in this environment, that looked like:

```text
C:\Users\<user>\.claude\skills\dao-generator-sync
```

After installation, restart the client so the skill is reloaded.

## Typical usage

Example intent:

```text
Use $dao-generator-sync to update DAO generation config for a table change.
```

Expected behavior:

1. inspect existing `generatorConfig.xml`
2. prepare the proposed `<table>` block
3. ask for field-design confirmation
4. wait for the user to manually change the DB schema
5. ask for DB-complete confirmation
6. snapshot mapper methods
7. update generator config
8. run MyBatis Generator
9. compare before/after mapper methods and XML items
10. report missing generated or custom methods

## Script examples

### Preview a generator config update

```powershell
python scripts/update_generator_config.py \
  --file path\to\generatorConfig.xml \
  --table-name config_info \
  --domain-object-name ConfigInfoDO \
  --alias ci \
  --generated-key-column id \
  --generated-key-identity true \
  --column-override is_delete:isDelete:TINYINT:java.lang.Integer \
  --mode preview
```

### Apply a generator config update

```powershell
python scripts/update_generator_config.py \
  --file path\to\generatorConfig.xml \
  --table-name config_info \
  --domain-object-name ConfigInfoDO \
  --alias ci \
  --generated-key-column id \
  --generated-key-identity true \
  --column-override is_delete:isDelete:TINYINT:java.lang.Integer \
  --mode apply
```

### Snapshot mapper methods before generation

```powershell
python scripts/compare_mapper_methods.py snapshot \
  --java-mapper path\to\ConfigInfoMapper.java \
  --xml-mapper path\to\ConfigInfoMapper.xml \
  --output before.json
```

### Compare before and after snapshots

```powershell
python scripts/compare_mapper_methods.py compare \
  --before before.json \
  --after after.json
```

## Limits

This skill is intentionally conservative.

It does not try to guarantee:

- semantic correctness of SQL
- correctness of every business-side mapper customization
- safety of multi-table refactors through one generic script

For unusual XML structures or multi-table coordinated changes, manual review is still required.

## Repository purpose

This repository contains the shareable skill artifact itself. It is not a general-purpose MyBatis framework or code generator plugin.

#!/usr/bin/env python3
import argparse
import difflib
import re
import sys
from pathlib import Path


def build_table_block(args):
    indent = "        "
    lines = []
    attrs = [f'tableName="{args.table_name}"']
    if args.alias:
        attrs.append(f'alias="{args.alias}"')
    attrs.append(f'domainObjectName="{args.domain_object_name}"')
    lines.append(f'{indent}<table ' + " ".join(attrs) + '>')

    if args.excluded_columns:
        lines.append(f'{indent}    <property name="excludedColumns" value="{args.excluded_columns}"/>')
    if args.batch_insert_method:
        lines.append(f'{indent}    <property name="batchInsertMethod" value="{args.batch_insert_method}"/>')
    if args.generated_key_column:
        generated_key = f'{indent}    <generatedKey column="{args.generated_key_column}" sqlStatement="{args.generated_key_sql}"'
        if args.generated_key_identity is not None:
            generated_key += f' identity="{args.generated_key_identity}"'
        generated_key += '/>'
        lines.append(generated_key)

    for override in args.column_override:
        parts = override.split(":")
        if len(parts) < 3:
            raise ValueError(f"Invalid --column-override: {override}")
        attrs = [
            f'column="{parts[0]}"',
            f'property="{parts[1]}"',
            f'jdbcType="{parts[2]}"',
        ]
        if len(parts) >= 4 and parts[3]:
            attrs.append(f'javaType="{parts[3]}"')
        if len(parts) >= 5 and parts[4]:
            attrs.append(f'typeHandler="{parts[4]}"')
        lines.append(f'{indent}    <columnOverride ' + " ".join(attrs) + '/>')

    lines.append(f'{indent}</table>')
    return "\n".join(lines)


def find_active_table_block(text, table_name):
    pattern = re.compile(r'^(?P<indent>[ \t]*)<table\b(?=[^>]*\btableName="' + re.escape(table_name) + r'"\b)[^>]*>.*?^[ \t]*</table>[ \t]*\r?\n?', re.MULTILINE | re.DOTALL)
    return pattern.search(text)


def insert_before_context_end(text, block):
    match = re.search(r'^[ \t]*</context>[ \t]*$', text, re.MULTILINE)
    if not match:
        raise ValueError("No </context> closing tag found")

    insert_at = match.start()
    prefix = text[:insert_at]
    suffix = text[insert_at:]

    newline = "\r\n" if "\r\n" in text else "\n"
    if not prefix.endswith(("\n", "\r")):
        prefix += newline
    if not prefix.endswith(newline * 2):
        prefix += newline

    return prefix + block + newline + suffix


def main():
    parser = argparse.ArgumentParser(description="Preview or apply a single-table update in generatorConfig.xml while preserving surrounding text")
    parser.add_argument("--file", required=True)
    parser.add_argument("--table-name", required=True)
    parser.add_argument("--domain-object-name", required=True)
    parser.add_argument("--alias")
    parser.add_argument("--excluded-columns")
    parser.add_argument("--batch-insert-method")
    parser.add_argument("--generated-key-column")
    parser.add_argument("--generated-key-sql", default="MySql")
    parser.add_argument("--generated-key-identity", choices=["true", "false"])
    parser.add_argument("--column-override", action="append", default=[], help="column:property:jdbcType[:javaType[:typeHandler]]")
    parser.add_argument("--mode", choices=["preview", "apply"], default="preview")
    args = parser.parse_args()

    path = Path(args.file)
    original = path.read_text(encoding="utf-8")
    new_block = build_table_block(args)

    existing = find_active_table_block(original, args.table_name)
    if existing:
        updated = original[:existing.start()] + new_block + ("\r\n" if "\r\n" in original else "\n") + original[existing.end():]
        action = "replace"
    else:
        updated = insert_before_context_end(original, new_block)
        action = "add"

    diff = "\n".join(
        difflib.unified_diff(
            original.splitlines(),
            updated.splitlines(),
            fromfile=str(path),
            tofile=str(path),
            lineterm="",
        )
    )

    sys.stdout.write(f"Action: {action}\n")
    sys.stdout.write(f"Table: {args.table_name}\n")
    sys.stdout.write("Proposed block:\n")
    sys.stdout.write(new_block + "\n")
    sys.stdout.write("Diff:\n")
    sys.stdout.write(diff + "\n")

    if args.mode == "apply":
        path.write_text(updated, encoding="utf-8")
        sys.stdout.write("Applied changes.\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET


JAVA_METHOD_PATTERN = re.compile(
    r'^[ \t]*(?:public[ \t]+)?(?:default[ \t]+)?(?:static[ \t]+)?(?:<[^{;]+>[ \t]+)?[\w<>,\[\]? .]+[ \t]+(?P<name>\w+)[ \t]*\((?P<params>[^)]*)\)[ \t]*;',
    re.MULTILINE,
)

XML_NAMESPACE = ""


def parse_java_methods(path: Path):
    text = path.read_text(encoding="utf-8")
    methods = []
    for match in JAVA_METHOD_PATTERN.finditer(text):
        name = match.group("name")
        params = " ".join(match.group("params").split())
        methods.append({"name": name, "params": params, "signature": f"{name}({params})"})
    return methods


def parse_xml_ids(path: Path):
    tree = ET.parse(path)
    root = tree.getroot()
    items = []
    for elem in root.iter():
        tag = elem.tag.split('}', 1)[-1]
        if tag in {"select", "insert", "update", "delete", "sql", "resultMap"}:
            elem_id = elem.get("id") or elem.get("type") or ""
            items.append({"tag": tag, "id": elem_id})
    return items


def snapshot(java_mapper: Path, xml_mapper: Path):
    return {
        "java_mapper": str(java_mapper),
        "xml_mapper": str(xml_mapper),
        "java_methods": parse_java_methods(java_mapper) if java_mapper.exists() else [],
        "xml_items": parse_xml_ids(xml_mapper) if xml_mapper.exists() else [],
    }


def compare(before_data, after_data):
    before_java = {item["signature"] for item in before_data.get("java_methods", [])}
    after_java = {item["signature"] for item in after_data.get("java_methods", [])}
    before_xml = {(item["tag"], item["id"]) for item in before_data.get("xml_items", [])}
    after_xml = {(item["tag"], item["id"]) for item in after_data.get("xml_items", [])}

    return {
        "missing_java_methods": sorted(before_java - after_java),
        "new_java_methods": sorted(after_java - before_java),
        "missing_xml_items": sorted([f"{tag}:{item_id}" for tag, item_id in before_xml - after_xml]),
        "new_xml_items": sorted([f"{tag}:{item_id}" for tag, item_id in after_xml - before_xml]),
    }


def main():
    parser = argparse.ArgumentParser(description="Snapshot or compare MyBatis mapper methods before and after generator runs")
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot_parser = subparsers.add_parser("snapshot")
    snapshot_parser.add_argument("--java-mapper", required=True)
    snapshot_parser.add_argument("--xml-mapper", required=True)
    snapshot_parser.add_argument("--output", required=True)

    compare_parser = subparsers.add_parser("compare")
    compare_parser.add_argument("--before", required=True)
    compare_parser.add_argument("--after", required=True)

    args = parser.parse_args()

    if args.command == "snapshot":
        data = snapshot(Path(args.java_mapper), Path(args.xml_mapper))
        Path(args.output).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Snapshot written to {args.output}")
        return

    before_data = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after_data = json.loads(Path(args.after).read_text(encoding="utf-8"))
    result = compare(before_data, after_data)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

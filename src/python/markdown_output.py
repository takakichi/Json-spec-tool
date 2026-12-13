import re

from json_io import json_text, pointer
from schema_ops import FORMATS, walk_schema


CONSTRAINTS = {
    "minLength": ("文字列", "最小{}文字"),
    "maxLength": ("文字列", "最大{}文字"),
    "minimum": ("数値", "{}以上"),
    "maximum": ("数値", "{}以下"),
    "exclusiveMinimum": ("数値", "{}より大きい"),
    "exclusiveMaximum": ("数値", "{}未満"),
    "pattern": ("文字列", "パターン {}"),
    "minItems": ("配列", "最小{}要素"),
    "maxItems": ("配列", "最大{}要素"),
}
SUPPORTED = frozenset(CONSTRAINTS) | {
    "$schema", "$id", "$comment", "type", "properties", "items", "required",
    "description", "title", "enum", "format", "additionalProperties",
}
SIMPLE_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
MARKUP = str.maketrans({char: f"&#{ord(char)};" for char in "&<>|\\`*_~[]:#@"})
ARRAY_PATH_MARKUP = {key: value for key, value in MARKUP.items() if chr(key) not in "[]"}
EMPTY = "—"


def markdown_issues(schema):
    for path, node in walk_schema(schema):
        if isinstance(node, bool):
            continue
        for keyword, value in node.items():
            location = pointer((*path, keyword))
            if keyword not in SUPPORTED:
                yield f"Schema {location}: {json_text(keyword)} のMarkdown変換は対象外です"
            elif keyword == "items" and isinstance(value, list):
                yield f"Schema {location}: タプル配列のMarkdown変換は対象外です"
            elif keyword == "additionalProperties" and not isinstance(value, bool):
                yield f"Schema {location}: Schema形式の additionalProperties はMarkdown変換の対象外です"
        missing = set(node.get("required", ())) - node.get("properties", {}).keys()
        for name in sorted(missing):
            yield f"Schema {pointer((*path, 'required'))}: 必須キー {json_text(name)} が properties に未宣言です"


def _normalize(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _escape(text, table=MARKUP):
    escaped = _normalize(text).translate(table)
    return re.sub(r"(?i:\bwww)\.", lambda match: match.group()[:-1] + "&#46;", escaped).replace("\n", "<br>")


def _property_path(parent, name):
    prefix = "" if parent == "$" else parent
    if SIMPLE_NAME.fullmatch(name):
        return f"{prefix}.{name}" if prefix else name
    return f"{prefix}[{json_text(name)}]"


def _constraints(schema):
    constraints = [
        f"{applies_to} {label.format(json_text(schema[keyword]))}"
        for keyword, (applies_to, label) in CONSTRAINTS.items() if keyword in schema
    ]
    if "enum" in schema:
        constraints.append(f"列挙値 {json_text(schema['enum'])}")
    if "format" in schema:
        value = schema["format"]
        label = "文字列 format " + json_text(value)
        constraints.append(label if value in FORMATS else f"{label}（未検証）")
    types = schema.get("type")
    type_set = {types} if isinstance(types, str) else set(types or ())
    if "object" in type_set or {"properties", "required", "additionalProperties"} & schema.keys():
        allowed = schema.get("additionalProperties", True)
        label = "オブジェクト 未定義項目を" + ("許容" if allowed else "禁止")
        constraints.append(label if "additionalProperties" in schema else f"{label}（既定）")
    if "array" in type_set and "items" not in schema:
        constraints.append("配列の要素型は指定なし")
    return "、".join(constraints) or EMPTY


def _rows(schema, validator, path="$", required=EMPTY):
    nullable = "○" if validator.evolve(schema=schema).is_valid(None) else "×"
    if isinstance(schema, bool):
        yield path, "無制約" if schema else "許容値なし", required, nullable, EMPTY, EMPTY
        return
    type_label = schema.get("type", "指定なし")
    if isinstance(type_label, list):
        type_label = " / ".join(type_label)
    description = [schema.get("description", "")]
    if path != "$":
        description.insert(0, schema.get("title", ""))
    yield path, type_label, required, nullable, "\n".join(filter(None, description)) or EMPTY, _constraints(schema)
    for name, child in schema.get("properties", {}).items():
        local_required = "○" if name in schema.get("required", ()) else "×"
        yield from _rows(child, validator, _property_path(path, name), local_required)
    if "items" in schema:
        yield from _rows(schema["items"], validator, f"{path}[]")


def render_markdown(schema, validator, samples):
    title = schema.get("title", "") if isinstance(schema, dict) else ""
    lines = [
        "# " + (_escape(title).replace("<br>", " ").strip() or "項目定義"),
        "",
        "| 項目パス | 型 | 必須 | NULL許容 | 説明 | 制約 |",
        "|---|---|---|---|---|---|",
    ]
    for path, *cells in _rows(schema, validator):
        # Quoted property names may contain Markdown link syntax. Plain array paths are safe.
        path_markup = MARKUP if '"' in path else ARRAY_PATH_MARKUP
        lines.append("| " + " | ".join([_escape(path, path_markup), *map(_escape, cells)]) + " |")
    for index, sample in enumerate(samples, start=1):
        text = _normalize(sample.text)
        backtick = chr(96)
        longest = max((len(match.group()) for match in re.finditer(backtick + "+", text)), default=0)
        fence = backtick * max(3, longest + 1)
        heading = "## サンプル" if len(samples) == 1 else f"## サンプル {index}"
        lines.extend(["", heading, "", f"{fence}json"])
        lines.append(text.removesuffix("\n"))
        lines.append(fence)
    return "\n".join(lines) + "\n"

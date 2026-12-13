import re

from jsonschema import Draft7Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from referencing import Registry

from json_io import Document, ToolError, json_text, pointer


DRAFT_07 = "http://json-schema.org/draft-07/schema#"
FORMATS = frozenset({"date", "date-time"})
SCHEMA_MAPS = ("properties", "patternProperties", "definitions", "dependencies")
SCHEMA_VALUES = (
    "additionalProperties", "additionalItems", "propertyNames", "contains",
    "not", "if", "then", "else",
)
SCHEMA_SEQUENCES = ("allOf", "anyOf", "oneOf")


def walk_schema(schema, path=()):
    yield path, schema
    if isinstance(schema, bool):
        return
    for keyword, value in schema.items():
        child_path = (*path, keyword)
        if keyword in SCHEMA_MAPS:
            for name, child in value.items():
                if isinstance(child, (dict, bool)):
                    yield from walk_schema(child, (*child_path, name))
        elif keyword in SCHEMA_SEQUENCES or (keyword == "items" and isinstance(value, list)):
            for index, child in enumerate(value):
                yield from walk_schema(child, (*child_path, index))
        elif keyword in SCHEMA_VALUES or keyword == "items":
            yield from walk_schema(value, child_path)


def _format_checker():
    registered = Draft7Validator.FORMAT_CHECKER.checkers
    missing = FORMATS - registered.keys()
    if missing:
        raise ToolError(f"format検証器が未導入です: {', '.join(sorted(missing))}")
    checker = FormatChecker(formats=())
    date, date_errors = registered["date"]
    checker.checks("date", raises=date_errors)(date)
    date_time, date_time_errors = registered["date-time"]

    @checker.checks("date-time", raises=date_time_errors)
    def check_date_time(value):
        return not (isinstance(value, str) and value.endswith("\n")) and date_time(value)

    return checker


def check_schema(document, warn):
    schema = document.value
    try:
        Draft7Validator.check_schema(schema)
    except SchemaError as exc:
        location = pointer(exc.absolute_path)
        raise ToolError(f"{document.path}: Schema {location}: {exc.message}", 1) from exc

    if isinstance(schema, dict) and "$schema" in schema:
        dialect = schema["$schema"].removesuffix("#")
        if dialect not in {DRAFT_07[:-1], "https://json-schema.org/draft-07/schema"}:
            raise ToolError(f'{document.path}: Schema "/$schema": Draft-07以外の方言は対象外です')

    for path, node in walk_schema(schema):
        if isinstance(node, bool):
            continue
        if "$ref" in node:
            raise ToolError(f"{document.path}: Schema {pointer((*path, '$ref'))}: $ref は利用できません")
        if path and "$schema" in node:
            raise ToolError(f"{document.path}: Schema {pointer((*path, '$schema'))}: 子Schemaの方言指定は対象外です")
        expressions = [
            ((*path, "patternProperties", expression), expression)
            for expression in node.get("patternProperties", {})
        ]
        if "pattern" in node:
            expressions.append(((*path, "pattern"), node["pattern"]))
        for location, expression in expressions:
            try:
                re.compile(expression)
            except (re.error, OverflowError) as exc:
                raise ToolError(
                    f"{document.path}: Schema {pointer(location)}: 無効な正規表現 ({exc})", 1,
                ) from exc
        if "format" in node and node["format"] not in FORMATS:
            warn(f"{document.path}: Schema {pointer((*path, 'format'))}: "
                 f"{json_text(node['format'])} は未検証のformatです")
    return Draft7Validator(schema, format_checker=_format_checker(), registry=Registry())


def _validation_reason(error):
    keyword = error.validator
    value = error.validator_value
    if keyword in {"required", "additionalProperties", "dependencies"}:
        return error.message
    if keyword == "type":
        return f"型が {json_text(value)} に適合しません"
    if keyword == "enum":
        return "列挙値に含まれません"
    if keyword in {
        "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum",
        "exclusiveMaximum", "minItems", "maxItems", "format", "pattern", "multipleOf",
    }:
        return f"{keyword} ({json_text(value)}) に適合しません"
    if keyword is None:
        return "許容されない値です"
    return f"{keyword} の制約に適合しません"


def validate_document(document, validator):
    failures = sorted({
        (pointer(error.absolute_path), pointer(error.absolute_schema_path), _validation_reason(error))
        for error in validator.iter_errors(document.value)
    })
    if failures:
        raise ToolError("\n".join(
            f"{document.path}: JSON {instance_path} / Schema {schema_path}: {reason}"
            for instance_path, schema_path, reason in failures
        ), 1)


def infer_schema(documents, output_path, warn):
    from genson import SchemaBuilder

    builder = SchemaBuilder(schema_uri=DRAFT_07)
    for document in documents:
        builder.add_object(document.value)
    schema = builder.to_schema()
    try:
        validator = check_schema(Document(output_path, "", schema), warn)
        for document in documents:
            validate_document(document, validator)
    except ToolError as exc:
        raise ToolError(f"推論したSchemaの自己検証に失敗しました\n{exc}") from exc

    warn(f"{output_path}: サンプルから生成した仕様案です。使用前に確認・補完してください")
    for path, node in walk_schema(schema):
        if isinstance(node, bool):
            continue
        location = f"{output_path}: Schema {pointer(path)}"
        types = node.get("type")
        if types == "null":
            warn(f"{location}: null のみが観測され、他の型は推論できません")
        if isinstance(types, list) or any(keyword in node for keyword in SCHEMA_SEQUENCES):
            warn(f"{location}: 複数の型または構造が観測されました")
        if types == "array" or (isinstance(types, list) and "array" in types):
            if node.get("items") in (None, {}):
                warn(f"{location}: 配列の要素型は未確定です")
        if node.get("required"):
            warn(f"{location}: 必須候補 {json_text(node['required'])} を確認してください")
    return schema

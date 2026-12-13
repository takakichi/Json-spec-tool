import html
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "src" / "python" / "json_spec.py"
SAMPLES = ROOT / "samples"


class JsonSpecTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)

    def put(self, name, value):
        path = self.work / name
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path

    def run_cli(self, *arguments, code=0, no_network=False):
        entry = [CLI]
        if no_network:
            entry = ["-c", """
import pathlib
import runpy
import sys

def block_network(event, args):
    if event.startswith("socket."):
        raise AssertionError("Unexpected network operation: " + event)

sys.addaudithook(block_network)
sys.argv.pop(0)
sys.path.insert(0, str(pathlib.Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
""", CLI]
        completed = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", *entry, *arguments],
            cwd=self.work, capture_output=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(completed.returncode, code, completed.stderr)
        self.assertNotIn("Traceback (most recent call last)", completed.stderr)
        return completed

    def test_at01_all_root_types_and_sample(self):
        for value in [{"日本語": [{"絵文字": "😀", "n": 1}]}, [], "2026-02-08", 1, 0.1, False, None]:
            with self.subTest(value=value):
                result = self.run_cli("check", self.put("sample.json", value))
                self.assertEqual((result.stdout, result.stderr), ("", ""))

    def test_at02_invalid_json_encodings_and_duplicate_keys(self):
        invalid = self.work / "invalid.json"
        cases = [
            (b'{"a":1 "b":2}', "行 1、列 8"), (b"[1", "行 1、列"),
            (b"/* comment */ []", "行 1、列"), (b"[1,]", "行 1、列"),
            (b"true 1", "行 1、列"), (b"", "行 1、列"),
            (b"NaN", "NaN"), (b"Infinity", "Infinity"), (b"-Infinity", "-Infinity"),
            (br'{"a":{"x":1,"\u0078":2}}', '重複キー "x"'),
            (b"\xef\xbb\xbf{}", "UTF-8 BOM"), (b'["\xff"]', "バイト位置 3"),
            (br'"\uD800"', "孤立サロゲート"), (br'{"\uDC00":1}', "孤立サロゲート"),
        ]
        for content, diagnostic in cases:
            with self.subTest(content=content):
                invalid.write_bytes(content)
                self.assertIn(diagnostic, self.run_cli("check", invalid, code=1).stderr)
                self.assertEqual(invalid.read_bytes(), content)

    def test_at03_generate_single_and_merge_optional_properties(self):
        generated = self.work / "generated.json"
        self.run_cli("generate", SAMPLES / "sample.json", "-o", generated)
        self.run_cli("validate", SAMPLES / "sample.json", generated)
        first = self.put("first.json", {"common": {"key": 1}, "optional": "str"})
        second = self.put("second.json", {"common": {"key": "str"}, "other": True})
        self.run_cli("generate", first, second, "-o", generated, "--overwrite")
        schema = json.loads(generated.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "http://json-schema.org/draft-07/schema#")
        self.assertEqual(schema["required"], ["common"])
        self.assertEqual(set(schema["properties"]["common"]["properties"]["key"]["type"]), {"integer", "string"})
        self.assertNotIn("enum", schema["properties"]["optional"])
        self.run_cli("check-schema", generated)
        for sample in [first, second]:
            self.run_cli("validate", sample, generated)

    def test_at04_invalid_schema_dialect_and_boolean_schemas(self):
        for schema, code, diagnostic in [
            ({"type": 2}, 1, '"/type"'),
            ({"required": "a"}, 1, '"/required"'),
            ({"pattern": "["}, 1, '"/pattern"'),
            ({"patternProperties": {"[": {}}}, 1, '"/patternProperties"'),
            ({"$schema": "https://json-schema.org/draft/2020-12/schema"}, 2, '"/$schema"'),
            ({"properties": {"x": {"$schema": "http://json-schema.org/draft-07/schema#"}}}, 2, '"/properties/x/$schema"'),
            ({"$schema": "https://json-schema.org/draft-07/schema"}, 0, ""),
            ({"type": "object"}, 0, ""), (True, 0, ""), (False, 0, ""),
        ]:
            with self.subTest(schema=schema):
                result = self.run_cli("check-schema", self.put("schema.json", schema), code=code)
                self.assertIn(diagnostic, result.stderr)

    def test_at05_constraints_and_supported_formats(self):
        schema = self.put("schema.json", {
            "type": "object", "required": ["v"], "additionalProperties": False,
            "properties": {
                "v": {"type": "string", "minLength": 1, "maxLength": 2, "pattern": "^[a-z]+$", "enum": ["a", "bb"]},
                "n": {"type": ["number", "null"], "minimum": 1, "exclusiveMaximum": 2},
                "date": {"format": "date"}, "date/time~": {"format": "date-time"},
                "items": {"type": "array", "maxItems": 1, "items": {"oneOf": [{"type": "boolean"}, {"type": "null"}]}},
                "unknown": {"format": "company-id"},
            },
        })
        valid = self.put("valid.json", {"v": "bb", "n": 1, "date": "2024-02-29", "date/time~": "2024-02-29T00:00:00+09:00", "items": [None]})
        self.assertIn('"/properties/unknown/format"', self.run_cli("validate", valid, schema).stderr)
        invalid = self.put("invalid.json", {
            "v": "LONG", "n": 2, "date": "2025-02-29", "date/time~": "2024-02-29T00:00:00", "items": [3, 4], "extra": 0,
        })
        stderr = self.run_cli("validate", invalid, schema, code=1).stderr
        for token in ("enum", "pattern", "maxLength", "exclusiveMaximum", "maxItems", "oneOf", '"/date~1time~0"', "'extra'"):
            self.assertIn(token, stderr)
        for timestamp in ["2016-12-31T23:59:60Z", "2024-01-01T00:00:00Z\n"]:
            with self.subTest(timestamp=timestamp):
                invalid = self.put("invalid.json", {"v": "a", "date/time~": timestamp})
                self.assertIn("date-time", self.run_cli("validate", invalid, schema, code=1).stderr)
        missing = self.put("missing.json", {"n": "string"})
        self.assertIn("'v' is a required property", self.run_cli("validate", missing, schema, code=1).stderr)

    def test_at06_markdown_escapes_cells_and_validates_samples(self):
        schema = self.put("schema.json", {
            "title": "項目 #", "type": "object",
            "properties": {"parent": {
                "type": "object", "required": ["a.b | x", "neverNull"],
                "properties": {
                    "a.b | x": {"type": ["string", "null"], "description": "a|b\n<b> ` \\", "title": "子"},
                    "neverNull": {"type": ["string", "null"], "enum": ["ok"]}, "": {}, "123": True,
                },
            }},
        })
        first = self.put("first.json", {"parent": {"neverNull": "ok", "a.b | x": "``` |"}})
        second = self.put("second.json", {})
        output = self.work / "spec.md"
        self.run_cli("markdown", schema, "--sample", first, "--sample", second, "-o", output)
        contents = output.read_text(encoding="utf-8")
        self.assertTrue(contents.startswith("# 項目 &#35;"))
        self.assertIn("| parent | object | × | × |", contents)
        self.assertIn('parent["a.b | x"] | string / null | ○ | ○ | 子<br>a|b<br><b> ` \\', html.unescape(contents))
        self.assertIn("| parent.neverNull | string / null | ○ | × |", contents)
        self.assertIn('parent["123"] | 無制約 | × | ○', html.unescape(contents))
        self.assertIn('parent[""] | 指定なし | × | ○', html.unescape(contents))
        self.assertIn("````json\n" + first.read_text(encoding="utf-8") + "\n````", contents)
        self.assertLess(contents.index("## サンプル 1"), contents.index("## サンプル 2"))
        invalid = self.put("invalid.json", {"parent": {"a.b | x": None, "neverNull": None}})
        old = output.read_bytes()
        self.run_cli("markdown", schema, "--sample", second, "--sample", invalid, "-o", output, "--overwrite", code=1)
        self.assertEqual(output.read_bytes(), old)

    def test_at07_markdown_rejects_unrepresentable_schema(self):
        output = self.work / "spec.md"
        output.write_bytes(b"previous")
        for definition, token in [
            ({"anyOf": [{}]}, "/anyOf"), ({"if": {}, "then": {}}, "/if"),
            ({"items": [{}]}, "/items"), ({"additionalProperties": {}}, "/additionalProperties"),
            ({"required": ["undeclared"]}, "/required"), ({"unexpected": 0}, "/unexpected"),
        ]:
            with self.subTest(definition=definition):
                schema = self.put("schema.json", {"properties": {"child": definition}})
                self.run_cli("check-schema", schema)
                diagnostics = self.run_cli("markdown", schema, "-o", output, "--overwrite", code=2).stderr
                self.assertIn("/properties/child" + token, diagnostics)
                self.assertIn("警告", diagnostics)
                self.assertEqual(output.read_bytes(), b"previous")

    def test_at08_inference_limits_and_array_root(self):
        for value, diagnostic in [
            ([], "配列の要素型は未確定"), (None, "null のみ"), ([1, "str"], "複数の型"),
            ([{"x": 1}], "必須候補"), (True, "仕様案"),
        ]:
            with self.subTest(value=value):
                sample = self.put("sample.json", value)
                schema = self.work / "inferred.json"
                result = self.run_cli("generate", sample, "-o", schema, "--overwrite")
                self.assertIn(diagnostic, result.stderr)
                self.run_cli("validate", sample, schema)
        empty = self.put("empty.json", [])
        filled = self.put("filled.json", [{"x": 1}])
        self.run_cli("generate", empty, filled, "-o", schema, "--overwrite")
        output = self.work / "spec.md"
        self.run_cli("markdown", schema, "--sample", filled, "-o", output)
        self.assertIn("| $[].x | integer | ○ | × |", output.read_text(encoding="utf-8"))

    def test_at09_ref_policy_and_no_network(self):
        data = self.put("sample.json", {"$ref": "data"})
        output = self.work / "spec.md"
        for reference in ("https://example.invalid/x", "http://example.invalid", "file:///example", "relative.json", "#", "#/definitions/node"):
            with self.subTest(reference=reference):
                schema = self.put("schema.json", {"definitions": {"node": {"$ref": reference}}})
                for command in [("check-schema", schema), ("validate", data, schema), ("markdown", schema, "-o", output)]:
                    stderr = self.run_cli(*command, code=2, no_network=True).stderr
                    self.assertIn('"/definitions/node/$ref"', stderr)
                self.assertFalse(output.exists())
        schema = self.put("schema.json", {"enum": [{"$ref": "data"}], "properties": {"$ref": {"type": "string"}}})
        self.run_cli("validate", data, schema, no_network=True)
        self.run_cli("generate", data, "-o", output, no_network=True)
        self.run_cli("markdown", schema, "--sample", data, "-o", output, "--overwrite", no_network=True)
        self.run_cli("check", data, no_network=True)

    def test_at09_output_collision_same_file_and_concurrent_write(self):
        sample = self.put("sample.json", {"n": 1})
        original = sample.read_bytes()
        self.run_cli("generate", sample, "-o", sample, "--overwrite", code=2)
        self.assertEqual(sample.read_bytes(), original)
        output = self.work / "schema.json"
        argv = [sys.executable, "-B", "-X", "utf8", CLI, "generate", sample, "-o", output]
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as first:
            with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as second:
                for process in (first, second):
                    process.communicate(timeout=15)
        self.assertEqual(sorted([first.returncode, second.returncode]), [0, 2])
        expected = output.read_bytes()
        self.run_cli("generate", sample, "-o", output, code=2)
        self.assertEqual(output.read_bytes(), expected)
        self.assertFalse(list(self.work.glob(".json-spec-*")))

    def test_at09_input_hardlink_is_never_replaced(self):
        sample = self.put("sample.json", {"n": 1})
        original = sample.read_bytes()
        alias = self.work / "alias.json"
        try:
            os.link(sample, alias)
        except PermissionError as error:
            self.skipTest(f"試験環境でハードリンク作成が許可されていません: {error}")
        self.run_cli("generate", sample, "-o", alias, "--overwrite", code=2)
        self.assertTrue(alias.samefile(sample))
        self.assertEqual(alias.read_bytes(), original)

    def test_at10_repeatable_outputs_and_example_matches(self):
        markdown = self.work / "spec.md"
        schema = self.work / "schema.json"
        pairs = [
            (("generate", SAMPLES / "sample.json", "-o", schema), schema),
            (("markdown", SAMPLES / "schema.json", "--sample", SAMPLES / "sample.json", "-o", markdown), markdown),
        ]
        for args, output in pairs:
            self.run_cli(*args)
            first = output.read_bytes()
            self.run_cli(*args, "--overwrite")
            self.assertEqual(first, output.read_bytes())
            self.assertTrue(first.endswith(b"\n"))
            self.assertNotIn(b"\r", first)
            self.assertFalse(first.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(markdown.read_bytes(), (SAMPLES / "specification.md").read_bytes().replace(b"\r\n", b"\n"))

    def test_help_filesystem_and_numeric_limits(self):
        for command in [(), ("check",), ("generate",), ("check-schema",), ("validate",), ("markdown",)]:
            self.assertIn("--help", self.run_cli(*command, "--help").stdout)
        self.run_cli("validate", code=2)
        self.run_cli("check", self.work / "not-found.json", code=2)
        path = self.work / "number.json"
        for text, code in [
            ("9223372036854775808", 0), ("1.0", 0), ("0.1", 0), ("0e-999", 0),
            ("1e400", 2), ("1e-400", 2), ("9" * 4301, 2),
        ]:
            with self.subTest(text=text[:30]):
                path.write_text(text, encoding="utf-8")
                self.run_cli("check", path, code=code)
        path.write_text("1.00000000000000001", encoding="utf-8")
        schema = self.put("number-schema.json", {"type": "integer", "maximum": 1})
        self.run_cli("validate", path, schema)
        self.run_cli("generate", path, "-o", self.work / "missing-directory" / "schema.json", code=2)

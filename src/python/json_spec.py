import argparse
import json
import sys
from pathlib import Path

from json_io import ToolError, read_json, write_output


def _diagnostic(message):
    print(message, file=sys.stderr)


def _warn(message):
    _diagnostic(f"警告: {message}")


def _parser():
    parser = argparse.ArgumentParser(description="JSON仕様の推論、検証、項目定義書の生成")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="JSONの構文と文字コードを確認")
    check.add_argument("sample", type=Path, metavar="SAMPLE")
    generate = commands.add_parser("generate", help="JSONからDraft-07 Schema案を生成")
    generate.add_argument("samples", type=Path, nargs="+", metavar="SAMPLE")
    check_schema = commands.add_parser("check-schema", help="Draft-07 Schemaを確認")
    check_schema.add_argument("schema", type=Path, metavar="SCHEMA")
    validate = commands.add_parser("validate", help="JSONをSchemaに照らして検証")
    validate.add_argument("sample", type=Path, metavar="SAMPLE")
    validate.add_argument("schema", type=Path, metavar="SCHEMA")
    markdown = commands.add_parser("markdown", help="SchemaからMarkdown項目定義書を生成")
    markdown.add_argument("schema", type=Path, metavar="SCHEMA")
    markdown.add_argument("--sample", type=Path, action="append", default=[], metavar="SAMPLE")
    for command, output in ((generate, "SCHEMA"), (markdown, "SPEC")):
        command.add_argument("-o", dest="output", type=Path, required=True, metavar=output, help="出力ファイル")
        command.add_argument("--overwrite", action="store_true", help="既存の出力ファイルを上書き")
    return parser


def _run(args):
    if args.command == "check":
        read_json(args.sample)
        return

    from schema_ops import check_schema, infer_schema, validate_document

    if args.command == "generate":
        from markdown_output import markdown_issues

        samples = [read_json(path) for path in args.samples]
        result = infer_schema(samples, args.output, _warn)
        for issue in markdown_issues(result):
            _warn(f"{args.output}: {issue}。Markdown生成前に補完してください")
        text = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        write_output(args.output, text, args.samples, args.overwrite)
        return

    schema = read_json(args.schema)
    validator = check_schema(schema, _warn)
    if args.command == "check-schema":
        return
    if args.command == "validate":
        validate_document(read_json(args.sample), validator)
        return

    from markdown_output import markdown_issues, render_markdown

    issues = list(markdown_issues(schema.value))
    if issues:
        for issue in issues:
            _warn(f"{schema.path}: {issue}")
        raise ToolError(f"{schema.path}: Markdown生成を中止しました")
    samples = []
    for sample_path in args.sample:
        sample = read_json(sample_path)
        validate_document(sample, validator)
        samples.append(sample)
    text = render_markdown(schema.value, validator, samples)
    write_output(args.output, text, [args.schema, *args.sample], args.overwrite)


def main():
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="backslashreplace")
    args = _parser().parse_args()
    try:
        _run(args)
    except ToolError as exc:
        _diagnostic(str(exc))
        return exc.code
    except (OSError, ImportError, RecursionError, OverflowError, ValueError, MemoryError) as exc:
        _diagnostic(f"処理エラー: {exc or type(exc).__name__}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

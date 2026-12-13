import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile


class ToolError(Exception):
    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Document:
    path: Path
    text: str
    value: object


def json_text(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def pointer(parts):
    return json_text("".join(
        "/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts
    ))


def _object_from_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ToolError(f"重複キー {json_text(key)}", 1)
        result[key] = value
    return result


def _reject_constant(token):
    raise ToolError(f"JSONで許可されない数値 {token}", 1)


def _parse_float(token):
    value = float(token)
    mantissa = token.lower().partition("e")[0]
    if not math.isfinite(value) or (value == 0 and mantissa.strip("-0.")):
        raise ToolError("倍精度浮動小数点数の範囲を超えています")
    return value


def _check_unicode(value):
    remaining = [value]
    while remaining:
        item = remaining.pop()
        if isinstance(item, dict):
            remaining.extend(item)
            remaining.extend(item.values())
        elif isinstance(item, list):
            remaining.extend(item)
        elif isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ToolError("キーまたは文字列に孤立サロゲートがあります", 1) from exc


def read_json(path):
    path = Path(path)
    try:
        data = path.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            raise ToolError("バイト位置 1 にUTF-8 BOMがあります", 1)
        text = data.decode("utf-8")
        value = json.loads(
            text,
            object_pairs_hook=_object_from_pairs,
            parse_constant=_reject_constant,
            parse_float=_parse_float,
        )
        _check_unicode(value)
    except UnicodeDecodeError as exc:
        raise ToolError(f"{path}: バイト位置 {exc.start + 1} のUTF-8が不正です", 1) from exc
    except json.JSONDecodeError as exc:
        raise ToolError(f"{path}: 行 {exc.lineno}、列 {exc.colno}: {exc.msg}", 1) from exc
    except ToolError as exc:
        raise ToolError(f"{path}: {exc}", exc.code) from exc
    except (ValueError, OverflowError, RecursionError) as exc:
        raise ToolError(f"{path}: JSON読み込みの処理上限を超えました") from exc
    return Document(path, text, value)


def _check_output(path, inputs, overwrite):
    if path.is_symlink():
        raise ToolError(f"{path}: シンボリックリンクに出力できません")
    resolved = path.resolve()
    for input_path in inputs:
        if resolved == input_path.resolve():
            raise ToolError(f"{path}: 入力ファイルと同じ場所には出力できません")
        try:
            if path.samefile(input_path):
                raise ToolError(f"{path}: 入力ファイルと同じ場所には出力できません")
        except FileNotFoundError:
            pass
    if not overwrite and path.exists():
        raise ToolError(f"{path}: 出力が既に存在します。上書きには --overwrite を指定してください")


def write_output(path, text, inputs, overwrite):
    path = Path(path)
    _check_output(path, inputs, overwrite)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=".json-spec-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text.encode("utf-8"))
        _check_output(path, inputs, overwrite)
        if overwrite:
            os.replace(temporary, path)
        elif os.name == "nt":
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
    except FileExistsError as exc:
        raise ToolError(f"{path}: 出力が既に存在します") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

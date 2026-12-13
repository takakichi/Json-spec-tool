# JSON仕様検討支援ツール

JSONの厳密な読み込み確認、サンプルからのDraft-07 Schema案の生成、Schemaとサンプルの検証、Markdown項目定義書の生成
を行うためのWindows向けCLIです。実行はローカルのみで実行します。
なお、このツールは生成AIにより作成されています。

## 導入

前提はWindows x64とCPython 3.14.11 x64です。Pythonは公式のWindowsインストーラーで別途導入してください。

ネット接続できる準備端末のリポジトリルートで、配布用wheelを収集します。版数とSHA-256は `src/python/requirements.txt` に固定されています。

```powershell
py -3.14 -m pip download --only-binary=:all: --require-hashes -r src/python/requirements.txt --dest wheelhouse
```

リポジトリ一式と `wheelhouse` を利用端末へ配置し、同じルートで実行します。

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheelhouse --only-binary=:all: --require-hashes -r src/python/requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

以下の `python` は、作成した仮想環境の `.\.venv\Scripts\python.exe` を指します。

## 基本操作

```powershell
python src/python/json_spec.py check samples/sample.json
python src/python/json_spec.py generate samples/sample.json -o inferred.json
python src/python/json_spec.py check-schema samples/schema.json
python src/python/json_spec.py validate samples/sample.json samples/schema.json
python src/python/json_spec.py markdown samples/schema.json --sample samples/sample.json -o specification.md
```

`generate` には複数のサンプルを渡せます。必須項目、空配列、nullや混在型の診断を確認し、Schema案を人手で補完してください。確定後の変更は承認済みSchemaから始め、サンプルの検証とMarkdownの再生成を行います。 `markdown` は `--sample` を複数指定でき、指定されたサンプルがすべて適合してから出力します。既存出力を置き換える場合は `--overwrite` を指定します。

| 終了コード | 意味 |
|---|---|
| 0 | 成功。推論の限界や未検証formatの警告を伴う場合があります。 |
| 1 | JSON、Schemaまたはサンプルの検証に失敗。 |
| 2 | 引数、入出力、出力衝突、処理上限、未対応機能などの実行エラー。 |

診断は標準エラー出力に表示します。各サブコマンドの構文は `--help` で確認できます。

## 対応範囲

- JSONはUTF-8 BOMなしです。コメント、末尾カンマ、非標準の数値定数、重複キー、孤立サロゲートを拒否します。重複キーはキー名と拒否理由を表示します。
- 小数・指数表記は倍精度で丸められ、丸めがSchemaの境界判定に影響する場合があります。無限大へのオーバーフロー、非ゼロからゼロへのアンダーフロー、Pythonの整数桁数・深度制限の超過は実行エラーです。
- Schema検証はDraft-07です。Schemaキーワードの `$ref` は同一文書内も含めて拒否します。 `format` の適合性検証は `date` と `date-time` が対象です。`date-time` のうるう秒は拒否します。正規表現の互換性はPythonの実装に従います。
- MarkdownはGFMの項目定義表です。対応外の制約はSchema内の位置を表示して生成を中止します。JSONの読み込みやSchema検証と、Markdownでの表現範囲は [詳細設計](docs/design.md) を参照してください。

## .NET補助CLI

`src/dotnet` に .NET Framework 4.7.2を最低ターゲットとする補助CLIのソースがあります。
補助CLIはNewtonsoft.Jsonによる汎用JSONツリーの読み込み可否を確認するためのもので、厳密な構文確認にはPythonの `check` を併用します。

## Pythonの試験

```powershell
python -X utf8 -m unittest discover -s tests -v
```

## 依存ライセンス

本ツールで利用するPythonのwheelは
  GenSON、jsonschema、referencing、attrs、jsonschema-specifications、rpds-py、rfc3339-validator、six
です。
.NET補助CLIはNewtonsoft.Jsonを参照します。

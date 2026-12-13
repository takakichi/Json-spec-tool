# JSON仕様検討支援ツール 詳細設計案

対象は [要件定義書 Rev.1.0](requirements.md)。ユーザーの承認に基づき初期版を実装する。依存と確認根拠は [OSS・実行環境の調査](dependencies.md)、工程と合格条件は [開発手順・試験計画](test-plan.md) を参照。

## 1. 要件レビューと承認事項

| ID | 要件の不足・矛盾・技術課題 | 設計案・レビュー結果 |
|---|---|---|
| D-01 | 標準パーサーは構文例外に行・列を付けるが、重複キーや非標準定数を拒否するフックには位置が渡らない。 | **確定**。重複キーはキー名と理由を示し、正確な行・列は不要。**設計案**。UTF-8 BOM、無効なUTF-8、孤立サロゲートを拒否。構文例外は行・列、文字コード異常はバイト位置、非標準定数の拒否はトークンと理由を示す。 |
| D-02 | Pythonと.NETでは数値の表現範囲や精度が異なり、丸めはSchemaの境界判定にも影響する。 | **確定**。倍精度浮動小数点による丸めを許容し、精度と範囲の制約をREADMEに記載する。**設計案**。Pythonの整数と有限の倍精度浮動小数点を使い、変換時のオーバーフローとゼロへのアンダーフローは実行エラーとする。 |
| D-03 | ビルド時のターゲットと実行環境は別の確認対象。 | **確定**。最低ターゲットは `net472`。将来の受入ではターゲット指定とビルドを確認する。読み込みは参考確認とし、4.7.2実環境での実行試験は必須としない。試行ビルドを含む.NETの試行・試験は、ユーザーから改めて実施指示があるまで保留する。 |
| D-04 | Draft-07のメタスキーマ適合性と、参照解決・方言等の運用上の制約は別。 | **確定**。初期版では同一文書内と外部の両方の `$ref` を拒否する。**設計案**。Draft-07固定。ルートの `$schema` 省略を許容し、指定時はDraft-07公式URIのHTTP版またはHTTPS版（末尾の空フラグメントは任意）に限定。ネストした `$schema` は拒否する。 |
| D-05 | `format` の有効化範囲と未対応時の合否が未定だった。Draft-07はECMA-262の正規表現を想定し、jsonschemaの実装はPythonの正規表現を使う。 | `date`・`date-time` を検証し、その他はSchemaパス付き警告を出してMarkdownにも未検証と記載する。日時のうるう秒はライブラリの制約に従い拒否する。無効なPython正規表現はSchema検証失敗とする。 |
| D-06 | 一つのサンプルに項目が現れた事実では業務上の必須性を確定できない。空配列や混在データでは要素構造が不明か複数候補になる。GenSONのDraft-07適合とMarkdown変換範囲も別。 | 観測結果を保持する仮Schemaとし、全生成にレビューを促す診断を添える。空配列のみ、nullのみ、複数型、推論必須、Markdown非対応の生成結果はパス付きで注意を出す。入力全件に通ったSchemaのみ保存する。 |
| D-07 | Markdownのルート行、型省略、真偽値Schema、未定義の必須名、親内の必須性とNULL許容の表示が未定。Markdownの処理系によって表の扱いも異なる。 | §5のGFM出力契約を採用する。サンプルは指定順に複数掲載可。コメント以外の意味を持つ未対応キーワードや `properties` に宣言されない必須名は警告して生成中止。 |
| D-08 | CLI案の上書きオプション名と、入力自身を出力に指定した場合の扱いが未定。存在確認だけでは並行書き込みに弱い。 | `--overwrite` を採用。入力自身を指す出力は常に拒否し、一時ファイルの同一ディレクトリ内移動で公開する。終了コードは§3に従う。配布と初期受入はWindows x64のローカルNTFSを対象とする。 |
| D-09 | 開発・配布で使うランタイム、オフライン配布単位、ライセンス許可リストの適用先が未定。CPythonはPSF系の条件を含む。 | CPython 3.14.11 x64と .NET Frameworkを別途管理する環境前提とし、本体の配布物に同梱しない。この扱い、候補版と最終確認手順を承認する。 |

## 2. 構成と責務

| 構成 | 責務 |
|---|---|
| Python CLI | 運用の入口。標準 `argparse` で引数を読み、サブコマンドに振り分け、診断と終了コードをそろえる。 |
| JSON入出力 | サンプルとSchemaの共通厳密読み込み、元テキストの保持、ファイル公開と入力保護。 |
| Schema処理 | GenSONによる推論、jsonschemaによるDraft-07の検証、Schemaノード走査、参照・formatの制御。 |
| Markdown変換 | 表現可能なSchemaの確認、6列表の走査・整形、エスケープ、確認済みサンプルの掲載。 |
| .NET補助CLI | 独立したEXE。Newtonsoft.Jsonで汎用JSONツリーを読み込み、結果を報告する。Python CLIとのプロセス連携は不要。 |

要件定義書の成果物構成を土台とする。以下は実装承認後の配置案。

```text
Json-spec-tool/
├── AGENTS.md
├── README.md
├── docs/
│   ├── requirements.md
│   ├── design.md
│   ├── dependencies.md
│   └── test-plan.md
├── src/
│   ├── python/
│   │   ├── json_spec.py
│   │   ├── json_io.py
│   │   ├── schema_ops.py
│   │   ├── markdown_output.py
│   │   └── requirements.txt
│   └── dotnet/
│       ├── JsonReadCheck.csproj
│       └── Program.cs
├── tests/
│   ├── test_json_spec.py
│   └── fixtures/
└── samples/
    ├── sample.json
    ├── schema.json
    └── specification.md
```

## 3. CLIとエラー処理

| コマンド | 処理 |
|---|---|
| `python src/python/json_spec.py check SAMPLE` | JSONの読み込みと厳密チェック（FR-01）。 |
| `python src/python/json_spec.py generate SAMPLE [SAMPLE ...] -o SCHEMA [--overwrite]` | 厳密読み込み → 推論 → Schema検証 → 入力全件の適合性検証 → 保存（FR-03）。 |
| `python src/python/json_spec.py check-schema SCHEMA` | 厳密読み込み → メタスキーマ検証 → 運用制約チェック（FR-04）。 |
| `python src/python/json_spec.py validate SAMPLE SCHEMA` | Schema検証 → サンプル読み込み → 適合性検証（FR-05）。 |
| `python src/python/json_spec.py markdown SCHEMA [--sample SAMPLE]... -o SPEC [--overwrite]` | Schema検証 → 出力範囲の確認 → 指定サンプル全件の適合性検証 → 生成・保存（FR-06）。 |
| `JsonReadCheck.exe SAMPLE` | .NET読み込み試験（FR-02）。厳密チェックと組み合わせる場合は先にPythonの `check` を実行する。 |

全コマンドで `--help` を提供する。引数のパスは作業ディレクトリ基準。成功時は終了コードで判定し、通常の標準出力は空とする。`--help` の本文は標準出力。警告・失敗は標準エラーに出す。

| コード | 条件 |
|---|---|
| 0 | 成功。推論限界や未検証formatの警告を含み得る。 |
| 1 | JSON構文・文字コード・プロファイル違反、Schema形状や正規表現の無効、サンプル不適合、.NETのJSON読み込み拒否。 |
| 2 | 引数・ファイルI/O・出力衝突・処理上限、運用上対象外の方言や機能、推論生成物の自己検証失敗等。 |

診断の要素は入力ファイル名、該当位置、理由。構文位置は1始まり。適合性ではインスタンスのJSON PointerとSchemaのJSON Pointerを区別し、ルートは `""` と表示する。必須欠落は親のパスと欠落名を示す。複数件では安定したパス順で要約する。例外スタックの表示は省き、診断への値の埋め込みは不適合理由の説明に必要な範囲に抑える。

## 4. 読み込み・生成・検証

- **FR-01**。バイト列をUTF-8として厳密にデコードし、BOMを明示的に検査。`json.loads` で完全な一文書を読み、`parse_constant` と `object_pairs_hook` で非標準定数と重複キーを拒否する。エスケープ後に同一になるキーも重複と扱う。文字列値とキーは孤立サロゲートを検査する。コメント、末尾カンマ、複数のルート値は標準の構文チェックで拒否する。トップレベルの全JSON型を許容。浮動小数点は変換時に有限性と非ゼロからゼロへのアンダーフローを確認する。整数桁数や再帰深度の実行時上限超過はコード2とする。 [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) · [Python json](https://docs.python.org/3.14/library/json.html)
- **FR-02**。UTF-8 BOMなしの読み込み後に `JsonTextReader` と `JToken` を使用。日付のような文字列は `DateParseHandling.None` で文字列として扱い、小数は `FloatParseHandling.Double` とする。一つのJSON値を読み、後続トークンを検査する。ライブラリが非標準記法を受理する場合を含め、FR-01との役割の違いをREADMEに明記する。読込互換性の試験では成功可否と数値型・丸めを記録する。 [JsonTextReader](https://www.newtonsoft.com/json/help/html/Properties_T_Newtonsoft_Json_JsonTextReader.htm) · [Newtonsoft.Json 13.0.4](https://www.nuget.org/packages/Newtonsoft.Json/13.0.4)
- **FR-03**。`SchemaBuilder(schema_uri=…)` にDraft-07 URIを明示し、各サンプルを `add_object` に渡す。配列は単一の要素Schemaを推論し、同じオブジェクト定義の観測間で共通するキーが必須候補となる。空の観測・null型・混在型・必須等に関する診断は出力Schemaと観測結果から作る。既存Schemaの読み込みや業務制約の補完は行わない。推論結果に `anyOf` 等が現れて検証を通る場合は、保存時に「Markdown変換には人手で補完が必要」と該当パスを診断する。 [GenSON 1.4.0](https://pypi.org/project/genson/1.4.0/)
- **FR-04・05**。`Draft7Validator.check_schema` を先に適用し、既知のDraft-07キーワードのSchema位置に限定してポリシーを検査する。対象は `properties`・`patternProperties`・`definitions`・`dependencies` のSchema値、`items` の単一／タプル形式、`additionalProperties`・`additionalItems`・`propertyNames`・`contains`・`not`・`if`・`then`・`else`・合成キーワードの子Schema。 `enum` や `examples` のデータに現れるキーはSchemaキーワードとして読まない。 `$ref` は到達可否にかかわらずポリシーエラー。`Registry` にも外部取得を設定しない。メタスキーマ検証を通った `oneOf` 等は適合性検証の対象となる。Draft-07が認識しないキーワードは同規格の動作に従い、Markdownの対応範囲判定では個別に検出する。 [Draft-07検証仕様](https://json-schema.org/draft-07/draft-handrews-json-schema-validation-01) · [jsonschemaの参照解決](https://python-jsonschema.readthedocs.io/en/v4.26.0/referencing/)
- **format**。jsonschemaのDraft-07チェッカーの登録から `date` と `date-time` を選び、バリデータへ明示的に渡す。`date-time` は候補実装の制約としてうるう秒を拒否し、末尾改行も拒否するよう入力条件を補う。必須のチェッカーが欠けた環境で対象検証を続行しない。その他の利用箇所はSchema走査時に警告するため、該当プロパティを持たないサンプルでも未検証の指定が分かる。 [jsonschema 4.26.0 format実装](https://github.com/python-jsonschema/jsonschema/blob/a7277432b0f7bcd0551f6e589d30457017125df4/jsonschema/_format.py) · [rfc3339-validator 0.1.4実装](https://raw.githubusercontent.com/naimetti/rfc3339-validator/master/rfc3339_validator.py)

## 5. Markdownの出力契約

- GFMの表で、列は「項目パス」「型」「必須」「NULL許容」「説明」「制約」。ルート行は `$`、単純な項目名は `status`、配列要素は `items[].id`、ルート配列は `$[].id`。ドットや空白を含む項目名、空文字などはJSON文字列のブラケット表記を用いる。例として `items[]["a.b"]` と `[""]` を区別する。
- ルート・配列要素の「必須」は `—`。プロパティは直近の親の `required` に従って `○` または `×`。親が省略可能でも子の表示は親が存在する場合の必須性を示す。「NULL許容」はその行のSchemaにJSONの `null` を適用して判定するため、`enum` と型の両方が反映される。
- ルートの `title` は見出し、未指定時は「項目定義」。子Schemaの `title` は説明欄に保持する。型なしは「指定なし」、複数型は列挙。真偽値Schemaは「無制約」「許容値なし」で表示する。要素Schemaが省略された配列では、要素型が未指定である旨を配列行に示す。
- 記載する制約は `minLength`、`maxLength`、`minimum`、`maximum`、`exclusiveMinimum`、`exclusiveMaximum`、`enum`、`format`、`pattern`、`minItems`、`maxItems`、真偽値の `additionalProperties`。各制約が適用される型を分かるようにする。未定義項目は既定で許容し、真偽値指定があれば明記する。
- 許可範囲は上の制約と `type`、`properties`、単一の `items`、`required`、`description`、`title`、ルートの `$schema`、識別子の `$id` とコメントの `$comment`。後二者は制約に含めない。Schema値を取る `additionalProperties`、タプル型 `items`、合成・条件・その他未対応のキーワード、未宣言の必須名は場所と理由を表示してコード2。なお外部参照やローカル参照の初期方針は§1のD-04に従う。
- 入力順を保持して深さ優先で行を生成する。表セル内の改行は `<br>` に変換し、ASCIIのパイプ、バックスラッシュ、バッククォート、HTML等はプレーンテキストとして表示できるようエスケープする。サンプルは元のJSONテキストの表記を保持し、改行コードのみ正規化。テキスト中のバッククォート列より長いフェンスを使用する。
- Schema出力は2スペースインデントのJSON、MarkdownはUTF-8 BOMなし、両方ともLFと末尾改行を固定。同じ入力バイト列・順序と依存バージョンで再生成した結果は同一バイト列とする。 [GFMのテーブル仕様](https://github.github.com/gfm/#tables-extension-)

## 6. ファイル公開

入力は読み取り専用。出力先の親ディレクトリは既存とする。出力が入力と同じ解決済みパス・ファイル識別子を指す場合は `--overwrite` があっても拒否する。入力別名の判定にはWindowsの大文字小文字、相対パス、シンボリックリンク、ハードリンクを考慮する。出力名自体がシンボリックリンクの場合も拒否する。

検証・レンダリング後、出力先と同じディレクトリに排他的に一時ファイルを作成し、全量書き込み・クローズ後に公開する。Windowsでは上書き指定なしで既存宛先を拒否する `os.rename` を使い、指定時は `os.replace` を使う。最終移動直前にも入力と出力の同一性を確認する。エラー時に既存出力を保持し、一時ファイルは可能な範囲で後始末する。ローカルNTFSで通常の並行発行を試験し、共有フォルダや電源断時の永続性は受入保証に含めない。 [Pythonのファイル名変更API](https://docs.python.org/3.14/library/os.html#os.rename)

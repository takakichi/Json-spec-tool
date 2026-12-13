# JSON仕様検討支援ツール 要件定義書

| 項目 | 内容 |
|---|---|
| 文書版数 | Rev.1.0 |
| 状態 | 要件定義案（設計レビューで確定した事項を反映） |
| 開発形態 | 個人環境のCodexによる開発、社内オフライン利用を想定 |

## 1. 背景・目的

WebAPI等の仕様検討時にエディタで手動作成したJSONについて、構文の正当性、Pythonおよび.NETでの読み込み可否を確認し、標準的なJSON Schemaによる仕様定義とMarkdown項目定義書の生成を行う。仕様書とサンプルの不整合、転記作業を削減する。

## 2. 基本方針

- Python CLIを主体とし、既存ライブラリを優先する。
- JSONはRFC 8259、UTF-8 BOMなしを基本とする。JSON Schema Draft-07を初期採用候補とする。
- 仕様確定後はSchemaを正本とし、Markdownは生成物とする。
- サンプルから推論したSchemaは仕様案であり、人間が確認・補完する。
- 外部API、LLM、インターネット接続を実行時に必要としない。
- Windowsを主対象とし、Pythonのバージョン、依存ライブラリの版数・ライセンスは詳細設計で確定する。GPL等の強いコピーレフトや商用有償依存は原則採用しない。

## 3. 利用フロー

```mermaid
flowchart TD
 A[JSONサンプル手動作成] --> B[構文・読み込み確認]
 B --> C[Schema自動生成]
 C --> D[人間による仕様補完]
 D --> E[Schemaとサンプルの検証]
 E --> F[Markdown項目定義書生成]
 F --> G[仕様レビュー・確定]
```

仕様変更時はSchemaを編集し、サンプルを適合させ、検証後にMarkdownを再生成する。確定済みSchemaをサンプルから無条件に再生成しない。

## 4. 機能要件

| ID | 機能 | 要件 |
|---|---|---|
| FR-01 | JSON構文確認 | PythonでJSONを読み込み、構文エラーの位置と理由を表示する。 |
| FR-02 | .NET読み込み確認 | .NET Framework 4.7.2を最低ターゲットとし、JSONライブラリで読み込みの成功・失敗を参考確認する補助CLIを提供する。 |
| FR-03 | Schema生成 | 単一または複数のJSONサンプルから項目名、型、階層、配列、推論可能な必須項目を抽出する。 |
| FR-04 | Schema検証 | Draft-07のメタスキーマに基づきSchema自体を検証する。 |
| FR-05 | 適合性検証 | JSONがSchemaに適合するか確認し、不適合箇所のパスと理由を表示する。 |
| FR-06 | Markdown生成 | Schemaから項目定義表を生成し、指定されたJSONサンプルを掲載する。 |

### 4.1 JSON読み込み確認

コメント、末尾カンマ、NaN、Infinity、重複キーを受け付けない方針とする（重複キー拒否は相互運用性確保のための独自制約）。Python標準パーサーの既定動作だけでは全てを拒否できないため、追加チェックを行う。重複キーの診断はキー名と拒否理由を示せばよく、正確な行・列は不要とする。トップレベルの配列・オブジェクト・スカラーを扱う。倍精度浮動小数点による丸めを許容し、数値の精度と範囲の制約をREADMEに記載する。

.NET側は Newtonsoft.Json を候補とし、将来の受入では.NET Framework 4.7.2をターゲットにビルドできることを確認する。実行確認は利用可能な.NET Framework環境での参考試験とし、4.7.2実環境での試験は受入条件から外す。現時点では試行ビルドを含む.NETの試行・試験を保留し、別途の実施指示を待つ。汎用JSONツリーへの読み込みを対象とし、任意の業務クラスへのデシリアライズ保証は対象外とする。厳密な構文確認はFR-01と併用する。

### 4.2 Schema生成

GenSONを候補とする。複数サンプルの構造を統合できること。出力のDraft-07適合性を検証する。空配列、nullのみの項目、異なる型、必須項目の推論など、サンプルだけでは確定できない事項を人間が確認する。説明、最大長、業務制約、列挙値を勝手に確定しない。既存ファイルは明示的な上書き指定なしに変更しない。

### 4.3 Schema検証・適合性検証

Python jsonschemaを候補とする。Schema自体の検証を先に行い、適合性検証ではエラー箇所のパスと理由を表示する。date、date-time等のformatは対応する検証器を明示的に有効化する。未対応のformatは警告する。初期版では外部参照と同一文書内の参照を含め、Schemaキーワードの `$ref` を禁止する。

### 4.4 Markdown生成

項目定義表の列は、項目パス、型、必須、NULL許容、説明、制約とする。必須は親オブジェクト内での必須性を示し、親自体の省略可否とは区別する。NULL許容と項目省略は区別する。配列要素は `items[].id` のように表示する。ルートが配列・スカラーの場合も表現する。説明の改行、パイプ文字、特殊な項目名を適切に処理する。サンプル指定時は適合性を確認し、不適合なら生成を失敗させる。

## 5. 初期対応範囲

| Schema要素 | 対応 |
|---|---|
| type（object、array、string、integer、number、boolean、null、型配列） | 対応 |
| properties、items（単一Schema）、required | 対応 |
| description、title | 対応 |
| minLength、maxLength、minimum、maximum、exclusiveMinimum、exclusiveMaximum | 対応 |
| enum、format、pattern、minItems、maxItems、additionalProperties（真偽値） | 対応 |
| $ref、oneOf、anyOf、allOf、条件分岐、タプル配列等 | Markdown変換の初期対象外 |

Markdown変換で表現できない制約が存在する場合は、該当パスとキーワードを警告し、初期版では生成を中止する。制約を黙って欠落させない。Schema検証ライブラリの対応範囲とMarkdown変換の対応範囲は別に扱う。参照禁止の範囲は§4.3に従う。

## 6. CLIインターフェース案

```cmd
python json_spec.py check sample.json
python json_spec.py generate sample.json -o schema.json
python json_spec.py generate sample1.json sample2.json -o schema.json
python json_spec.py check-schema schema.json
python json_spec.py validate sample.json schema.json
python json_spec.py markdown schema.json --sample sample.json -o specification.md
JsonReadCheck.exe sample.json
```

コマンド名は初期案。`--help` を提供する。終了コードは0=成功、1=検証失敗、2=引数・入出力・未対応機能等の実行エラーとする。診断は標準エラー出力へ出す。上書きは明示指定を必要とする。

## 7. 入出力例

### 7.1 sample.json

```json
{
  "status": "success",
  "items": [{"id": 1001, "name": "商品A", "price": 1500}]
}
```

### 7.2 schema.json（人間による補完後）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "status": {"type": "string", "description": "処理結果"},
    "items": {
      "type": "array", "description": "商品一覧",
      "items": {
        "type": "object",
        "properties": {
          "id": {"type": "integer", "description": "商品ID"},
          "name": {"type": "string", "description": "商品名", "maxLength": 100},
          "price": {"type": "integer", "description": "商品単価", "minimum": 0}
        },
        "required": ["id", "name", "price"]
      }
    }
  },
  "required": ["status", "items"]
}
```

### 7.3 specification.md（出力イメージ）

| 項目パス | 型 | 必須 | NULL許容 | 説明 | 制約 |
|---|---|---|---|---|---|
| status | string | ○ | × | 処理結果 | — |
| items | array | ○ | × | 商品一覧 | — |
| items[] | object | — | × | — | — |
| items[].id | integer | ○ | × | 商品ID | — |
| items[].name | string | ○ | × | 商品名 | 最大100文字 |
| items[].price | integer | ○ | × | 商品単価 | 0以上 |

実際の生成物にはルートの制約、配列要素の定義、指定されたJSONサンプルも掲載する。未定義項目の許容はSchemaの既定値に従い、必要なら additionalProperties で明示する。

## 8. 非機能要件

- オフラインで全機能を実行可能とする。依存ライブラリの事前導入は許容する。
- 入力ファイルを変更しない。失敗時は既存出力を破損させない。
- 同じ入力・設定で同じ出力を生成する（日時等の可変情報は原則含めない）。
- エラー時に原因を特定できるメッセージを出す。通常時はスタックトレースを表示しない。
- JSONやSchemaを外部へ送信しない。外部参照の自動取得を禁止する。
- READMEに導入、オフライン配置、操作例、制約、終了コード、依存ライセンスを記載する。

## 9. 受入条件

| ID | 試験内容 | 合格条件 |
|---|---|---|
| AT-01 | 正常JSON、日本語、多階層、配列 | Pythonで読み込める。.NET補助CLIは `net472` でビルドできることを確認し、読込試験は参考扱いとする。 |
| AT-02 | カンマ漏れ、括弧漏れ、コメント、末尾カンマ、NaN、重複キー | 構文確認で拒否され、理由が表示される |
| AT-03 | 単一・複数サンプルからSchema生成 | Draft-07として妥当で入力サンプルが適合する |
| AT-04 | 不正なSchema | 検証失敗となる |
| AT-05 | 必須欠落、型違い、null、長さ・数値・format違反 | 適合性検証で検出される |
| AT-06 | Markdown生成 | 項目パス、型、必須、NULL許容、説明、制約、指定サンプルが正しく出力される |
| AT-07 | 未対応のSchema制約 | 警告と非ゼロ終了コード。既存出力を保持する |
| AT-08 | 空配列、nullのみ、異種配列、ルート配列・スカラー | 推論限界を明示し、誤った仕様を確定しない |
| AT-09 | オフライン、外部参照・同一文書内参照、出力衝突 | 通信不要で実行でき、Schema内の `$ref` と意図しない上書きを拒否する |
| AT-10 | 同じ入力で再生成 | 同一のMarkdownを生成する |

## 10. 成果物・リポジトリ構成案

```text
json-spec-tool/
├── AGENTS.md              # 開発ルール（詳細設計時に作成）
├── README.md
├── docs/
│   ├── requirements.md    # 本書
│   └── design.md
├── src/
│   ├── python/
│   │   ├── json_spec.py
│   │   └── requirements.txt
│   └── dotnet/            # .NET読み込み確認用プロジェクト
├── tests/
└── samples/
    ├── sample.json
    ├── schema.json
    └── specification.md
```

## 11. 対象外

GUI、OpenAPI連携、C#業務クラス自動生成、LLM連携、業務ルールの自動推論、JSON Schemaの全キーワードのMarkdown変換、CI/CD連携は初期版の対象外とする。

## 12. Codexへの引き継ぎ事項

1. 本書を読み、要求の矛盾・不足・技術的実現性を確認する。
2. GenSON、jsonschema、Newtonsoft.Jsonの対応バージョン、ライセンス、オフライン導入方法を確認する。Draft-07生成・検証の実現性を小規模に試す。
3. 未確定事項を整理し、詳細設計書と試験計画を提示する。要件変更は承認を得る。
4. 承認後、構文確認、Schema生成・検証、Markdown生成、.NET補助CLIの順に実装する。
5. 受入条件に対応するテストを実行し、結果と未検証事項を報告する。
6. README、サンプル、依存関係一覧を整備する。

## 13. 未確定事項・前提

- Draft-07と各OSSの組み合わせによる実動作は未検証。確認方法は詳細設計と試験計画に従う。
- Python版数、CLIの内部構成、配布方法は詳細設計で確定する。.NETの最低ターゲットは4.7.2で確定済み。
- 厳密なJSONチェック、終了コード、上書き保護、未対応制約での生成中止は安全な運用のための追加提案であり、開発開始前に確認する。
- Markdown生成に利用できる既存OSSがあれば評価し、要件を満たす場合は自作を減らす。

## 14. 参考仕様・候補ライブラリ

- RFC 8259: https://www.rfc-editor.org/rfc/rfc8259
- JSON Schema: https://json-schema.org/
- GenSON: https://github.com/wolverdude/GenSON
- jsonschema: https://github.com/python-jsonschema/jsonschema
- Newtonsoft.Json: https://github.com/JamesNK/Newtonsoft.Json

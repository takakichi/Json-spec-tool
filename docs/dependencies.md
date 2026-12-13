# OSS・実行環境の調査

調査・実装日 2026-12-12。Pythonの依存は `src/python/requirements.txt` に版数とwheelのSHA-256を固定した。.NETはプロジェクトにNewtonsoft.Json 13.0.4を指定済み。試行・試験は再指示まで [保留](test-plan.md) とする。

## 採用したパッケージ

| 名前 | 版 | 配布物のライセンス表示 | 役割・対応 | 確認資料 |
|---|---|---|---|---|
| GenSON | 1.4.0 | MIT | 推論。Python ≥3.10、3.14掲載。汎用JSON値・複数サンプルから推論し、Draft-07 URIを指定できる。URI指定後も検証は必要。 | [PyPI](https://pypi.org/project/genson/1.4.0/) |
| jsonschema | 4.26.0 | MIT | Draft-07のメタスキーマと適合性の検証。Python ≥3.10、3.14掲載。 | [PyPI](https://pypi.org/project/jsonschema/4.26.0/) · [依存宣言](https://github.com/python-jsonschema/jsonschema/blob/a7277432b0f7bcd0551f6e589d30457017125df4/pyproject.toml) |
| referencing | 0.37.0 | MIT | jsonschemaの依存。外部取得を設定しないRegistryを本体からも明示利用。Python ≥3.10。 | [PyPI](https://pypi.org/project/referencing/0.37.0/) · [依存宣言](https://github.com/python-jsonschema/referencing/blob/v0.37.0/pyproject.toml) |
| attrs | 26.1.0 | MIT | jsonschema・referencingの依存。Python ≥3.9。 | [PyPI](https://pypi.org/project/attrs/26.1.0/) |
| jsonschema-specifications | 2025.9.1 | MIT | jsonschemaの依存。Draft-07の仕様データを同梱。Python ≥3.9。CPython 3.14.11でSchemaの検証を確認。 | [PyPI](https://pypi.org/project/jsonschema-specifications/2025.9.1/) · [依存宣言](https://github.com/python-jsonschema/jsonschema-specifications/blob/v2025.9.1/pyproject.toml) |
| rpds-py | 0.30.0 | MIT（パッケージ表示） | jsonschema・referencingの依存。Python ≥3.10。CPython 3.14 Windows x64用のネイティブwheelを公開済み。 | [PyPI・wheel一覧](https://pypi.org/project/rpds-py/0.30.0/#files) |
| rfc3339-validator | 0.1.4 | MIT | jsonschemaへ `date-time` の実装を提供。CPython 3.14.11で日時の検証を確認。 | [PyPI](https://pypi.org/project/rfc3339-validator/0.1.4/) · [依存宣言](https://raw.githubusercontent.com/naimetti/rfc3339-validator/master/setup.py) |
| six | 1.17.0 | MIT | rfc3339-validatorの依存。Python 3用wheelを公開。 | [PyPI](https://pypi.org/project/six/1.17.0/) |
| Newtonsoft.Json | 13.0.4 | MIT | .NET側の読込用。`net472` では `net45` アセットを選べる。NuGet公開情報の `net45` に追加依存なし。アセット選択はビルドで、読み込みは利用可能な環境で参考確認する。 | [NuGet](https://www.nuget.org/packages/Newtonsoft.Json/13.0.4) · [ライセンス原文](https://github.com/JamesNK/Newtonsoft.Json/blob/13.0.4/LICENSE.md) |

Pythonの固定版は通常のCPython 3.14 x64向け。jsonschemaのformat用追加セットのうち、`date-time` に必要なパッケージを選んだ。`date` は組み込み実装を使う。3.14ではreferencingの `typing-extensions` 用マーカーは該当しない。 [jsonschema依存宣言](https://github.com/python-jsonschema/jsonschema/blob/a7277432b0f7bcd0551f6e589d30457017125df4/pyproject.toml) · [format実装](https://github.com/python-jsonschema/jsonschema/blob/a7277432b0f7bcd0551f6e589d30457017125df4/jsonschema/_format.py)

公式のwheelとnupkgのメタデータ、依存宣言、同梱ライセンスファイルを確認した。wheelのSHA-256はPyPI掲載値と照合した。取得したNuGet 13.0.4のnupkgのSHA-256は `f09081d457405baf35a973fa0c50d6bf272ed683f2568c5a620a49da952f6529`。本リポジトリではwheel、nupkg、バイナリを配布しない。再配布用にまとめる際は各パッケージのライセンス文と著作権表示、下記のRust依存に必要なライセンス通知を添える。

## rpds-pyのRust依存

公式sdistに含まれるCargo.lockに基づき、各クレートのアーカイブをCargo.lockのSHA-256と照合し、Cargo.tomlのライセンスとライセンスファイルの収録を確認した。下表はロックされた構成のうち、Windows x64向け実行コードに関係するクレートと、上流のビルド・マクロ処理や別のアーキテクチャでのみ使われるクレートを記録したもの。区分はソースの依存宣言に基づく。wheelに上流クレートのSBOMは収録されていない。 [PyPIの配布ファイルと来歴](https://pypi.org/project/rpds-py/0.30.0/#files) · [公開ビルド設定](https://github.com/crate-py/rpds/blob/c38c9795cc6a1b4d95bd1863e7164f889a638adf/.github/workflows/CI.yml)

| クレート | 版 | ライセンス | 区分 |
|---|---|---|---|
| [archery](https://crates.io/crates/archery/1.2.2) | 1.2.2 | MIT | 実行コード |
| [libc](https://crates.io/crates/libc/0.2.177) | 0.2.177 | MIT OR Apache-2.0 | 実行コード |
| [memoffset](https://crates.io/crates/memoffset/0.9.1) | 0.9.1 | MIT | 実行コード |
| [once_cell](https://crates.io/crates/once_cell/1.21.3) | 1.21.3 | MIT OR Apache-2.0 | 実行コード |
| [pyo3](https://crates.io/crates/pyo3/0.27.2) | 0.27.2 | MIT OR Apache-2.0 | 実行コード |
| [pyo3-ffi](https://crates.io/crates/pyo3-ffi/0.27.2) | 0.27.2 | MIT OR Apache-2.0 | 実行コード |
| [rpds](https://crates.io/crates/rpds/1.2.0) | 1.2.0 | MIT | 実行コード |
| [triomphe](https://crates.io/crates/triomphe/0.1.15) | 0.1.15 | MIT OR Apache-2.0 | 実行コード |
| [unindent](https://crates.io/crates/unindent/0.2.4) | 0.2.4 | MIT OR Apache-2.0 | 実行コード |
| [autocfg](https://crates.io/crates/autocfg/1.5.0) | 1.5.0 | Apache-2.0 OR MIT | 上流ビルド |
| [cc](https://crates.io/crates/cc/1.2.48) | 1.2.48 | MIT OR Apache-2.0 | 上流ビルド |
| [find-msvc-tools](https://crates.io/crates/find-msvc-tools/0.1.5) | 0.1.5 | MIT OR Apache-2.0 | 上流ビルド |
| [heck](https://crates.io/crates/heck/0.5.0) | 0.5.0 | MIT OR Apache-2.0 | 上流ビルド |
| [indoc](https://crates.io/crates/indoc/2.0.7) | 2.0.7 | MIT OR Apache-2.0 | 上流ビルド |
| [portable-atomic](https://crates.io/crates/portable-atomic/1.11.1) | 1.11.1 | Apache-2.0 OR MIT | 64ビットatomic非対応環境向け |
| [proc-macro2](https://crates.io/crates/proc-macro2/1.0.103) | 1.0.103 | MIT OR Apache-2.0 | 上流ビルド |
| [pyo3-build-config](https://crates.io/crates/pyo3-build-config/0.27.2) | 0.27.2 | MIT OR Apache-2.0 | 上流ビルド |
| [pyo3-macros](https://crates.io/crates/pyo3-macros/0.27.2) | 0.27.2 | MIT OR Apache-2.0 | 上流ビルド |
| [pyo3-macros-backend](https://crates.io/crates/pyo3-macros-backend/0.27.2) | 0.27.2 | MIT OR Apache-2.0 | 上流ビルド |
| [python3-dll-a](https://crates.io/crates/python3-dll-a/0.2.14) | 0.2.14 | MIT | 上流ビルド |
| [quote](https://crates.io/crates/quote/1.0.42) | 1.0.42 | MIT OR Apache-2.0 | 上流ビルド |
| [rustversion](https://crates.io/crates/rustversion/1.0.22) | 1.0.22 | MIT OR Apache-2.0 | 上流ビルド |
| [shlex](https://crates.io/crates/shlex/1.3.0) | 1.3.0 | MIT OR Apache-2.0 | 上流ビルド |
| [syn](https://crates.io/crates/syn/2.0.111) | 2.0.111 | MIT OR Apache-2.0 | 上流ビルド |
| [target-lexicon](https://crates.io/crates/target-lexicon/0.13.3) | 0.13.3 | Apache-2.0 WITH LLVM-exception | 上流ビルド |
| [unicode-ident](https://crates.io/crates/unicode-ident/1.0.22) | 1.0.22 | (MIT OR Apache-2.0) AND Unicode-3.0 | 上流ビルド |

## 実行前提と配布

- **CPython 3.14.11 x64**。公式Windowsオフラインインストーラーを確認済み。CPython本体はPSF License Version 2等の条件を含む。標準ライブラリの `json`、`argparse`、`pathlib`、`tempfile`、`os`、`unittest` を利用し、CPythonは利用先が別途導入する前提とする。許可リストの適用範囲はD-09で確認する。 [リリースと配布ファイル](https://www.python.org/downloads/release/python-31411/) · [ライセンス](https://docs.python.org/3.14/license.html)
- **Microsoft .NET Framework 4.7.2**。ビルド環境には対応するDeveloper PackとMSBuildを用意し、利用先では対象Frameworkを事前導入する。いずれもMicrosoft提供の環境前提として扱い、本体と同梱しない。対象Windowsでのサポート状況は受入対象を決める時点で確認する。 [Developer Pack](https://learn.microsoft.com/en-us/dotnet/framework/install/guide-for-developers) · [対象OS](https://learn.microsoft.com/en-us/dotnet/framework/get-started/system-requirements) · [Microsoft Lifecycle](https://learn.microsoft.com/en-us/lifecycle/products/microsoft-net-framework)
- **Pythonの配置**。ネット接続可能な準備端末で、承認済みの直接・推移依存を版数とSHA-256で固定した `requirements.txt` から、Windows x64用wheelのみを `pip download --only-binary=:all: --require-hashes` で収集する。隔離先に本体・wheel一式・ライセンス通知を搬入し、venvで `pip install --no-index --find-links <wheelhouse> --only-binary=:all: --require-hashes -r <requirements.txt>` と `pip check` を実行する。 [pip download](https://pip.pypa.io/en/stable/cli/pip_download/) · [pip install](https://pip.pypa.io/en/stable/cli/pip_install/)
- **.NETの配置**。承認済みNewtonsoft.JsonのnupkgをローカルNuGetソースに置き、ビルド時はそのソースに限定して復元する。クリーンなキャッシュで確認し、利用先には `JsonReadCheck.exe`、`Newtonsoft.Json.dll`、生成された実行設定ファイル、対象ライセンス通知を配置する。実行先でのNuGet復元は不要。 [NuGetローカルソース](https://learn.microsoft.com/en-us/nuget/hosting-packages/local-feeds) · [PackageReference](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files)

## Markdown変換候補

| 候補 | 版・ライセンス | 要件との適合と判断 |
|---|---|---|
| jsonschema2md（Python版） | 1.7.0 · Apache-2.0 · Python ≥3.9 | Draft-07例とPython APIを確認。既定出力は見出しと箇条書き。6列表、親内の必須性とNULL許容の分離、入力サンプルの適合性確認、未対応制約時の中止は本体側で設計する必要がある。 [PyPI](https://pypi.org/project/jsonschema2md/1.7.0/) |
| json-schema-for-humans | 1.5.1 · Apache-2.0 · Python ≥3.9、<4.0 | Draft-07・Markdownテンプレートを提供。専用テンプレートに加え、未対応キーワードの事前検査、参照取得の制御、サンプルの検証が必要。公開テンプレートの機能と出力例を比較し、初期版では採用を見送る。 [PyPI](https://pypi.org/project/json-schema-for-humans/1.5.1/) · [Markdown例](https://github.com/coveooss/json-schema-for-humans/blob/main/docs/examples/examples_md_default/Configuration.md) |

再利用はJSONパース、CLI、推論、メタスキーマ、適合性、format、.NETツリー読込まで広げる。ツール固有のコードは厳密性の補完、オフライン参照方針、診断、6列表の投影と保存処理に絞る。Markdownは標準機能で文字列を組み立て、NULL判定ではjsonschemaを再利用する。

## 実現性確認の結果

CPython 3.14.11 x64でGenSON 1.4.0とjsonschema 4.26.0を組み合わせ、Draft-07 Schemaの推論、元サンプルの適合、formatの検証、外部取得を行わないことをCLIから確認した。 [GenSON 1.4.0](https://pypi.org/project/genson/1.4.0/) · [jsonschema 4.26.0](https://python-jsonschema.readthedocs.io/en/v4.26.0/referencing/)

Pythonの検証にはシステムへ登録せずに使える公式の埋め込み配布を使用した。.NETの試行ビルド、起動、読み込みは保留中。4.7.2の実環境による試験は受入条件に含めない。 [開発手順・試験計画](test-plan.md) · [Frameworkのバージョンと依存関係](https://learn.microsoft.com/en-us/dotnet/framework/install/versions-and-dependencies)

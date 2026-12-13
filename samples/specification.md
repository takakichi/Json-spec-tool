# 項目定義

| 項目パス | 型 | 必須 | NULL許容 | 説明 | 制約 |
|---|---|---|---|---|---|
| $ | object | — | × | — | オブジェクト 未定義項目を許容（既定） |
| status | string | ○ | × | 処理結果 | — |
| items | array | ○ | × | 商品一覧 | — |
| items[] | object | — | × | — | オブジェクト 未定義項目を許容（既定） |
| items[].id | integer | ○ | × | 商品ID | — |
| items[].name | string | ○ | × | 商品名 | 文字列 最大100文字 |
| items[].price | integer | ○ | × | 商品単価 | 数値 0以上 |

## サンプル

```json
{
  "status": "success",
  "items": [{"id": 1001, "name": "商品A", "price": 1500}]
}
```

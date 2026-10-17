# MAIN 单图任务

状态：DRAFT；提示词模板：P03A；任务指纹：cedb7c1761f516d2bfeaf7803b98d0edaa00cb025f63056726b38b058d301f50

将下面数据与提示词库对应段落一起使用。附加真实素材文件；不能只传路径文字。最终文字由模板排版。

```json
{
  "slot": "MAIN",
  "marketplace": "US",
  "language": "en-US",
  "product_name": "Canvas tote and pouch set",
  "facts": {
    "bom": [
      {
        "name": "tote bag",
        "quantity": 1
      },
      {
        "name": "pouch",
        "quantity": 1
      },
      {
        "name": "card",
        "quantity": 1
      }
    ],
    "colors": [
      "natural beige",
      "sage green"
    ],
    "dimensions": [
      {
        "label": "tote bag body",
        "values": [
          36,
          32,
          10
        ],
        "unit": "cm",
        "scope": "handles excluded",
        "evidence_id": "E002"
      },
      {
        "label": "pouch",
        "values": [
          20,
          14
        ],
        "unit": "cm",
        "scope": "flat measurement",
        "evidence_id": "E002"
      }
    ]
  },
  "approved_claims": [
    {
      "id": "C001",
      "text": "Contains one tote bag, one pouch and one card.",
      "evidence_ids": [
        "E001"
      ]
    }
  ],
  "goal": "识别实际售卖内容",
  "headline": "",
  "body": "",
  "assets": [
    {
      "path": "demo_product.svg",
      "sha256": "a31bfe5328cff84390df5db182a19556759126423096919f805c45f04a93edd3",
      "id": "A001"
    }
  ],
  "template": "01_MAIN.svg",
  "notes": "教学示例，禁止发布；实际生产时补齐真实角度与实拍细节。",
  "prohibited_claims": [
    "waterproof",
    "certified organic",
    "10 kg load capacity",
    "lifetime guarantee"
  ]
}
```

演示数据与示意图，禁止发布。

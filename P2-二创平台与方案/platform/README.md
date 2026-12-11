# AI 二创工坊（Streamlit 平台）

输入大白话 → 平台拼装专业提示词 → 生图 → 自动带水印输出。

## 启动

```bash
pip install -r requirements.txt
streamlit run app.py
```

浏览器自动打开 `http://localhost:8501`。

## 生图 Key 配置（二选一）

1. **智谱 CogView**（默认引擎）：设置环境变量 `ZHIPU_API_KEY`，值为智谱开放平台 API Key；
2. **Pollinations**（免费兜底）：无需任何 Key，在平台侧栏切换引擎即可。

## 目录

```
platform/
├── app.py           # 工作台（Streamlit）
├── requirements.txt
├── 素材库/          # 官方美术参考图（风格锚）
└── 生成结果/        # 生成图片输出
```

## 设计说明

- **提示词拼装**：玩家只写内容，风格骨架由模板补齐（场景/外观/四格三套）
- **参考锚**：CogView-3 不支持图生图，风格锚以文本层实现；生产环境接即梦/可灵官方 API 时改用真实图生图
- **已知限制**：CogView-3 不支持负向提示词，「避免 xx」会被当作正向内容生成，提示词只写正向描述
- **版权闭环**：站内生成自动加水印；水印与投稿协议构成授权链的一部分

# P2 · AI 二创平台与活动方案

> 在线主页：https://xuehai3-cyber.github.io/community-ops-portfolio/
> 仓库地址：https://github.com/xuehai3-cyber/community-ops-portfolio
>
> **一句话**：玩家写大白话，平台生成带游戏风格的图——零基础玩家「一句话，进画里」。附完整活动方案包与版权预案。
> **状态**：平台与方案包已完成，生成验收进行中

## 解决什么问题

引导玩家用 AI 参与二创，卡在三件事：

1. **门槛**：玩家不会写提示词、抗拒 AI 工具 → 平台大输入框收大白话，模板自动拼装专业画法
2. **风格**：玩家自行生成与游戏美术脱节 → 官方美术图做参考锚，模板固定风格骨架
3. **版权**：自发生成有侵权风险 → 站内生成自动水印 + 投稿协议 + 人工精选，授权链收在官方手里

## 目录结构

```
P2-二创平台与方案/
├── platform/            # 平台（Streamlit，本地运行）
│   ├── app.py           # 工作台：三模板 + 三引擎 + 示例系统 + 作品墙
│   ├── requirements.txt
│   ├── README.md        # 启动与 Key 配置说明
│   ├── 素材库/          # 官方美术参考图 7 张（风格锚）
│   └── 生成结果/        # 生成输出
├── 方案包/
│   ├── 活动方案-v1.md           # 九尾天狐主题征集：时间线/分组奖励/评选/成本
│   ├── 平台使用说明-玩家版.md    # 一页纸
│   ├── 复盘模板.md
│   └── 审核与版权预案.md        # 内容四道闸 + 上线检查单
└── PROGRESS.md          # 施工日志 + 问题台账
```

## 平台能力

| 能力 | 说明 |
|------|------|
| 三模板 | 场景复刻 / 外观设计 / 剧情四格——玩家只写内容，风格骨架模板补齐 |
| 三引擎 | CogView-4（默认高清）/ CogView-3-flash（免费）/ Pollinations（兜底），Provider 注册表架构 |
| 示例系统 | 每模板配一句话版 + 专业版，同一方向两种输入，点击即填 |
| 版权闭环 | 生成自动带水印 + 投稿协议提示；水印+协议构成授权链 |
| 风格锚 | 7 张官方美术图，CogView-3 不支持图生图，以文本层实现；生产环境接图生图 API |

## 接入新模型

生图层为 Provider 注册表架构：实现统一签名适配函数 → 注册 `PROVIDERS` → `ENGINES` 加界面项。
换模型不重写系统。以接入 GPT-Image-2 为例：适配器（OpenAI images 协议，b64 解码）约半天，提示词按模型调优半天至一天。详见 `platform/README.md`。

## 沉淀的 skill

- [game-content-ops](../skills/game-content-ops/SKILL.md) —— 宣发工作流（来自 P1）
- [ugc-campaign-kit](../skills/ugc-campaign-kit/SKILL.md) —— UGC 活动策划工具包（来自本 P2 方案包）

## 运行平台

```bash
git clone https://github.com/xuehai3-cyber/community-ops-portfolio.git
pip install -r "P2-二创平台与方案/platform/requirements.txt"
streamlit run "P2-二创平台与方案/platform/app.py"
```

## 迭代过程

| 版本 | 触发 | 改动 |
|------|------|------|
| v1 | 首稿 | 平台骨架 + CogView-3-flash 管线 |
| v1.1 | 实测 | 发现负向提示词不生效（画成印章），改纯正向描述 |
| v1.2 | 引擎升级 | 默认换 CogView-4（9.4秒/张，质量对齐概念美术）；flash 降为对比档 |
| v1.3 | 定稿 | 玩家页面纯净态；生图层重构为 Provider 注册表；内部说明挪入台账 |

# YiYaYo Spec

YiYaYo 产品与工程的**单一事实源**：产品规划、技术架构、课程设计与 OpenSpec 规格。代码仓库通过 git submodule 引用本仓库。

## 产品定位（v0.2）

面向成人的英语学习产品：实时 AI 语音陪练 + 考研/职场/旅游场景课程；市场为中国大陆 + 海外华人；Duolingo 式订阅（Free/Plus/Pro）；语音栈自建开源。

## 目录

```
openspec/
  config.yaml                  # OpenSpec 配置（zh-CN，spec-driven）
  specs/                       # 已生效的行为规格（随 change 归档增长）
  changes/
    yiyayo-foundation/         # 基线变更：proposal / 7 份 spec / design / tasks
    archive/
docs/
  planning/decisions.md        # 决策记录（市场/用户/语音栈/商业模式）
  architecture/system-architecture.md
  tech-stack.md
  product/prd.md
  product/courseware-design.md
  product/ai-tutor-design.md
  planning/roadmap.md
  planning/megagpt/            # MetaGPT SOP 四轮规划记录
  compliance/content-licensing.md
tools/
  metagpt/                     # MetaGPT 复跑脚本与配置示例
```

## 快速开始

```bash
npm install
npx openspec list
npx openspec list --specs
npx openspec status --change yiyayo-foundation
npx openspec validate yiyayo-foundation --strict
npx openspec view
```

## 工作流（全程 OpenSpec 追踪）

1. 提出变更：`/openspec-propose "<想法>"` 或 `npx openspec new change <name>`。
2. 补齐产物：`proposal.md` → `specs/<capability>/spec.md` → `design.md` → `tasks.md`。
3. 评审：PR 必须链接 change；规格变更需产品 + 架构双签。
4. 实现：按 `tasks.md` 勾选，PR 关联任务编号。
5. 归档：`npx openspec archive <name>`，delta 合并进 `openspec/specs/`。

规则：行为变更先改规格再改代码；一个 change 只解决一个内聚问题；`openspec/specs/` 与代码不一致视为缺陷。

## 当前状态

| 项 | 状态 |
|---|---|
| 基线 change `yiyayo-foundation` | 规划完成（4/4 产物，7 个能力，`validate --strict` 通过） |
| 产品 PRD | v0.2（成人向，双市场） |
| 技术架构 | v0.2（双区域 + 自建语音） |
| 课件规范 | v0.2（考研/职场/旅游/日常） |
| 路线图 | v0.2（30 周，Global 先上线） |
| MetaGPT 规划 | 4 轮 SOP 记录；真实复跑需模型 Key |

## 已定（2026-12-06）

- 海外华人学英语，与国内共用课程。
- 考研先做英语二，四六级作为免费引流轨道。
- 免费层不放广告，纯限量。
- 微信小程序仅用于推广与体验课，不做完整学习端。

## 待确认

- 真人外教/助教是否进入 V2。
- 微信小程序的具体形态。
- 海外首发国家顺序。

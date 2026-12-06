# YiYaYo Spec

YiYaYo 产品与工程的**单一事实源**：产品规划、技术架构、课程设计与 OpenSpec 规格。代码仓库通过 git submodule 引用本仓库。

## 目录

```
openspec/
  config.yaml                  # OpenSpec 配置（zh-CN，spec-driven）
  specs/                       # 已生效的行为规格（随 change 归档增长）
  changes/
    yiyayo-foundation/         # 基线变更：proposal / specs / design / tasks
    archive/                   # 已归档变更
docs/
  architecture/
    system-architecture.md     # 系统全景、数据层、K8s、成本
  tech-stack.md                # 技术选型与取舍
  product/
    prd.md                     # 产品需求文档 v0.1
    courseware-design.md       # 课件体系、课时模板、版权红线
    ai-tutor-design.md         # 虚拟伙伴人设、对话策略、安全、评测
  planning/
    roadmap.md                 # 26 周路线图、里程碑、发布门禁
    megagpt/                   # MetaGPT SOP 四轮规划记录与复跑脚本说明
  compliance/
    content-licensing.md       # 内容来源红线与儿童数据合规
tools/
  metagpt/                     # MetaGPT 复跑脚本与配置示例
```

## 快速开始

```bash
npm install                       # 安装 openspec CLI（devDependency）
npx openspec list                 # 查看进行中的 change
npx openspec list --specs         # 查看已有能力规格
npx openspec status --change yiyayo-foundation
npx openspec validate yiyayo-foundation --strict
npx openspec view                 # 交互式看板
```

## 工作流（全程用 OpenSpec 追踪）

1. **提出变更**：`/openspec-propose "<想法>"` 或 `npx openspec new change <name>`。
2. **补齐产物**：`proposal.md` → `specs/<capability>/spec.md` → `design.md` → `tasks.md`。
3. **评审**：PR 必须链接 change；规格变更需产品 + 架构双签。
4. **实现**：按 `tasks.md` 勾选，PR 关联任务编号。
5. **归档**：`npx openspec archive <name>`，delta 合并进 `openspec/specs/`。

规则：

- 行为变更必须先改规格，再改代码。
- 每个 change 只解决一个内聚的问题；跨领域拆成多个 change。
- `openspec/specs/` 是事实源，代码与之不一致视为缺陷。

## 当前状态

| 项 | 状态 |
|---|---|
| 基线 change `yiyayo-foundation` | 规划完成（4/4 产物，`validate --strict` 通过） |
| 产品 PRD | v0.1 Draft |
| 技术架构 | v0.1 Draft，待 LiveKit 压测与市场确认 |
| 课件规范 | v0.1 Draft，待 3 个单元脚本落地 |
| MetaGPT 规划 | 4 轮 SOP 记录完成；真实 MetaGPT 复跑需模型 Key |

## 待决策

- 首批目标市场与目标语言（影响 ASR/TTS 供应商与合规范围）。
- 是否接入 LiveKit Cloud 作为 MVP 兜底。
- 家庭计划的子账号是否共享学习者档案。

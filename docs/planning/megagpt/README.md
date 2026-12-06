# MetaGPT 产品规划运行记录

## 这是什么

本目录记录按 MetaGPT 的 **SOP 角色流程** 对 YiYaYo 做的 4 轮产品规划：

| 轮次 | 角色 | 产出 |
|---|---|---|
| Round 1 | Product Manager + Competitive Analyst | 问题定义、用户画像、竞品拆解、MVP 范围 → `../product/prd.md` |
| Round 2 | Courseware Designer + Curriculum Expert + Child UX | 课程体系、课时模板、内容来源与版权红线 → `../product/courseware-design.md` |
| Round 3 | Architect + AI Engineer + Security/Compliance | 技术架构、实时语音链路、成本与风险 → `../../architecture/system-architecture.md` |
| Round 4 | PM + QA + DevOps + Growth | 路线图、里程碑、发布门禁、OpenSpec 变更拆分 → `../roadmap.md` |

## 关于执行方式（重要）

MetaGPT 是 **LLM 驱动**的多智能体框架，运行需要可用的模型 API Key。本次运行环境：

- 未预装 `metagpt`；
- 环境中没有 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` 等可直接调用的模型密钥。

因此本目录的 4 轮记录是 **按 MetaGPT 的 Role/SOP 结构人工执行**的：每轮固定"角色 → 观察 → 思考 → 行动 → 产物 → 评审"格式，保留角色间的分歧与裁决记录。产物本身是可用的；但严格意义上不是 MetaGPT 进程的输出。

## 如何用真正的 MetaGPT 复跑

```bash
# 1. 准备 Python 3.11（MetaGPT 要求 <3.12）
uv venv --python 3.11 .venv-metagpt && source .venv-metagpt/bin/activate
uv pip install "metagpt>=0.8.2"

# 2. 配置模型（示例见 config/config2.example.yaml）
mkdir -p ~/.metagpt
cp tools/metagpt/config2.example.yaml ~/.metagpt/config2.yaml
# 填入 api_key / base_url / model

# 3. 运行
python tools/metagpt/run_planning.py --round 1
python tools/metagpt/run_planning.py --round 2
python tools/metagpt/run_planning.py --round 3
python tools/metagpt/run_planning.py --round 4
```

脚本会以 `Team` 方式组织角色，并把输出写到本目录的 `generated/` 下，便于与本记录对照。

## 角色提示词来源

每轮文档开头都记录了该轮使用的角色设定与约束，可直接复制到 MetaGPT 的 `Role` 定义或任意支持多角色的 Agent 框架中复现。

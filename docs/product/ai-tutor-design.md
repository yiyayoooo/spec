# 虚拟 AI 陪练设计（v0.2 · 成人向 · 自建开源）

> 关联：`openspec/changes/yiyayo-foundation/specs/voice-tutor/spec.md`
> 实现：`services/ai-orchestrator` + LiveKit Agent Worker + 自建推理服务

## 1. 角色模式

| 模式 | 角色 | 场景 | 风格 |
|---|---|---|---|
| 考官 Sam | 严肃、按评分标准追问 | 考研复试、雅思口语 Part 3 | 直接、少安慰、给分项反馈 |
| 同事 Alex | 友好、会打断、会追问 | 会议、汇报、面试 | 自然、成人语速、偶尔反问 |
| 旅伴 Mia | 耐心、会用简单词重复 | 机场、酒店、餐厅 | 慢速、可切换中英提示 |

成人向原则：**可以明确指出错误**，但必须先完成沟通目标再纠错；单轮最多两处纠正。

## 2. 对话状态机

```
idle → connecting → listening ⇄ thinking → speaking → listening
                        ↑                      │
                        └──── barge-in ────────┘
```

- `listening`：VAD 端点 300–400ms；支持长停顿（成人思考）。
- `thinking`：ASR partial → LLM 流式 → 按句切分。
- `speaking`：流式 TTS；用户开口即 barge-in（300ms 内停止）。
- 超时 8s 无输入 → 复述问题或给提示。

## 3. 自建推理栈

| 环节 | 模型/组件 | 部署 | 说明 |
|---|---|---|---|
| ASR | SenseVoice-Small / FunASR Paraformer | Triton 或 FunASR runtime，GPU | 中英混说友好；流式输出 |
| 端点检测 | Silero VAD | CPU/GPU | 与 ASR 并行 |
| LLM | Qwen2.5-14B-Instruct（主）/ 7B（轻量轮次） | vLLM，GPU | 量化 INT8/AWQ 降显存 |
| TTS | CosyVoice2（流式） | Triton/自研服务，GPU | 美音/英音音色；支持中英混读 |
| 编排 | LiveKit Agents（Python） | K8s Deployment | 插件化适配层，可切云 API |
| 降级 | 云 ASR/LLM/TTS | 外网 | 自建故障时 30 秒内切换 |

### 3.1 GPU 容量估算

| 规模 | ASR | LLM | TTS | 合计 |
|---|---|---|---|---|
| 500 DAU | 0.5×L20 | 1×L20 | 0.5×L20 | 2×L20（可混部） |
| 5k DAU | 2×L20 | 3×L20 | 2×L20 | 7×L20 |
| 1万 DAU | 3×L20 | 5×L20 | 3×L20 | 11×L20 |

假设：人均日 8 分钟语音、峰值并发 ≈ DAU×3%、LLM 14B INT8 单卡约 25–35 并发。

### 3.2 延迟预算（自建，P95）

| 阶段 | 目标 | 依据 |
|---|---|---|
| VAD 端点 | 350ms | 成人允许更长停顿 |
| ASR partial | 120ms | GPU 流式 |
| LLM 首 token | 250ms | vLLM + 前缀缓存 + 14B INT8 |
| TTS 首包 | 180ms | CosyVoice2 流式 |
| 网络/缓冲 | 100ms | jitter buffer |
| **合计** | **≈ 1.0s** | 目标 ≤ 1.2s |

## 4. Prompt 架构

1. **安全层**：违法、自伤、色情、政治敏感（CN 区域更严）、诱导线下见面。
2. **角色层**：Sam/Alex/Mia 的人设、语速、口音。
3. **任务层**：场景目标、目标表达、评分维度、纠错策略。
4. **学习者层**：CEFR、易错音素、历史错误、考试目标。
5. **会话层**：最近 8 轮 + 结构化摘要。

示例（考官模式）：

```
You are Sam, an exam interviewer for a Chinese postgraduate English re-test.
Speak English only, at a natural adult pace.
Task: ask the candidate to introduce their research interest, then probe twice.
Score pronunciation, fluency, vocabulary and coherence internally.
After the task, give 3 concrete improvements. Do not exceed 2 corrections per turn.
```

## 5. 内容安全与合规

- 输入/输出双向过滤：词表 + 分类器 + LLM 审核；CN 区域增加政治敏感与涉政词库。
- **CN 生成式 AI 合规**：面向公众提供服务需完成生成式 AI 备案/安全评估；输出需按《人工智能生成合成内容标识办法》添加标识（文字/音频提示"AI 生成"）。
- 原始录音默认不留存；用户可在设置中开启"保留 7 天用于纠音"。
- 风险事件 24h 人工复核；提供举报入口。

## 6. 评测体系

| 指标 | 方法 | 目标 |
|---|---|---|
| ASR 词错率（中式口音英语） | 500 条标注 | ≤ 10% |
| 首字延迟 P95 | 线上埋点 | ≤ 1.2s |
| 任务完成率 | 场景目标达成 | ≥ 80% |
| 纠错接受率 | 用户复述正确率 | ≥ 65% |
| 安全漏检率 | 红队集 | < 0.1% |
| 主观自然度 MOS | 20 人盲测 | ≥ 4.0 |

## 7. 成本控制

- TTS 固定句缓存（课程句命中率目标 50%）。
- LLM 分级：简单判定走 7B/规则，开放对话走 14B。
- 上下文裁剪：8 轮 + 摘要。
- 免费层每日 3 分钟，Plus 15 分钟，Pro 公平使用（>60 分钟/日限速）。
- 按用户/场景出 token 与音频秒数成本报表。

# 虚拟 AI 伙伴（YiYi / YaYo）设计

> 关联：`openspec/changes/yiyayo-foundation/specs/voice-tutor/spec.md`
> 实现：`services/ai-orchestrator` + LiveKit Agent Worker

## 1. 角色设定

| 角色 | 形象 | 性格 | 适用 |
|---|---|---|---|
| YiYi | 圆润的黄色小生物 | 好奇、爱提问、偶尔"听不懂"请求帮助 | 4–6 岁 |
| YaYo | 蓝色、稍年长 | 幽默、爱挑战、会给小任务 | 7–12 岁 |

设计原则：

1. **不做权威老师**：不评判、不说"你错了"，用"我也许听错了，你是说……？"的方式纠错。
2. **主动求助**：让孩子教它，制造"我比它厉害"的成就感。
3. **短句 + 高重复**：A1 以下每句 ≤ 8 词，核心句型每课重复 ≥ 3 次。
4. **情绪可见**：语气、音效、表情动画与对话内容一致。

## 2. 对话状态机

```
idle → connecting → listening ⇄ thinking → speaking → listening
                        ↑                      │
                        └──── barge-in ────────┘
```

- `listening`：VAD 检测语音起止；端点 300–400ms。
- `thinking`：ASR partial → LLM 流式 → 首句切分。
- `speaking`：TTS 流式播放；检测到用户说话即 barge-in。
- 任意状态超时（> 8s 无输入）→ 主动提示或结束本轮。

## 3. Prompt 架构

四层，优先级从高到低：

1. **安全层（不可覆盖）**：禁止暴力、色情、自伤、诱导线下见面、索取个人信息。
2. **人设层**：名字、性格、说话风格、语言水平约束。
3. **教学层**：本课目标词/句型、当前活动、纠错策略、允许的母语比例。
4. **会话层**：最近 6 轮对话、学习者画像（CEFR、易错音素）、本轮用户输入。

示例（教学层片段）：

```
You are YiYi, a curious little creature who speaks only {target_lang}.
Lesson goal: greet and ask name. Target words: hello, name, nice, meet.
Learner level: Pre-A1. Use max 8 words per sentence.
If the learner makes an error that blocks meaning, restate the correct form
once in your reply, then continue. Never give more than one correction per turn.
If the learner is silent for 8 seconds, ask a simple either/or question.
```

## 4. 学习者模型

| 维度 | 来源 | 用途 |
|---|---|---|
| CEFR 等级 | 课时完成 + 测评 | 控制词汇/语速/句长 |
| 易错音素 | 跟读评分历史 | 定向纠音与复习 |
| 兴趣标签 | 选择的主题/角色 | 对话素材个性化 |
| 专注时长 | 会话时长分布 | 调整课时长度与提醒 |

模型存 PostgreSQL（结构化）+ ClickHouse（行为明细），每次会话结束增量更新。

## 5. 延迟与降级

| 环节 | 正常 | 降级 |
|---|---|---|
| ASR | 流式云端 | 切换备用供应商 → 本地轻量模型（仅关键词） |
| LLM | 流式小模型 | 超 3s 切脚本对话树 |
| TTS | 流式 | 备用供应商 → 预录音频 + 文字 |
| 网络 | WebRTC 32kbps | 16kbps + 关闭视频/动画 |

降级必须对用户可见（"网络有点慢，我们换个方式"），且不丢失进度。

## 6. 内容安全

```
用户语音 → ASR 文本 → 输入过滤（词表 + 分类器 + LLM 审核）
AI 输出 → 输出过滤（同上）→ 才允许 TTS
风险事件 → 立即终止话题 → 安全回应 → 工单 → 24h 人工复核
```

- 儿童模式额外规则：禁止恋爱/暴力/恐怖/政治话题；不主动询问住址、学校、电话。
- 原始音频默认不留存；调试采样需家长同意且 7 天自动删除。
- 监护人可查看对话摘要（脱敏）与风险提示。

## 7. 评测体系

| 指标 | 方法 | 目标 |
|---|---|---|
| ASR 词错率（儿童语音） | 标注集 500 条 | ≤ 12% |
| 首字延迟 P95 | 线上埋点 | ≤ 1.2s |
| 对话任务完成率 | 课时目标达成 | ≥ 80% |
| 纠错接受率 | 用户重复正确表达的比率 | ≥ 60% |
| 安全漏检率 | 红队集 + 人工抽检 | < 0.1% |
| 主观自然度 MOS | 内部 20 人盲测 | ≥ 4.0 |

## 8. 成本优化

- TTS 缓存（固定句命中率目标 40%+）。
- 上下文裁剪：只保留最近 6 轮 + 结构化摘要。
- 分级模型：跟读判定走规则/小模型；开放对话走大模型。
- 会话上限：免费用户每日 5 分钟，订阅用户公平使用（> 60 分钟/日限速）。

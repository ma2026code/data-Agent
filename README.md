# AI 数据分析助手（Data Agent）

> 用自然语言完成企业经营的「问数 → 归因 → 周报」，一个可在本机跑起来的 AI 数据分析师。
> n8n + DeepSeek + Python(pandas) 数据分析服务 + RAG 指标口径知识库。

## 项目背景

中小企业的业务人员做经营分析时普遍面临三个问题：提数依赖数据组排期（平均 2 天）、指标口径不统一（同一指标多个算法）、不会写 SQL。本项目的目标是把"找分析师提数"变成"在聊天窗口里直接问，还能知道为什么"。

## 核心能力

- **自然语言问数**：AI 通过工具调用 Python(pandas) 数据分析服务，按销售额 / 毛利率 / 退货率 / 订单数等指标返回结果。
- **指标归因**：问"为什么下降"时，AI 按地区 / 渠道 / 品类连续取数并对比，给出可能原因。
- **经营周报**：一句话生成【结论】【数据图表】【建议】结构的周报。
- **RAG 口径知识库**：回答"毛利率怎么算"等口径问题时，先检索口径文档再回答，统一口径、降低幻觉。
- **审计留痕**：每次提问记录时间、会话、问题，便于追溯。
- **MCP（设计中）**：把数据查询与口径检索封装为 MCP 工具，作为后续标准化扩展方向。

## 架构

```
用户提问
   ↓
Chat Trigger
   ↓
AI Agent（DeepSeek deepseek-chat）
   ├── 工具 1：HTTP Request Tool → analyst（FastAPI + pandas 数据分析服务）
   ├── 工具 2：Vector Store Question Answer Tool ← In Memory Vector Store（RAG 口径库）
   └── 记忆：Window Buffer Memory
   ↓
回答（表格 + 图表 + 结论）
   ↓
Code 节点：审计记录（时间 / 会话 / 问题）
```

## 技术栈

| 层 | 技术 |
|---|---|
| 工作流编排 | n8n 2.36.8（Docker 自托管） |
| 大模型 | DeepSeek `deepseek-chat` |
| 数据分析服务 | Python 3.11 + FastAPI + pandas |
| 向量检索 | In Memory Vector Store + BAAI/bge-m3（OpenAI 兼容接口） |
| 部署 | Docker Compose（n8n + analyst，MySQL/Qdrant 可选） |

## 目录结构

```
data-agent/
├─ app/                 # Python 数据分析服务（FastAPI + pandas）
│  ├─ app.py
│  ├─ Dockerfile
│  └─ requirements.txt
├─ deploy/              # 一键部署
│  ├─ docker-compose.yml
│  └─ start-n8n.bat
├─ workflows/           # n8n 工作流（可直接导入）
│  ├─ ai-data-analyst-v2.json
│  ├─ metric-glossary-rag.json
│  └─ README.md
├─ data/                # 演示数据与口径文档（自造、可复现）
│  ├─ 演示数据-零售经营数据.csv
│  └─ 口径文档.txt
├─ docs/                # 产品文档
│  ├─ 1、立项建议书.docx
│  ├─ 2、竞品对比表.docx
│  ├─ 3、ROI测算初稿.docx
│  ├─ 产品介绍.docx
│  └─ AI数据分析助手-n8n工作流搭建手册.docx
├─ eval/                # 评测集与评测报告
│  ├─ 评测集-加强版.xlsx
│  ├─ 评测问题集-完整45题.xlsx
│  └─ 评测报告-一页版.docx
└─ screenshots/         # 工作流/对话截图（待补充）
```

## 快速开始

1. **启动服务**（需要 Docker Desktop）：

   ```bash
   cd deploy
   docker compose up -d --build
   ```

   启动后：
   - n8n：http://localhost:5678
   - 数据分析服务：http://localhost:8000/health（返回 `{"status":"ok"}`）

2. **导入工作流**：在 n8n 工作流列表页导入 `workflows/` 下的两个 JSON（详见 `workflows/README.md`）。

3. **配置凭据**：
   - `DeepSeek Chat Model` 节点：填写 DeepSeek API Key；
   - `OpenAI Embeddings` 节点：Base URL 填 `https://api.siliconflow.cn/v1`，模型 `BAAI/bge-m3`，填写硅基流动 API Key。

4. **先入库口径，再对话**：执行 `口径入库（RAG）` 工作流（Inserted > 0），再在 `AI数据分析助手（完整版v2）` 的聊天窗口提问：
   - "华东区 7 月毛利率是多少？"
   - "为什么华东毛利率比华北低？"
   - "生成 7 月经营周报"
   - "毛利率怎么算？"

## 评测结果

| 指标 | 首轮结果（已判 18/20 题） |
|---|---|
| 准确率 | 88.9%（16/18） |
| 合格率（对 + 部分） | 94.4%（17/18） |
| 最强档位 | 口径问答 / 边界 / 多轮 / 一致性 / 精度 ≈ 100% |
| 最弱档位 | 归因分析（1 部分 + 1 错） |

两个典型 bad case 及修复：

1. **"为什么食品毛利率最低"**：Agent 重复调用工具触发 Max iterations → 提示词新增收敛规则（最多 2-3 次工具调用、拿到数据立即总结），maxIterations 10 → 5。
2. **"为什么华东毛利率比华北低"**：首次未给出结论 → 提示词要求"先按地区/渠道/品类拆解，再下结论"。

完整评测集（45 题，含边界/负向/多轮/一致性题）与一页评测报告见 `eval/`。

## 设计取舍

- **为什么让 AI 调 Python 服务，而不是直接生成 SQL/代码**：分析逻辑固定、可测试、可控；模型只负责理解问题、选择参数与解读结果。
- **为什么加 RAG 口径库**：指标口径不统一是业务最大痛点；先检索口径再回答，可统一口径并降低幻觉。
- **为什么选 n8n**：低代码可视化编排，便于快速验证与迭代；同时保留导出 JSON、可版本化的工程属性。
- **当前边界**：单机演示、单数据源；多租户、复杂数据开发不在本期范围（见 PRD 非目标）。

## Roadmap

- [ ] 完成 45 题全量评测与回归，输出终版准确率
- [ ] 行业化（医药 / 制造 / 零售）指标体系与数据适配
- [ ] 多 Agent 协同归因
- [ ] MCP 工具封装与对外服务化
- [ ] 上线部署与权限体系

## 说明

- 演示数据为自行构造的零售经营数据，口径可控、结论可复现；不含任何真实企业或个人数据。
- 本仓库不包含个人简历等敏感文件。

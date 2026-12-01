# n8n 工作流导入说明

本目录包含两个最终版工作流（从 n8n 2.36.8 导出）：

| 文件 | 工作流 | 节点数 | 作用 |
|---|---|---|---|
| `ai-data-analyst-v2.json` | AI数据分析助手-完整版v2 | 9 | 主工作流：聊天问数、归因、周报、RAG 口径检索、审计 |
| `metric-glossary-rag.json` | 口径入库（RAG）-正确版 | 6 | 指标口径写入向量库（只需执行一次） |

## 导入步骤

1. 打开 n8n（http://localhost:5678），进入「工作流 / Workflows」列表。
2. 右上角选择「导入 / Import from File」，依次导入两个 JSON。
3. 打开 `metric-glossary-rag.json` 对应的工作流：
   - 点开 `OpenAI Embeddings` 节点，新建 Credential：Base URL `https://api.siliconflow.cn/v1`，模型 `BAAI/bge-m3`，填写硅基流动 API Key；
   - 执行一次，确认输出中 Inserted 数量 > 0。
4. 打开 `ai-data-analyst-v2.json` 对应的工作流：
   - `DeepSeek Chat Model` 节点填写 DeepSeek API Key，模型 `deepseek-chat`；
   - `OpenAI Embeddings` 节点使用与第 3 步相同的凭据；
   - 在左侧聊天窗口提问测试。

## 注意

- 工具节点（HTTP Request Tool、Vector Store Question Answer Tool）是子节点，不能单独点击执行，需通过 AI Agent 的聊天触发。
- 若未配置 Embeddings 凭据，RAG 相关节点会在执行时报错，属预期。
- 工作流中的 `analyst` 服务地址为容器内地址 `http://analyst:8000/analyze`，浏览器访问请用 `http://localhost:8000`。

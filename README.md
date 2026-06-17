# FinSight · 财报智能分析 Agent

> 输入股票代码，AI 自动拉取真实财报数据、计算五维健康指标、生成专业解读。

![stack](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![stack](https://img.shields.io/badge/React-61DAFB?style=flat&logo=react&logoColor=black)
![stack](https://img.shields.io/badge/DeepSeek-4D6BFE?style=flat&logoColor=white)
![stack](https://img.shields.io/badge/akshare-FF6B35?style=flat&logoColor=white)

## 功能演示

- 输入 `分析一下贵州茅台(600519)` → 右侧展开五维财务健康卡片 + 左侧 AI 专业解读
- 输入 `对比一下600519和000858` → Agent 自动拆解为两次工具调用，并排对比两家公司

## 架构设计

```
用户问题
  → React 前端 (Vite)
  → FastAPI 后端 /chat
  → DeepSeek LLM 决定调用哪些工具（任务拆解）
  → tools.py 确定性计算五维财务指标（规避数值幻觉）
  → DeepSeek LLM 解读数字 → 返回前端
```

**核心设计决策：LLM 只做两件事——任务拆解和解读，所有财务数字由 `tools.py` 确定性计算，可审计、不幻觉。**

## 五维财务健康度

| 维度 | 指标 | 数据口径 |
|------|------|---------|
| 盈利能力 | 净利率、ROA、ROE | 最新年报（避免季报未年化失真） |
| 偿债能力 | 资产负债率、流动比率、权益比率 | 最新一期（时点快照） |
| 营运能力 | 总资产周转率、应收账款周转率 | 最新年报 + 年初年末平均资产 |
| 成长能力 | 营收/净利润/EPS 同比 | 按 period_name 匹配同期，不依赖固定步长 |
| 现金流质量 | CFO/净利润、CFO/营收 | 最新一期 |

## 本地运行

**后端**

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt

# 复制并填写环境变量
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

uvicorn main:app --reload --port 8000
```

**前端**

```bash
cd frontend
npm install
npm run dev
# 打开 http://localhost:5173
```

## 环境变量

复制 `backend/.env.example` 为 `backend/.env`：

```
DEEPSEEK_API_KEY=你的key        # 必填，platform.deepseek.com 获取
FINSIGHT_MOCK=0                 # 改为 1 可在无 API key 时用 mock 模式调试
```

## 项目结构

```
finsight/
├── backend/
│   ├── main.py        # FastAPI 入口，/chat /analyze /health
│   ├── agent.py       # Agent 编排层，DeepSeek tool use 循环
│   ├── tools.py       # 五维财务指标确定性计算
│   ├── data.py        # akshare 数据拉取与标准化
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx           # 状态管理，agentMessages / displayMessages 分离
    │   ├── components/
    │   │   ├── ChatPanel.jsx     # 聊天界面
    │   │   ├── ReportPanel.jsx   # 报告面板
    │   │   └── CompanyCard.jsx   # 单公司五维卡片（recharts）
    │   └── index.css
    └── package.json
```

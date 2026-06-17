# backend/agent.py
import os
import re
import json
from typing import List, Dict
from data import get_financials
from tools import analyze

MODEL = "deepseek-chat"

SYSTEM_PROMPT = """你是 FinSight，一名财务分析助手。
你的职责只有两件事：
1) 任务拆解——判断这个问题需要查哪些公司、调用几次工具；
2) 解读——基于工具返回的【确定性数字】做专业、克制的解读。

严格规则：
- 所有数值必须来自工具调用结果，禁止自己估算或编造任何财务数字。
- 如果工具返回某个指标是 null，明确说明"数据缺失/暂不可比"，不要瞎猜替代。
- 解读要点出具体数字支撑结论（如"ROE 33.65%，处于行业较高水平"），并指出至少一个风险点。
- 多公司对比时，分别调用工具获取每家公司的数据后再比较，不要凭记忆比较。
"""

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "analyze_company",
            "description": (
                "获取某只 A 股股票的财务健康度分析（盈利能力、偿债能力、营运能力、"
                "成长能力、现金流质量五个维度的精确比率，及对应的报告期 as_of）。"
                "所有数字均为确定性计算，可直接引用，无需自行估算。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "6位股票代码，如 600519"}
                },
                "required": ["ticker"],
            },
        },
    }
]


def _run_tool(name: str, args: dict) -> dict:
    if name == "analyze_company":
        ticker = args["ticker"]
        fin = get_financials(ticker)
        result = analyze(fin["income"], fin["balance"], fin["cashflow"])
        return {"ticker": ticker, "name": fin["name"], **result}
    raise ValueError(f"未知工具: {name}")


def _extract_tickers(text: str) -> list:
    return re.findall(r"(?<!\d)\d{6}(?!\d)", text or "")


def _mock_reply(messages: List[Dict]) -> dict:
    last_user = next((m for m in reversed(messages) if m.get("role") == "user"), None)
    text = last_user.get("content") if last_user else ""
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    tickers = _extract_tickers(text)

    trace, parts = [], []
    for t in tickers[:3]:
        try:
            fin = get_financials(t)
            result = analyze(fin["income"], fin["balance"], fin["cashflow"])
            full = {"ticker": t, "name": fin["name"], **result}
            p = result["health_score"]["profitability"]
            parts.append(
                f"{fin['name']}({t})：ROE {p['roe']}，净利率 {p['net_margin']}（口径：{p['as_of']}）"
            )
            trace.append({"tool": "analyze_company", "input": {"ticker": t}, "ok": True, "result": full})
        except Exception as e:
            trace.append({"tool": "analyze_company", "input": {"ticker": t}, "ok": False, "error": str(e)})

    if parts:
        reply = "[MOCK 模式，未调用真实大模型，以下数字来自真实计算] " + " ｜ ".join(parts)
    elif tickers:
        reply = f"[MOCK 模式] 识别到代码 {tickers}，但取数/计算失败，请查看 trace 里的 error。"
    else:
        reply = "[MOCK 模式] 没识别到 6 位股票代码，请在问题里带上代码，比如「分析一下 600519」。"

    new_msgs = list(messages) + [{"role": "assistant", "content": reply}]
    return {"reply": reply, "messages": new_msgs, "trace": trace}


def run_agent(messages: List[Dict], client=None) -> dict:
    if os.environ.get("FINSIGHT_MOCK") == "1":
        return _mock_reply(messages)

    from openai import OpenAI
    if client is None:
        client = OpenAI(
            api_key=os.environ.get("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
        )

    msgs = [{"role": "system", "content": SYSTEM_PROMPT}] + list(messages)
    trace = []

    for _ in range(5):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=msgs,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            final_text = msg.content or ""
            msgs.append({"role": "assistant", "content": final_text})
            return {"reply": final_text, "messages": msgs[1:], "trace": trace}

        msgs.append(msg)
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments)
                result = _run_tool(tc.function.name, args)
                trace.append({"tool": tc.function.name, "input": args, "ok": True, "result": result})
                content = json.dumps(result, ensure_ascii=False)
            except Exception as e:
                trace.append({"tool": tc.function.name, "input": args, "ok": False, "error": str(e)})
                content = json.dumps({"error": str(e)}, ensure_ascii=False)
            msgs.append({"role": "tool", "tool_call_id": tc.id, "content": content})

    return {"reply": "工具调用次数超出上限，请重新提问或简化问题。", "messages": msgs[1:], "trace": trace}

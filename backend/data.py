# backend/data.py
# 财报数据层：用 akshare 拉东方财富三大报表，映射成 tools.py 需要的干净结构。
# 对外主入口：get_financials(ticker) -> {"income": [...], "balance": [...], "cashflow": [...]}
import math
import pandas as pd

# 需要的字段： 东方财富原始列名 -> 干净字段名
INCOME_MAP = {
    "REPORT_DATE": "report_date", "REPORT_DATE_NAME": "period_name",
    "TOTAL_OPERATE_INCOME": "revenue",            # 营业总收入
    "OPERATE_COST": "cost_of_revenue",            # 营业成本
    "OPERATE_PROFIT": "operating_profit",         # 营业利润
    "TOTAL_PROFIT": "total_profit",               # 利润总额
    "NETPROFIT": "net_profit",                    # 净利润
    "PARENT_NETPROFIT": "net_profit_parent",      # 归母净利润
    "DEDUCT_PARENT_NETPROFIT": "net_profit_deducted",  # 扣非归母
    "BASIC_EPS": "eps_basic",
}
BALANCE_MAP = {
    "REPORT_DATE": "report_date", "REPORT_DATE_NAME": "period_name",
    "TOTAL_ASSETS": "total_assets",
    "TOTAL_CURRENT_ASSETS": "current_assets",
    "TOTAL_NONCURRENT_ASSETS": "noncurrent_assets",
    "MONETARYFUNDS": "cash",                      # 货币资金
    "INVENTORY": "inventory",
    "ACCOUNTS_RECE": "accounts_receivable",       # 应收账款
    "TOTAL_LIABILITIES": "total_liabilities",
    "TOTAL_CURRENT_LIAB": "current_liabilities",
    "TOTAL_NONCURRENT_LIAB": "noncurrent_liabilities",
    "TOTAL_EQUITY": "total_equity",
    "TOTAL_PARENT_EQUITY": "equity_parent",       # 归母股东权益
}
CASHFLOW_MAP = {
    "REPORT_DATE": "report_date", "REPORT_DATE_NAME": "period_name",
    "NETCASH_OPERATE": "operating_cf",            # 经营活动现金流净额
    "NETCASH_INVEST": "investing_cf",             # 投资活动现金流净额
    "NETCASH_FINANCE": "financing_cf",            # 筹资活动现金流净额
}

def _to_em_symbol(ticker: str) -> str:
    """600519 -> SH600519；000001 -> SZ000001；北交所 -> BJ"""
    t = ticker.strip().upper()
    if t.startswith(("SH", "SZ", "BJ")):
        return t
    if t.startswith("6"):           return "SH" + t
    if t.startswith(("0", "3")):    return "SZ" + t
    if t.startswith(("4", "8")):    return "BJ" + t
    return "SH" + t

def _clean(df: pd.DataFrame, mapping: dict, limit: int) -> list:
    """选列 -> 改名 -> 日期标准化 -> 数值化 -> NaN转None -> 最新在前取最近 limit 期"""
    cols = [c for c in mapping if c in df.columns]
    out = df[cols].rename(columns={c: mapping[c] for c in cols}).copy()
    out["report_date"] = pd.to_datetime(out["report_date"]).dt.strftime("%Y-%m-%d")
    for c in out.columns:
        if c not in ("report_date", "period_name"):
            out[c] = pd.to_numeric(out[c], errors="coerce")
    out = out.sort_values("report_date", ascending=False).head(limit)
    records = out.to_dict("records")
    for r in records:
        for k, v in r.items():
            if isinstance(v, float) and math.isnan(v):
                r[k] = None
    return records

def get_financials(ticker: str, limit: int = 16) -> dict:
    """主入口：拉三张表并标准化。limit 控制取最近多少期（含季度），够算同比和画趋势。"""
    import akshare as ak   # 懒加载：只有真正取数时才需要联网
    sym = _to_em_symbol(ticker)
    inc = ak.stock_profit_sheet_by_report_em(symbol=sym)
    bal = ak.stock_balance_sheet_by_report_em(symbol=sym)
    cf  = ak.stock_cash_flow_sheet_by_report_em(symbol=sym)
    name = str(inc["SECURITY_NAME_ABBR"].iloc[0]) if "SECURITY_NAME_ABBR" in inc.columns else ticker
    return {
        "ticker": ticker, "name": name,
        "income":   _clean(inc, INCOME_MAP,  limit),
        "balance":  _clean(bal, BALANCE_MAP, limit),
        "cashflow": _clean(cf,  CASHFLOW_MAP, limit),
    }

if __name__ == "__main__":
    # 测试股票：贵州茅台 600519
    stock = "600519"
    print(f"正在拉取股票 {stock} 财务数据...\n")
    all_data = get_financials(stock, periods=3)

    print("===== 利润表 =====")
    for item in all_data["profit"]:
        print(item)

    print("\n===== 资产负债表 =====")
    for item in all_data["balance"]:
        print(item)
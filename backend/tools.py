"""
Financial analysis layer.
analyze(income, balance, cashflow) -> dict with health_score + growth metrics.

设计要点（修复说明）：
1. 盈利能力 / 营运能力 用「最新年报」作主口径——这两类指标的分子是全年流量
   （净利润、营收），如果直接用最新一期（可能是单季累计报告），未年化会
   严重失真（比如 Q1 净利润/全年权益 → ROE 被低估 3 倍多）。
2. 偿债能力用「最新可获得的一期」——资产负债表是时点快照，不存在"年化"
   问题，用最新的反而最能反映当前状态。
3. 同比改成按 period_name 解析年份+类型匹配（而非硬编码"往前数4条"），
   避免某一期数据缺失/延迟披露时错位。
4. 所有比率统一为小数形式（如 0.0634 = 6.34%），不再有的用小数、有的用
   百分点的混用——前端统一 *100 显示百分号即可，避免後续接口/前端对不上。
5. 每个维度加 as_of 字段，标注这个数字到底基于哪一期——可审计性的关键。
"""
from typing import Optional, List, Dict


def _get(record: dict, key: str) -> Optional[float]:
    v = record.get(key)
    return float(v) if v is not None else None


def _safe_div(a, b) -> Optional[float]:
    try:
        if a is None or b is None or b == 0:
            return None
        return round(a / b, 4)
    except Exception:
        return None


def _parse_period(name: str):
    """'2025年报' -> (2025, '年报')；用于同比匹配和挑选年报"""
    if not name or len(name) < 5:
        return (None, None)
    try:
        return (int(name[:4]), name[4:])
    except Exception:
        return (None, name[4:])


def _pick_annual(records: List[Dict]) -> Dict:
    """从已按日期降序排列的记录里找最新一份年报；没有年报就退回最新一期"""
    for r in records:
        _, ptype = _parse_period(r.get("period_name", ""))
        if ptype == "年报":
            return r
    return records[0] if records else {}


def _match_by_date(records: List[Dict], report_date) -> Optional[Dict]:
    for r in records:
        if r.get("report_date") == report_date:
            return r
    return None


def _find_same_period_last_year(records: List[Dict], anchor: Dict) -> Optional[Dict]:
    ay, at = _parse_period(anchor.get("period_name", ""))
    if ay is None:
        return None
    for r in records:
        ry, rt = _parse_period(r.get("period_name", ""))
        if ry == ay - 1 and rt == at:
            return r
    return None


def _yoy(curr, prev) -> Optional[float]:
    """同比增速，返回小数形式（0.0634 = 6.34%），与其他比率单位一致"""
    if curr is None or prev is None or prev == 0:
        return None
    return round((curr - prev) / abs(prev), 4)


# ── five health dimensions ────────────────────────────────────────────────────

def _profitability(inc: List[Dict], bal: List[Dict]) -> dict:
    """用最新年报作主口径：净利润/营收是全年流量，年报最有可比性"""
    i0 = _pick_annual(inc) if inc else {}
    b0 = _match_by_date(bal, i0.get("report_date")) or (bal[0] if bal else {})
    revenue      = _get(i0, "revenue")
    net_profit   = _get(i0, "net_profit_parent")
    total_assets = _get(b0, "total_assets")
    equity       = _get(b0, "equity_parent")
    return {
        "net_margin": _safe_div(net_profit, revenue),
        "roa":        _safe_div(net_profit, total_assets),
        "roe":        _safe_div(net_profit, equity),
        "as_of":      i0.get("period_name"),
    }


def _solvency(bal: List[Dict]) -> dict:
    """偿债能力用最新可获得的一期——资产负债表是时点快照，越新越能反映现状"""
    b0 = bal[0] if bal else {}
    total_assets   = _get(b0, "total_assets")
    total_liab     = _get(b0, "total_liabilities")
    current_assets = _get(b0, "current_assets")
    current_liab   = _get(b0, "current_liabilities")
    equity         = _get(b0, "total_equity")
    return {
        "debt_ratio":    _safe_div(total_liab, total_assets),
        "current_ratio": _safe_div(current_assets, current_liab),
        "equity_ratio":  _safe_div(equity, total_assets),
        "as_of":         b0.get("period_name"),
    }


def _operations(inc: List[Dict], bal: List[Dict]) -> dict:
    """周转率同样用最新年报口径，分母用「年初+年末」平均资产/应收，避免被单季资产负债表拖偏"""
    i0 = _pick_annual(inc) if inc else {}
    b0 = _match_by_date(bal, i0.get("report_date")) or (bal[0] if bal else {})
    prior_annual = None
    for r in inc:
        if r.get("report_date") != i0.get("report_date"):
            _, ptype = _parse_period(r.get("period_name", ""))
            if ptype == "年报":
                prior_annual = r
                break
    b1 = _match_by_date(bal, prior_annual.get("report_date")) if prior_annual else None

    revenue = _get(i0, "revenue")
    a0, a1 = _get(b0, "total_assets"), (_get(b1, "total_assets") if b1 else None)
    avg_assets = (a0 + a1) / 2 if (a0 is not None and a1 is not None) else a0

    ar0 = _get(b0, "accounts_receivable")
    ar1 = _get(b1, "accounts_receivable") if b1 else None
    avg_ar = (ar0 + ar1) / 2 if (ar0 is not None and ar1 is not None) else ar0

    return {
        "asset_turnover": _safe_div(revenue, avg_assets),
        "ar_turnover":    _safe_div(revenue, avg_ar),
        "as_of":          i0.get("period_name"),
    }


def _growth(inc: List[Dict]) -> dict:
    """最新一期 vs 去年同期同类型报告，用 period_name 解析匹配，不依赖固定步长"""
    if not inc:
        return {"revenue_yoy": None, "net_profit_yoy": None, "eps_yoy": None, "as_of": None}
    anchor = inc[0]
    prev = _find_same_period_last_year(inc, anchor)
    if prev is None:
        return {"revenue_yoy": None, "net_profit_yoy": None, "eps_yoy": None,
                "as_of": anchor.get("period_name")}
    return {
        "revenue_yoy":    _yoy(_get(anchor, "revenue"), _get(prev, "revenue")),
        "net_profit_yoy": _yoy(_get(anchor, "net_profit_parent"), _get(prev, "net_profit_parent")),
        "eps_yoy":        _yoy(_get(anchor, "eps_basic"), _get(prev, "eps_basic")),
        "as_of":          anchor.get("period_name"),
    }


def _cashflow_quality(inc: List[Dict], cf: List[Dict]) -> dict:
    """现金流质量是同期两个流量的比值，不存在年化问题，直接用最新一期"""
    i0 = inc[0] if inc else {}
    c0 = cf[0] if cf else {}
    net_profit = _get(i0, "net_profit_parent")
    cfo        = _get(c0, "operating_cf")
    revenue    = _get(i0, "revenue")
    return {
        "cfo_to_net_profit": _safe_div(cfo, net_profit),
        "cfo_to_revenue":    _safe_div(cfo, revenue),
        "cfo":               cfo,
        "as_of":             c0.get("period_name"),
    }


# ── public entry point ────────────────────────────────────────────────────────

def analyze(income: List[Dict], balance: List[Dict], cashflow: List[Dict]) -> dict:
    return {
        "health_score": {
            "profitability": _profitability(income, balance),
            "solvency":      _solvency(balance),
            "operations":    _operations(income, balance),
            "growth":        _growth(income),
            "cashflow":      _cashflow_quality(income, cashflow),
        }
    }

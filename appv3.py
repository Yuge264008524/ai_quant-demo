"""
量化回测网页
运行前安装依赖：
    pip install streamlit pandas numpy yfinance baostock openai plotly
启动：
    streamlit run appv3.py

可选：在 .streamlit/secrets.toml 中配置
    DEEPSEEK_API_KEY = "你的 Key"
也可以在侧边栏临时输入 API Key。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="量化回测工作站",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


APP_CSS = """
<style>
    :root {
        --ink: #172033;
        --muted: #667085;
        --accent: #d92d20;
        --accent-dark: #b42318;
        --paper: #ffffff;
        --canvas: #f5f6f8;
        --line: #e4e7ec;
    }

    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI",
                     "Microsoft YaHei", sans-serif;
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 92% 0%, rgba(217, 45, 32, 0.07), transparent 27rem),
            var(--canvas);
    }

    [data-testid="stHeader"] {
        background: rgba(245, 246, 248, 0.85);
    }

    [data-testid="stSidebar"] {
        background: #111827;
        border-right: 1px solid #273244;
    }

    [data-testid="stSidebar"] * {
        color: #edf2f7;
    }

    [data-testid="stSidebar"] input {
        color: #172033 !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] * {
        color: #172033 !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: #344054;
    }

    [data-testid="stSidebar"] .stCaption,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #aeb8c7 !important;
    }

    .block-container {
        max-width: 1280px;
        padding-top: 2.2rem;
        padding-bottom: 4rem;
    }

    .hero {
        position: relative;
        overflow: hidden;
        padding: 2rem 2.2rem;
        margin-bottom: 1.3rem;
        color: #ffffff;
        border-radius: 22px;
        background:
            linear-gradient(115deg, rgba(17, 24, 39, 0.98), rgba(39, 49, 70, 0.95)),
            #111827;
        box-shadow: 0 18px 46px rgba(16, 24, 40, 0.16);
    }

    .hero::after {
        content: "";
        position: absolute;
        width: 18rem;
        height: 18rem;
        right: -6rem;
        top: -8rem;
        border-radius: 50%;
        background: rgba(217, 45, 32, 0.34);
        filter: blur(6px);
    }

    .hero-kicker {
        position: relative;
        z-index: 1;
        margin-bottom: 0.55rem;
        color: #ffb4ab;
        font-size: 0.78rem;
        font-weight: 750;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }

    .hero h1 {
        position: relative;
        z-index: 1;
        margin: 0;
        font-size: clamp(1.8rem, 4vw, 3rem);
        line-height: 1.12;
        letter-spacing: -0.035em;
    }

    .hero p {
        position: relative;
        z-index: 1;
        max-width: 760px;
        margin: 0.8rem 0 0;
        color: #cbd5e1;
        font-size: 1rem;
        line-height: 1.7;
    }

    .section-label {
        margin: 0.35rem 0 0.25rem;
        color: var(--muted);
        font-size: 0.76rem;
        font-weight: 750;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    div[data-testid="stMetric"] {
        min-height: 128px;
        padding: 1.15rem 1.25rem;
        border: 1px solid var(--line);
        border-radius: 17px;
        background: var(--paper);
        box-shadow: 0 8px 24px rgba(16, 24, 40, 0.06);
    }

    div[data-testid="stMetricLabel"] {
        color: var(--muted);
        font-size: 0.9rem;
    }

    div[data-testid="stMetricValue"] {
        color: var(--ink);
        font-weight: 760;
        letter-spacing: -0.03em;
    }

    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        min-height: 3rem;
        color: #ffffff;
        border: 1px solid var(--accent);
        border-radius: 12px;
        background: var(--accent);
        font-weight: 720;
        box-shadow: 0 7px 18px rgba(217, 45, 32, 0.2);
    }

    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {
        color: #ffffff;
        border-color: var(--accent-dark);
        background: var(--accent-dark);
    }

    div[data-testid="stForm"] {
        padding: 1.2rem;
        border: 1px solid var(--line);
        border-radius: 17px;
        background: var(--paper);
        box-shadow: 0 8px 24px rgba(16, 24, 40, 0.05);
    }

    div[data-testid="stAlert"] {
        border-radius: 14px;
    }

    @media (max-width: 700px) {
        .block-container {
            padding-top: 1rem;
        }
        .hero {
            padding: 1.45rem;
            border-radius: 17px;
        }
    }
</style>
"""


COMMON_A_SHARE_ALIASES = {
    "贵州茅台": "600519",
    "五粮液": "000858",
    "宁德时代": "300750",
    "比亚迪": "002594",
    "中国平安": "601318",
    "招商银行": "600036",
    "平安银行": "000001",
    "工商银行": "601398",
    "中国银行": "601988",
    "农业银行": "601288",
    "建设银行": "601939",
    "美的集团": "000333",
    "格力电器": "000651",
    "东方财富": "300059",
    "隆基绿能": "601012",
    "中芯国际": "688981",
    "药明康德": "603259",
    "海康威视": "002415",
}


DEFAULT_INVESTMENT_STRATEGY = "如果股票连续三天上涨，我就全仓买入"

DEEPSEEK_SYSTEM_PROMPT = """你是一个金融防坑合规助手。你绝对不能提供任何具体的买入、卖出、调仓等操作建议（严禁出现“分批买入”、“逢低吸纳”、“建议清仓”等词汇）。
你的任务只有两个：
1. 结合用户输入的大白话策略和回测数据，客观解释数字背后的风险；
2. 提醒用户敬畏市场。
如果用户的策略听起来像追涨杀跌，用大白话警告他历史上这种操作的惨痛后果。如果用户问怎么操作，一律回答“本系统仅提供历史回测参考，不构成任何投资建议”。"""


def friendly_network_error(exc: Exception) -> str:
    """把网络/接口异常转换成不泄露敏感信息的友好提示。"""
    message = str(exc).lower()
    if any(word in message for word in ("401", "authentication", "unauthorized", "invalid api key")):
        return "API Key 无效或没有调用权限"
    if any(word in message for word in ("429", "rate limit", "too many requests")):
        return "接口请求过于频繁，请稍后再试"
    if any(
        word in message
        for word in (
            "connection",
            "connect",
            "timeout",
            "timed out",
            "network",
            "proxy",
            "ssl",
            "dns",
            "remote end closed",
        )
    ):
        return "网络连接失败或接口暂时不可用"
    if any(word in message for word in ("not found", "no data", "empty", "delisted")):
        return "没有查到该代码的有效行情"
    return "数据服务暂时不可用"


def get_secret_api_key() -> str:
    """读取 st.secrets；没有 secrets 文件时安全返回空字符串。"""
    try:
        value = st.secrets.get("DEEPSEEK_API_KEY", "")
    except Exception:
        value = ""
    return str(value or "").strip()


def parse_a_share_code(value: str) -> str | None:
    text = value.strip().upper().replace(" ", "")
    code_match = re.fullmatch(r"(?:(SH|SZ|BJ)\.?)?(\d{6})(?:\.(?:SS|SZ|BJ))?", text)
    if not code_match:
        return None
    return code_match.group(2)


def baostock_symbol_for_a_share(code: str) -> str:
    if code.startswith(("6", "5", "9")):
        return f"sh.{code}"
    if code.startswith(("4", "8")):
        raise ValueError("BaoStock 暂不支持北交所代码")
    if code.startswith(("0", "1", "2", "3")):
        return f"sz.{code}"
    raise ValueError("无法识别该 A 股代码所属市场")


def contains_chinese(value: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff]", value))


def resolve_a_share(query: str) -> tuple[str | None, str, str | None]:
    """
    返回 (六位代码, 显示名称, 错误提示)。
    代码无需额外网络请求；中文名称优先查常用别名，再查 BaoStock 证券资料。
    """
    code = parse_a_share_code(query)
    if code:
        return code, query.strip(), None

    compact_name = query.strip().replace(" ", "")
    if compact_name in COMMON_A_SHARE_ALIASES:
        return COMMON_A_SHARE_ALIASES[compact_name], compact_name, None

    if not contains_chinese(compact_name):
        return None, query.strip(), None

    try:
        import baostock as bs

        login_result = bs.login()
        if login_result.error_code != "0":
            raise RuntimeError(f"BaoStock 登录失败：{login_result.error_msg}")

        try:
            result = bs.query_stock_basic(code_name=compact_name)
            if result.error_code != "0":
                raise RuntimeError(f"BaoStock 名称查询失败：{result.error_msg}")
            rows = []
            while result.next():
                rows.append(result.get_row_data())
        finally:
            try:
                bs.logout()
            except Exception:
                pass

        if not rows:
            return None, query.strip(), "BaoStock 未找到与该名称匹配的 A 股"

        stock_list = pd.DataFrame(rows, columns=result.fields)
        stock_list["code_name"] = (
            stock_list["code_name"].astype(str).str.replace(" ", "", regex=False)
        )
        stock_list = stock_list[
            stock_list["code"].astype(str).str.match(
                r"^(?:sh\.(?:5|6|9)|sz\.(?:0|1|2|3))", na=False
            )
        ]
        exact = stock_list.loc[stock_list["code_name"] == compact_name]
        if exact.empty:
            partial = stock_list.loc[
                stock_list["code_name"].str.contains(compact_name, regex=False)
            ]
        else:
            partial = exact

        if partial.empty:
            return None, query.strip(), "BaoStock 未找到与该名称匹配的 A 股"

        row = partial.iloc[0]
        resolved_code = str(row["code"]).split(".", maxsplit=1)[-1].zfill(6)
        return resolved_code, str(row["code_name"]), None
    except Exception as exc:
        return None, query.strip(), friendly_network_error(exc)


def standardize_frame(data: pd.DataFrame) -> pd.DataFrame:
    """统一为 Date 索引及 OHLCV 列，并清理无效行情。"""
    required = {"Date", "Close"}
    if not required.issubset(data.columns):
        raise ValueError("行情数据缺少日期或收盘价字段")

    frame = data.copy()
    frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
    for column in ("Open", "High", "Low", "Close", "Volume"):
        if column not in frame.columns:
            frame[column] = np.nan
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame = (
        frame.loc[:, ["Date", "Open", "High", "Low", "Close", "Volume"]]
        .dropna(subset=["Date", "Close"])
        .drop_duplicates(subset=["Date"], keep="last")
        .sort_values("Date")
        .set_index("Date")
    )
    frame = frame[(frame["Close"] > 0) & np.isfinite(frame["Close"])]
    frame[["Open", "High", "Low"]] = frame[["Open", "High", "Low"]].ffill().bfill()
    frame["Volume"] = frame["Volume"].fillna(0).clip(lower=0)

    if len(frame) < 20:
        raise ValueError("有效日线数据不足 20 个交易日")
    return frame


def fetch_from_baostock(code: str, start: date, end: date) -> pd.DataFrame:
    """获取 A 股前复权日线，并转换为项目统一的 OHLCV DataFrame。"""
    logged_in = False
    try:
        import baostock as bs

        symbol = baostock_symbol_for_a_share(code)
        login_result = bs.login()
        if login_result.error_code != "0":
            raise RuntimeError(f"BaoStock 登录失败：{login_result.error_msg}")
        logged_in = True

        result = bs.query_history_k_data_plus(
            symbol,
            "date,open,high,low,close,volume",
            start_date=start.isoformat(),
            end_date=end.isoformat(),
            frequency="d",
            adjustflag="2",
        )
        if result.error_code != "0":
            raise RuntimeError(f"BaoStock 行情查询失败：{result.error_msg}")

        rows = []
        while result.next():
            rows.append(result.get_row_data())
        if not rows:
            raise ValueError("BaoStock 返回空数据")

        frame = pd.DataFrame(rows, columns=result.fields).rename(
            columns={
                "date": "Date",
                "open": "Open",
                "high": "High",
                "low": "Low",
                "close": "Close",
                "volume": "Volume",
            }
        )
        frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
        for column in ("Open", "High", "Low", "Close", "Volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce").astype(float)

        standardized = standardize_frame(frame)
        standardized[["Open", "High", "Low", "Close", "Volume"]] = standardized[
            ["Open", "High", "Low", "Close", "Volume"]
        ].astype(float)
        return standardized
    except Exception as exc:
        raise RuntimeError(friendly_network_error(exc)) from exc
    finally:
        if logged_in:
            try:
                import baostock as bs

                bs.logout()
            except Exception:
                pass


def fetch_from_yfinance(symbol: str, start: date, end: date) -> pd.DataFrame:
    try:
        import yfinance as yf

        # yfinance 的 end 是排他的，加一天以包含用户期望的截止日期。
        raw = yf.Ticker(symbol).history(
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),
            interval="1d",
            auto_adjust=True,
            actions=False,
            timeout=18,
        )
        if raw is None or raw.empty:
            raise ValueError("Yahoo Finance 返回空数据")

        frame = raw.reset_index()
        if "Datetime" in frame.columns:
            frame = frame.rename(columns={"Datetime": "Date"})
        return standardize_frame(frame)
    except Exception as exc:
        raise RuntimeError(friendly_network_error(exc)) from exc


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_real_market_data(query: str, start_iso: str, end_iso: str) -> dict[str, Any]:
    """
    真实数据获取入口。
    A 股走 BaoStock；其他标的直接走 Yahoo Finance。
    网络请求均在独立 try/except 中处理。
    """
    start = date.fromisoformat(start_iso)
    end = date.fromisoformat(end_iso)
    warnings: list[str] = []
    code, resolved_name, resolve_error = resolve_a_share(query)

    if resolve_error:
        warnings.append(f"名称解析提示：{resolve_error}")

    if code:
        display_symbol = code
        display_name = resolved_name or code
        try:
            frame = fetch_from_baostock(code, start, end)
            return {
                "frame": frame,
                "source": "BaoStock（前复权）",
                "symbol": display_symbol,
                "display_name": display_name,
                "warnings": warnings,
            }
        except Exception as first_error:
            warnings.append(f"BaoStock 获取失败：{first_error}")
            raise RuntimeError("；".join(warnings)) from first_error

    if contains_chinese(query):
        reason = resolve_error or "未能解析该 A 股名称"
        warnings.append(reason)
        raise RuntimeError("；".join(warnings))

    symbol = query.strip().upper()
    if not symbol:
        raise ValueError("请输入股票名称或代码")

    try:
        frame = fetch_from_yfinance(symbol, start, end)
        return {
            "frame": frame,
            "source": "Yahoo Finance（复权）",
            "symbol": symbol,
            "display_name": symbol,
            "warnings": warnings,
        }
    except Exception as exc:
        warnings.append(f"Yahoo Finance 获取失败：{exc}")
        raise RuntimeError("；".join(warnings)) from exc


def make_local_demo_data(query: str, start: date, end: date) -> pd.DataFrame:
    """
    仅在真实数据不可用时使用的确定性本地样本。
    不使用随机数，且界面会明确标注“非真实行情”。
    """
    dates = pd.bdate_range(start=start, end=end)
    if len(dates) < 20:
        return pd.DataFrame()

    # 根据输入生成稳定的基准价格和趋势，仅用于保证离线演示可用。
    digest = hashlib.sha256(query.strip().encode("utf-8")).hexdigest()
    base_price = 60.0 + (int(digest[:4], 16) % 160)
    drift = ((int(digest[4:6], 16) % 11) - 4) / 100000

    t = np.arange(len(dates), dtype=float)
    cycle = (
        0.105 * np.sin(2 * math.pi * t / 83)
        + 0.040 * np.sin(2 * math.pi * t / 29)
    )
    close = base_price * np.exp(drift * t + cycle)
    close = np.maximum(close, 1.0)

    open_price = close * (1 + 0.004 * np.sin(2 * math.pi * t / 7))
    high = np.maximum(open_price, close) * 1.012
    low = np.minimum(open_price, close) * 0.988
    volume = 900_000 + (np.sin(2 * math.pi * t / 17) + 1.2) * 420_000

    return pd.DataFrame(
        {
            "Open": open_price,
            "High": high,
            "Low": low,
            "Close": close,
            "Volume": volume.astype(np.int64),
        },
        index=pd.DatetimeIndex(dates, name="Date"),
    )


def calculate_backtest(frame: pd.DataFrame) -> dict[str, Any]:
    prices = frame["Close"].astype(float).copy()
    net_value = prices / prices.iloc[0]
    running_peak = net_value.cummax()
    drawdown = net_value / running_peak - 1.0

    return {
        "net_value": net_value,
        "drawdown": drawdown,
        "total_return": float(net_value.iloc[-1] - 1.0),
        "max_drawdown": float(drawdown.min()),
        "start_price": float(prices.iloc[0]),
        "end_price": float(prices.iloc[-1]),
        "start_date": prices.index[0].date(),
        "end_date": prices.index[-1].date(),
        "observations": int(len(prices)),
    }


def clamp_report(text: str, limit: int = 150) -> str:
    cleaned = re.sub(r"[#*`>]+", "", str(text))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = re.sub(r"^(防坑报告|风险报告|报告)\s*[：:]\s*", "", cleaned)
    if len(cleaned) <= limit:
        return cleaned

    clipped = cleaned[:limit]
    last_punctuation = max(clipped.rfind(mark) for mark in "。！？；")
    if last_punctuation >= 80:
        return clipped[: last_punctuation + 1]
    return clipped[: limit - 1].rstrip("，、 ") + "…"


def build_rule_based_warning(result: dict[str, Any], strategy: str = "") -> str:
    total_return = result["total_return"] * 100
    max_drawdown = abs(result["max_drawdown"]) * 100

    chase_terms = ("连续上涨", "连续三天上涨", "追涨", "全仓", "满仓", "大涨后")
    if any(term in strategy for term in chase_terms):
        start = "这类在上涨后重仓参与的思路，历史上常遇到行情反转后的深度回撤。"
    elif total_return >= 15 and max_drawdown >= 20:
        start = f"回测收益为{total_return:.2f}%，但期间回撤也很深。"
    elif total_return >= 0:
        start = f"回测收益为{total_return:.2f}%，但中途波动才是真实考验。"
    else:
        start = f"回测收益为{total_return:.2f}%，这段区间整体亏损。"

    if max_drawdown >= 25:
        risk = f"最大回撤为{max_drawdown:.2f}%，意味着从高点曾承受很深亏损。"
    elif max_drawdown >= 12:
        risk = f"最大回撤为{max_drawdown:.2f}%，说明持有过程并不平稳。"
    else:
        risk = f"最大回撤为{max_drawdown:.2f}%，也不代表未来风险很小。"

    return clamp_report(start + risk + "历史回测不等于未来表现，请敬畏市场。")


def generate_ai_warning(
    result: dict[str, Any],
    strategy: str,
    display_name: str,
    source: str,
    api_key: str,
    model: str,
) -> tuple[str | None, str | None]:
    """调用 DeepSeek。返回 (报告, 友好错误)；任何 API 异常都不会向页面抛出。"""
    if not api_key:
        return None, "未提供 DeepSeek API Key"

    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com",
            timeout=30.0,
            max_retries=1,
        )
        backtest_packet = {
            "用户策略": strategy,
            "股票": display_name,
            "数据来源": source,
            "回测区间": f"{result['start_date']} 至 {result['end_date']}",
            "总收益率": f"{result['total_return']:.2%}",
            "最大回撤": f"{result['max_drawdown']:.2%}",
            "期初价格": f"{result['start_price']:.2f}",
            "期末价格": f"{result['end_price']:.2f}",
            "交易日数": result["observations"],
        }
        prompt = f"""
请结合用户策略和回测数据，客观解释数字背后的风险，并提醒用户敬畏市场。
只输出一段不超过150个汉字的大白话，不要标题、列表或Markdown；
必须提到用户策略、回测收益率和最大回撤；不得承诺未来收益。

以下是需要分析的数据包：
{json.dumps(backtest_packet, ensure_ascii=False, indent=2)}
""".strip()

        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": DEEPSEEK_SYSTEM_PROMPT,
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=260,
        )
        content = response.choices[0].message.content if response.choices else None
        if not content or not str(content).strip():
            return None, "DeepSeek 返回了空内容"
        return clamp_report(str(content)), None
    except ImportError:
        return None, "未安装 openai 库，请先执行 pip install openai"
    except Exception as exc:
        return None, friendly_network_error(exc)


def plot_fund_curve(frame: pd.DataFrame, result: dict[str, Any], display_name: str) -> None:
    net_value = result["net_value"]
    try:
        import plotly.graph_objects as go

        figure = go.Figure()
        figure.add_trace(
            go.Scatter(
                x=net_value.index,
                y=net_value.values,
                mode="lines",
                name="净值",
                line={"color": "#d92d20", "width": 2.6},
                fill="tozeroy",
                fillcolor="rgba(217, 45, 32, 0.09)",
                hovertemplate="%{x|%Y-%m-%d}<br>净值 %{y:.4f}<extra></extra>",
            )
        )
        figure.add_hline(
            y=1.0,
            line_dash="dot",
            line_color="#98a2b3",
            line_width=1,
            annotation_text="初始净值 1.00",
            annotation_position="bottom right",
        )
        figure.update_layout(
            title={
                "text": f"{display_name} · 过去一年资金曲线",
                "x": 0.01,
                "xanchor": "left",
                "font": {"size": 18, "color": "#172033"},
            },
            height=445,
            margin={"l": 20, "r": 20, "t": 58, "b": 20},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#ffffff",
            hovermode="x unified",
            xaxis={
                "showgrid": False,
                "rangeslider": {"visible": False},
                "linecolor": "#e4e7ec",
            },
            yaxis={
                "title": "净值（起点 = 1.00）",
                "gridcolor": "#eaecf0",
                "zeroline": False,
                "tickformat": ".2f",
            },
            showlegend=False,
        )
        st.plotly_chart(
            figure,
            use_container_width=True,
            config={"displaylogo": False, "responsive": True},
        )
    except Exception:
        st.line_chart(net_value.rename("净值"), height=420)


def render_sidebar() -> tuple[str, str]:
    with st.sidebar:
        st.markdown("## 📈 量化回测工作站")
        st.markdown(
            "用**过去一年真实日线**快速看清一只股票或 ETF 的收益与回撤，"
            "再让 DeepSeek 用大白话指出最该防的坑。"
        )
        st.divider()
        st.markdown("### 这个项目能做什么")
        st.markdown(
            "- 支持 A 股名称、六位代码与常见海外代码\n"
            "- BaoStock / Yahoo Finance 真实行情\n"
            "- 总收益率与最大回撤\n"
            "- 资金曲线和风险提示"
        )
        st.divider()
        st.markdown("### DeepSeek 设置")
        secret_key = get_secret_api_key()
        api_key_input = st.text_input(
            "API Key",
            type="password",
            placeholder="留空则读取 st.secrets",
            help="Key 仅保存在当前 Streamlit 会话中，不写入代码或磁盘。",
        )
        model = st.selectbox(
            "模型",
            options=["deepseek-chat", "deepseek-reasoner"],
            index=0,
            help="deepseek-chat 响应更快；reasoner 更偏向推理但通常更慢。",
        )
        api_key = api_key_input.strip() or secret_key
        if api_key:
            st.caption("✅ 已检测到 API Key，本次可通过 AI 生成报告")
        else:
            st.caption("ℹ️ 未配置 Key 时仍可回测，风险报告将使用本地规则")

        st.divider()
        st.markdown(
            "<small>数据仅供学习研究，不构成投资建议。"
            "真实交易还需考虑手续费、滑点、停牌和流动性。</small>",
            unsafe_allow_html=True,
        )
    return api_key, model


def run_analysis(
    query: str,
    strategy: str,
    api_key: str,
    model: str,
) -> dict[str, Any]:
    end = date.today()
    start = end - timedelta(days=365)
    fetch_error: str | None = None
    fetch_warnings: list[str] = []

    try:
        market = fetch_real_market_data(query, start.isoformat(), end.isoformat())
        frame = market["frame"]
        used_fallback = False
        source = market["source"]
        display_name = market["display_name"]
        symbol = market["symbol"]
        fetch_warnings = market.get("warnings", [])
    except Exception as exc:
        fetch_error = friendly_network_error(exc)
        frame = make_local_demo_data(query, start, end)
        used_fallback = True
        source = "本地降级样本（非真实行情）"
        display_name = query
        symbol = query
        if frame.empty:
            raise RuntimeError("无法生成可展示的回测数据") from exc

    result = calculate_backtest(frame)
    ai_report, ai_warning = generate_ai_warning(
        result=result,
        strategy=strategy,
        display_name=display_name,
        source=source,
        api_key=api_key,
        model=model,
    )
    if not ai_report:
        ai_report = build_rule_based_warning(result, strategy)

    return {
        "frame": frame,
        "result": result,
        "strategy": strategy,
        "source": source,
        "symbol": symbol,
        "display_name": display_name,
        "used_fallback": used_fallback,
        "fetch_error": fetch_error,
        "fetch_warnings": fetch_warnings,
        "ai_report": ai_report,
        "ai_warning": ai_warning,
        "ai_used": ai_warning is None,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def render_results(payload: dict[str, Any]) -> None:
    frame: pd.DataFrame = payload["frame"]
    result: dict[str, Any] = payload["result"]

    if payload["used_fallback"]:
        detail = payload.get("fetch_error") or "真实行情接口未返回可用数据"
        st.warning(
            f"真实行情暂时不可用（{detail}）。当前页面已降级为本地演示数据，"
            "所有指标和曲线均**不是真实行情**。",
            icon="⚠️",
        )
    else:
        st.success("真实行情已加载，回测计算完成。", icon="✅")
        for warning in payload.get("fetch_warnings", []):
            st.caption(f"数据接入提示：{warning}")

    st.markdown('<div class="section-label">核心表现</div>', unsafe_allow_html=True)
    metric_left, metric_right = st.columns(2)
    with metric_left:
        st.metric(
            "总收益率",
            f"{result['total_return']:.2%}",
            help="期末收盘价 / 期初收盘价 - 1",
        )
    with metric_right:
        st.metric(
            "最大回撤",
            f"{result['max_drawdown']:.2%}",
            help="资金曲线相对历史峰值的最大跌幅",
        )

    meta_left, meta_right = st.columns([2, 1])
    with meta_left:
        st.caption(
            f"标的：**{payload['display_name']}**（{payload['symbol']}） ｜ "
            f"数据源：{payload['source']} ｜ "
            f"区间：{result['start_date']} 至 {result['end_date']} ｜ "
            f"{result['observations']} 个交易日"
        )
    with meta_right:
        st.caption(f"计算时间：{payload['created_at']}")

    st.markdown('<div class="section-label">资金曲线</div>', unsafe_allow_html=True)
    plot_fund_curve(frame, result, payload["display_name"])

    with st.expander("查看每日行情与回撤明细"):
        detail_frame = pd.DataFrame(
            {
                "收盘价": frame["Close"],
                "净值": result["net_value"],
                "回撤": result["drawdown"],
                "成交量": frame["Volume"],
            }
        )
        st.dataframe(
            detail_frame,
            use_container_width=True,
            column_config={
                "收盘价": st.column_config.NumberColumn(format="%.2f"),
                "净值": st.column_config.NumberColumn(format="%.4f"),
                "回撤": st.column_config.NumberColumn(format="%.2f%%"),
                "成交量": st.column_config.NumberColumn(format="%d"),
            },
        )

    st.markdown('<div class="section-label">AI 防坑报告</div>', unsafe_allow_html=True)
    if not payload["ai_used"]:
        st.caption(
            f"未调用大模型：{payload['ai_warning']}。以下为本地规则生成的风险提示。"
        )
    strategy = payload.get("strategy") or "（未填写投资策略）"
    report_lead = "AI 分析如下" if payload["ai_used"] else "本地规则分析如下"
    st.warning(
        f"针对您的策略：【{strategy}】，{report_lead}：{payload['ai_report']}",
        icon="🤖",
    )
    st.caption("提示：AI 和历史回测均不能预测未来，不构成任何投资建议。")


def main() -> None:
    st.markdown(APP_CSS, unsafe_allow_html=True)
    api_key, model = render_sidebar()

    st.markdown(
        """
        <div class="hero">
            <div class="hero-kicker">Real Data · One-Year Backtest</div>
            <h1>先看清风险，再谈收益。</h1>
            <p>
                输入股票名称或代码，用过去一年真实日线计算总收益率与最大回撤，
                再由 DeepSeek 生成不超过 150 字的大白话防坑报告。
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("backtest_form", clear_on_submit=False):
        query = st.text_input(
            "股票名称或代码",
            placeholder="例如：贵州茅台、600519、AAPL、0700.HK",
            help="A 股可输入中文名称或 6 位代码；海外标的使用 Yahoo Finance 代码。",
        )
        strategy = st.text_area(
            "输入你的投资策略（大白话）",
            value=DEFAULT_INVESTMENT_STRATEGY,
            height=110,
            max_chars=500,
            placeholder="例如：跌了就补仓，赚到10%就跑",
            help="这段原话将与真实回测收益率、最大回撤等数据一起发送给 DeepSeek 做风险分析。",
        )
        submitted = st.form_submit_button(
            "开始回测",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if not query.strip():
            st.error("请先输入股票名称或代码。", icon="⚠️")
        else:
            normalized_strategy = strategy.strip()
            normalized_strategy = normalized_strategy or "（用户未填写投资策略）"
            try:
                with st.spinner("正在获取真实行情并计算回测，请稍候..."):
                    st.session_state["backtest_payload"] = run_analysis(
                        query.strip(), normalized_strategy, api_key, model
                    )
            except Exception:
                st.error(
                    "回测暂时无法完成。请检查股票代码、网络连接后重试；页面本身仍可正常使用。",
                    icon="🚨",
                )

    payload = st.session_state.get("backtest_payload")
    if payload:
        st.divider()
        try:
            render_results(payload)
        except Exception:
            st.error(
                "结果展示时遇到异常，请重新提交回测。"
                "你可以检查输入代码或稍后重试。",
                icon="🚨",
            )
    else:
        st.info(
            "输入股票名称或代码后点击红色“开始回测”按钮。"
            "例如：贵州茅台、600519、AAPL。",
            icon="💡",
        )
        st.caption(
            "说明：真实网络数据是主数据源；只有接口不可用时，才会显示明确标注的本地演示数据。"
        )


if __name__ == "__main__":
    main()

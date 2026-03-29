import sys, json, textwrap, math
from datetime import datetime
from collections import Counter
import yfinance as yf
import numpy as np

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QTabWidget, QTextEdit,
    QStatusBar, QProgressBar, QFrame, QMessageBox, QSplitter,
    QGroupBox, QDoubleSpinBox, QSpinBox, QFormLayout, QScrollArea,
    QButtonGroup, QRadioButton, QCheckBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QDialog, QDialogButtonBox, QSlider, QStackedWidget
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QTextCursor, QBrush


# ══════════════════════════════════════════════════════════════════
#  后台数据抓取线程
# ══════════════════════════════════════════════════════════════════
class FetchWorker(QThread):
    result_ready   = pyqtSignal(object, object, str)
    error_occurred = pyqtSignal(str)

    def __init__(self, symbol):
        super().__init__()
        self.symbol = symbol

    def run(self):
        try:
            ticker = yf.Ticker(self.symbol)
            info   = ticker.info
            price  = info.get("currentPrice") or info.get("regularMarketPrice")
            if not info or price is None:
                hist = ticker.history(period="5d")
                if hist.empty:
                    raise ValueError(f"未找到 '{self.symbol}' 数据，请检查代码")
            self.result_ready.emit(ticker, info, self.symbol)
        except Exception as e:
            self.error_occurred.emit(str(e))


# ══════════════════════════════════════════════════════════════════
#  本福特定律分析
# ══════════════════════════════════════════════════════════════════
class BenfordAnalyzer:
    BENFORD_DIST = {str(d): math.log10(1 + 1/d) for d in range(1, 10)}

    @staticmethod
    def extract_leading_digits(values):
        digits = []
        for v in values:
            try:
                s = str(abs(float(v))).replace(".", "").lstrip("0")
                if s and s[0].isdigit() and s[0] != "0":
                    digits.append(s[0])
            except: pass
        return digits

    @classmethod
    def analyze(cls, info: dict) -> dict:
        numeric_keys = [
            "totalRevenue","grossProfits","netIncomeToCommon","totalCash",
            "totalDebt","freeCashflow","operatingCashflow","ebitda",
            "marketCap","enterpriseValue","totalAssets","totalCurrentAssets",
            "totalCurrentLiabilities","longTermDebt","capitalExpenditures"
        ]
        values = [info[k] for k in numeric_keys if k in info and info[k] and info[k] != "N/A"]
        if len(values) < 5:
            return {"score": 50, "detail": "财务字段不足，无法充分分析", "chi2": None, "dist": {}}

        digits = cls.extract_leading_digits(values)
        if not digits:
            return {"score": 50, "detail": "无有效数字", "chi2": None, "dist": {}}

        obs = Counter(digits)
        n   = len(digits)
        chi2 = 0.0
        dist = {}
        for d in range(1, 10):
            key  = str(d)
            exp  = cls.BENFORD_DIST[key] * n
            o    = obs.get(key, 0)
            dist[key] = {"observed": o/n if n else 0, "expected": cls.BENFORD_DIST[key]}
            if exp > 0:
                chi2 += (o - exp)**2 / exp

        # χ² 自由度8，p<0.05 → chi2>15.51 异常
        if   chi2 < 5:    score, verdict = 90, "✅ 极佳 — 高度符合本福特分布"
        elif chi2 < 10:   score, verdict = 75, "✅ 良好 — 基本符合本福特分布"
        elif chi2 < 15.51:score, verdict = 60, "⚠️ 一般 — 轻微偏离，需结合其他指标"
        elif chi2 < 25:   score, verdict = 35, "⚠️ 警示 — 明显偏离本福特分布"
        else:             score, verdict = 15, "❌ 异常 — 强烈偏离，高度疑似财务操纵"

        return {"score": score, "chi2": round(chi2, 3),
                "detail": verdict, "dist": dist, "n": n}


# ══════════════════════════════════════════════════════════════════
#  现金流波动 & 财务造假侦测
# ══════════════════════════════════════════════════════════════════
class FraudDetector:

    @staticmethod
    def analyze(info: dict) -> dict:
        scores = []
        flags  = []

        # 1) 经营性现金流 vs 净利润
        ocf = info.get("operatingCashflow") or info.get("operatingCashFlow")
        ni  = info.get("netIncomeToCommon")
        if ocf and ni and ni != 0:
            ratio = ocf / ni
            if   ratio > 1.2: scores.append(90); flags.append(("✅","经营现金流/净利润 > 1.2，现金质量优良"))
            elif ratio > 0.8: scores.append(70); flags.append(("✅","经营现金流/净利润 0.8–1.2，正常"))
            elif ratio > 0.5: scores.append(45); flags.append(("⚠️","经营现金流/净利润 0.5–0.8，偏低"))
            else:             scores.append(15); flags.append(("❌","经营现金流/净利润 < 0.5，盈利质量差"))

        # 2) 应收账款周转
        rev  = info.get("totalRevenue")
        recv = info.get("netReceivables")
        if rev and recv and recv > 0:
            days = recv / rev * 365
            if   days < 45:  scores.append(85); flags.append(("✅",f"应收账款周转天数 {days:.0f}天，健康"))
            elif days < 90:  scores.append(65); flags.append(("⚠️",f"应收账款周转天数 {days:.0f}天，偏长"))
            else:            scores.append(25); flags.append(("❌",f"应收账款周转天数 {days:.0f}天，异常偏长"))

        # 3) 存货周转
        cogs  = info.get("costOfRevenue")
        inv   = info.get("inventory")
        if cogs and inv and inv > 0:
            days_inv = inv / cogs * 365
            if   days_inv < 60:  scores.append(85); flags.append(("✅",f"存货周转天数 {days_inv:.0f}天，良好"))
            elif days_inv < 120: scores.append(60); flags.append(("⚠️",f"存货周转天数 {days_inv:.0f}天，偏高"))
            else:                scores.append(20); flags.append(("❌",f"存货周转天数 {days_inv:.0f}天，极高"))

        # 4) 毛利率稳定性（行业常识）
        gm = info.get("grossMargins")
        if gm:
            sector = info.get("sector","")
            if "Technology" in sector:
                if gm > 0.4:  scores.append(80); flags.append(("✅",f"科技行业毛利率 {gm*100:.1f}%，合理"))
                else:         scores.append(40); flags.append(("⚠️",f"科技行业毛利率 {gm*100:.1f}%，偏低"))
            elif "Energy" in sector or "Materials" in sector:
                if 0.1 < gm < 0.5: scores.append(75); flags.append(("✅",f"能源/材料毛利率 {gm*100:.1f}%，合理"))
                elif gm > 0.5:     scores.append(40); flags.append(("⚠️",f"能源/材料毛利率异常高 {gm*100:.1f}%"))
                else:              scores.append(40); flags.append(("⚠️",f"能源/材料毛利率偏低 {gm*100:.1f}%"))
            else:
                if 0.15 < gm < 0.7: scores.append(75); flags.append(("✅",f"毛利率 {gm*100:.1f}%，处于合理区间"))
                else:               scores.append(40); flags.append(("⚠️",f"毛利率 {gm*100:.1f}%，偏离行业均值"))

        # 5) 负债率
        ta  = info.get("totalAssets")
        td  = info.get("totalDebt")
        if ta and td and ta > 0:
            lev = td / ta
            if   lev < 0.3:  scores.append(90); flags.append(("✅",f"资产负债率 {lev*100:.1f}%，保守"))
            elif lev < 0.6:  scores.append(70); flags.append(("✅",f"资产负债率 {lev*100:.1f}%，正常"))
            elif lev < 0.8:  scores.append(40); flags.append(("⚠️",f"资产负债率 {lev*100:.1f}%，偏高"))
            else:            scores.append(15); flags.append(("❌",f"资产负债率 {lev*100:.1f}%，高危"))

        # 6) 体外循环：自由现金流 vs 资本支出异常
        fcf  = info.get("freeCashflow")
        capx = info.get("capitalExpenditures")
        if fcf and capx and ocf:
            capx_ratio = abs(capx) / abs(ocf) if ocf != 0 else 0
            if capx_ratio > 0.9:
                scores.append(20)
                flags.append(("❌","资本支出占经营现金流 >90%，疑似虚增资产/体外循环"))
            elif capx_ratio > 0.6:
                scores.append(50)
                flags.append(("⚠️","资本支出占经营现金流 60–90%，需关注"))
            else:
                scores.append(80)
                flags.append(("✅","资本支出比例合理"))

        final = round(sum(scores)/len(scores)) if scores else 50
        return {"score": final, "flags": flags}


# ══════════════════════════════════════════════════════════════════
#  合规度分析（实控人 / 注册地 / 监管规避）
# ══════════════════════════════════════════════════════════════════
class ComplianceAnalyzer:

    OFFSHORE_KEYWORDS = [
        "cayman","virgin islands","bermuda","panama","bahamas",
        "luxembourg","liechtenstein","isle of man","jersey","guernsey",
        "开曼","英属维尔京","百慕大","巴拿马"
    ]
    DISCLOSURE_RISK_EXCHANGES = ["HKEX","SHA","SHE"]

    @staticmethod
    def analyze(info: dict) -> dict:
        flags  = []
        scores = []

        # 注册地风险
        country = (info.get("country") or "").lower()
        address = (info.get("address1") or "").lower()
        for kw in ComplianceAnalyzer.OFFSHORE_KEYWORDS:
            if kw in country or kw in address:
                scores.append(30)
                flags.append(("❌", f"注册地含离岸关键词 '{kw}'，合规风险较高"))
                break
        else:
            scores.append(80)
            flags.append(("✅", f"注册地: {info.get('country','N/A')}，未检测到离岸架构"))

        # 交易所披露
        exch = info.get("exchange","")
        if exch in ComplianceAnalyzer.DISCLOSURE_RISK_EXCHANGES:
            scores.append(60)
            flags.append(("⚠️", f"交易所 {exch}：部分市场信息披露标准与美国SEC有差异"))
        else:
            scores.append(85)
            flags.append(("✅", f"交易所 {exch}：处于主流监管体系"))

        # 审计师
        auditor = info.get("auditRisk") or info.get("overallRisk")
        if auditor:
            risk = int(auditor)
            if   risk <= 3:  scores.append(85); flags.append(("✅", f"综合风险评级: {risk}/10，较低"))
            elif risk <= 6:  scores.append(60); flags.append(("⚠️", f"综合风险评级: {risk}/10，中等"))
            else:            scores.append(25); flags.append(("❌", f"综合风险评级: {risk}/10，较高"))

        # 治理风险
        gov = info.get("governanceEpochDate")
        board = info.get("boardRisk")
        if board:
            b = int(board)
            if   b <= 3:  scores.append(85); flags.append(("✅", f"董事会风险: {b}/10"))
            elif b <= 6:  scores.append(55); flags.append(("⚠️", f"董事会风险: {b}/10"))
            else:         scores.append(20); flags.append(("❌", f"董事会风险: {b}/10，需关注"))

        final = round(sum(scores)/len(scores)) if scores else 50
        return {"score": final, "flags": flags}


# ══════════════════════════════════════════════════════════════════
#  综合财务真实度评分 & 归一化
# ══════════════════════════════════════════════════════════════════
class FinancialIntegrityScorer:

    WEIGHTS = {"benford": 0.30, "fraud": 0.45, "compliance": 0.25}

    @classmethod
    def compute(cls, benford_score, fraud_score, compliance_score) -> dict:
        raw = (benford_score    * cls.WEIGHTS["benford"]
             + fraud_score      * cls.WEIGHTS["fraud"]
             + compliance_score * cls.WEIGHTS["compliance"])
        normalized = round(raw, 1)

        if   normalized >= 80: grade, color = "A  极高可信度", "#a6e3a1"
        elif normalized >= 65: grade, color = "B  较高可信度", "#a6e3a1"
        elif normalized >= 50: grade, color = "C  中等可信度", "#f9e2af"
        elif normalized >= 35: grade, color = "D  较低可信度", "#fab387"
        else:                  grade, color = "F  极低可信度", "#f38ba8"

        return {"score": normalized, "grade": grade, "color": color}


# ══════════════════════════════════════════════════════════════════
#  估值引擎
# ══════════════════════════════════════════════════════════════════
class ValuationEngine:

    @staticmethod
    def dcf(info: dict, growth_rate=0.10, terminal_rate=0.03,
            discount_rate=0.10, years=10) -> dict:
        fcf = info.get("freeCashflow")
        if not fcf or fcf <= 0:
            return {"error": "自由现金流为负或缺失，无法进行DCF估值"}
        shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
        if not shares:
            return {"error": "股份数据缺失"}

        projections = []
        cf = fcf
        pv_sum = 0.0
        for i in range(1, years+1):
            cf *= (1 + growth_rate)
            pv  = cf / (1 + discount_rate)**i
            pv_sum += pv
            projections.append({"year": i, "fcf": cf, "pv": pv})

        terminal_value = cf * (1 + terminal_rate) / (discount_rate - terminal_rate)
        pv_terminal    = terminal_value / (1 + discount_rate)**years
        enterprise_val = pv_sum + pv_terminal
        equity_val     = enterprise_val + (info.get("totalCash") or 0) - (info.get("totalDebt") or 0)
        fair_value     = equity_val / shares

        return {
            "method":        "DCF 自由现金流贴现",
            "fair_value":    round(fair_value, 2),
            "enterprise_val":enterprise_val,
            "pv_fcf":        pv_sum,
            "pv_terminal":   pv_terminal,
            "projections":   projections,
            "params": {
                "growth_rate":    growth_rate,
                "terminal_rate":  terminal_rate,
                "discount_rate":  discount_rate,
                "years":          years
            }
        }

    @staticmethod
    def pe_valuation(info: dict) -> dict:
        eps     = info.get("trailingEps") or info.get("forwardEps")
        pe_ttm  = info.get("trailingPE")
        sector  = info.get("sector","")
        # 行业平均P/E参考
        sector_pe = {
            "Technology":25, "Healthcare":22, "Consumer Cyclical":18,
            "Financial Services":14, "Energy":12, "Utilities":17,
            "Real Estate":20, "Industrials":16, "Basic Materials":13,
            "Communication Services":20, "Consumer Defensive":19
        }
        ref_pe = sector_pe.get(sector, 18)
        if not eps:
            return {"error": "EPS数据缺失"}
        fair_by_sector = eps * ref_pe
        fair_by_ttm    = (info.get("currentPrice") or info.get("regularMarketPrice",0))
        return {
            "method":          "市盈率法 (P/E)",
            "current_pe":      round(pe_ttm, 2) if pe_ttm else "N/A",
            "sector_avg_pe":   ref_pe,
            "eps":             round(eps, 4),
            "fair_by_sector_pe": round(fair_by_sector, 2),
            "sector":          sector
        }

    @staticmethod
    def pb_valuation(info: dict) -> dict:
        bvps = info.get("bookValue")
        pb   = info.get("priceToBook")
        sector = info.get("sector","")
        sector_pb = {
            "Technology":5.0,"Healthcare":4.0,"Financial Services":1.4,
            "Energy":1.5,"Utilities":1.8,"Real Estate":1.6,
            "Industrials":2.5,"Basic Materials":2.0,"Consumer Cyclical":3.0,
            "Communication Services":3.5,"Consumer Defensive":4.0
        }
        ref_pb = sector_pb.get(sector, 2.5)
        if not bvps:
            return {"error": "账面价值数据缺失"}
        fair_value = bvps * ref_pb
        return {
            "method":       "市净率法 (P/B)",
            "current_pb":   round(pb, 2) if pb else "N/A",
            "sector_avg_pb":ref_pb,
            "bvps":         round(bvps, 2),
            "fair_value":   round(fair_value, 2),
            "sector":       sector
        }

    @staticmethod
    def ev_ebitda(info: dict) -> dict:
        ebitda  = info.get("ebitda")
        ev      = info.get("enterpriseValue")
        shares  = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
        sector  = info.get("sector","")
        sector_ev = {
            "Technology":20,"Healthcare":18,"Consumer Cyclical":12,
            "Financial Services":10,"Energy":8,"Utilities":10,
            "Real Estate":15,"Industrials":12,"Basic Materials":9,
            "Communication Services":15,"Consumer Defensive":14
        }
        ref_multiple = sector_ev.get(sector, 12)
        if not ebitda or not shares:
            return {"error": "EBITDA或股份数据缺失"}
        cash = info.get("totalCash") or 0
        debt = info.get("totalDebt") or 0
        implied_ev    = ebitda * ref_multiple
        implied_equity= implied_ev + cash - debt
        fair_value    = implied_equity / shares
        current_mult  = round(ev/ebitda, 2) if ebitda else "N/A"
        return {
            "method":           "EV/EBITDA 法",
            "ebitda":           ebitda,
            "current_multiple": current_mult,
            "sector_avg_mult":  ref_multiple,
            "fair_value":       round(fair_value, 2),
            "sector":           sector
        }

    @staticmethod
    def ddm(info: dict, required_return=0.10) -> dict:
        div_rate = info.get("dividendRate")
        div_yield= info.get("dividendYield")
        payout   = info.get("payoutRatio")
        growth   = info.get("earningsGrowth") or info.get("revenueGrowth") or 0.05
        if not div_rate or div_rate <= 0:
            return {"error": "该标的无股息数据，不适用DDM"}
        if growth >= required_return:
            growth = required_return * 0.7
        fair_value = div_rate * (1 + growth) / (required_return - growth)
        return {
            "method":         "股息贴现模型 (DDM)",
            "dividend_rate":  round(div_rate, 4),
            "growth_assumed": round(growth, 4),
            "required_return":required_return,
            "fair_value":     round(fair_value, 2)
        }


# ══════════════════════════════════════════════════════════════════
#  宏观因素分析器
# ══════════════════════════════════════════════════════════════════
class MacroAnalyzer:

    ASSET_FACTORS = {
        "EQUITY": {
            "地缘政治": [
                "公司营收的地区分布决定地缘风险敞口",
                "制裁/出口管制可能影响供应链与市场准入",
                "大国竞争（中美）影响半导体、稀土、能源等行业",
                "战争/冲突导致供应链中断，保险成本上升"
            ],
            "运输与供应链": [
                "苏伊士运河/巴拿马运河封锁对依赖远洋运输的企业影响显著",
                "集装箱运力紧张推高COGS，压缩毛利率",
                "港口拥堵影响库存周转与交货周期",
                "航空货运成本飙升影响高价值货物行业（电子/医疗）"
            ],
            "货币与利率": [
                "美联储加息周期压缩估值（DCF贴现率上升）",
                "美元走强压低跨国公司海外营收折算价值",
                "汇率波动影响原材料采购成本"
            ],
            "行业周期": [
                "注意标的所在行业的景气度周期位置",
                "PMI/ISM数据对工业/材料股领先指标意义重大",
                "消费者信心指数影响可选消费板块"
            ]
        },
        "FUTURE": {
            "地缘政治": [
                "产油国政策（OPEC+减产）直接决定原油期货价格中枢",
                "俄乌/中东冲突影响小麦、天然气、原油等大宗商品",
                "制裁导致特定大宗商品供应缺口",
                "美国农业补贴政策影响农产品期货"
            ],
            "运输与仓储": [
                "运费指数（波罗的海指数BDI）与铁矿石/煤炭期货高度相关",
                "仓储库存数据（EIA库存报告）直接影响能源期货",
                "管道运输中断影响天然气区域价差"
            ],
            "气候与季节": [
                "厄尔尼诺/拉尼娜现象影响农产品（大豆、玉米、糖）产量",
                "飓风季节影响墨西哥湾原油生产",
                "冬季需求预期影响取暖油/天然气期货"
            ],
            "美元与通胀": [
                "大宗商品以美元计价，美元走强→大宗品承压",
                "全球通胀预期推高贵金属（黄金/白银）避险需求",
                "实际利率下降→黄金吸引力上升"
            ]
        },
        "OPTION": {
            "隐含波动率": [
                "IV Rank / IV Percentile 判断期权是否被高估",
                "财报前后IV通常飙升（IV Crush风险）",
                "VIX指数上升→市场整体期权溢价上升"
            ],
            "时间价值衰减": [
                "Theta衰减在到期日前加速，买方需注意方向判断时效",
                "短期期权对Delta变化更敏感",
                "周期权Gamma风险极高"
            ],
            "地缘与政策事件": [
                "央行议息会议前后期权波动率骤升",
                "选举/政策发布窗口期建议谨慎裸卖期权",
                "地缘冲突爆发可能导致隔夜大幅跳空"
            ]
        },
        "CRYPTOCURRENCY": {
            "监管与合规": [
                "SEC对加密货币的定性（证券 vs 商品）直接影响合规成本",
                "各国禁令/牌照政策影响交易量与流动性",
                "稳定币监管趋严影响DeFi生态系统"
            ],
            "链上数据": [
                "矿工/验证者持币动向（Mining Outflow）预示抛压",
                "交易所净流入/净流出反映市场情绪",
                "活跃地址数、Gas费用反映网络实际使用情况"
            ],
            "宏观相关性": [
                "BTC与纳斯达克指数的相关性在风险资产抛售期显著上升",
                "美联储政策转向是加密市场牛市启动的重要宏观条件",
                "美元流动性收紧→加密市场承压"
            ],
            "技术与分叉": [
                "以太坊升级/分叉事件影响ETH及整个EVM生态",
                "比特币减半事件（每4年）历史上与牛市相关",
                "Layer2扩容进展影响ETH网络费用与使用量"
            ]
        },
        "FOREX": {
            "货币政策差异": [
                "双边利差（Interest Rate Differential）是外汇中长期趋势核心驱动",
                "央行表态（鹰派/鸽派）引发即时汇率波动",
                "非常规货币政策（QE/QT）影响货币供应量预期"
            ],
            "贸易与经常账户": [
                "贸易顺差国货币长期受支撑（如日元、人民币）",
                "大宗商品出口国货币与商品价格高度相关（澳元/加元）",
                "经常账户赤字扩大→货币贬值压力"
            ],
            "地缘政治避险": [
                "避险货币（USD/JPY/CHF）在风险事件中升值",
                "新兴市场货币在全球避险情绪升温时承压",
                "制裁导致特定货币流动性枯竭"
            ]
        },
        "INDEX": {
            "宏观经济": [
                "GDP增速、通胀率、失业率是股票指数的基本面锚点",
                "PMI先行指标领先指数约3–6个月",
                "企业盈利季（Earnings Season）集中驱动指数波动"
            ],
            "流动性与利率": [
                "无风险利率上升→指数估值压缩（反向关系）",
                "M2货币供应量与股市长期正相关",
                "被动资金流入（ETF）放大指数成份股趋势"
            ],
            "地缘与政策": [
                "关税政策影响出口导向型指数（如上证、韩国KOSPI）",
                "财政刺激计划推动基础设施/消费相关指数",
                "选举年政策不确定性通常提升波动率"
            ]
        },
        "ETF": {
            "跟踪误差": [
                "跟踪误差（Tracking Error）是衡量ETF质量的核心指标",
                "管理费率（Expense Ratio）直接侵蚀长期收益",
                "流动性差的ETF买卖价差较大，交易成本高"
            ],
            "成份股集中度": [
                "头部权重过高（如QQQ的苹果/微软权重）导致集中风险",
                "行业ETF对单一宏观因子（如利率/油价）更敏感",
                "新兴市场ETF承担额外汇率风险"
            ]
        },
        "BOND": {
            "利率风险": [
                "久期（Duration）越长，对利率变动越敏感",
                "凸性（Convexity）修正久期对大幅利率波动的估算偏差",
                "收益率曲线倒挂历史上预示衰退风险"
            ],
            "信用风险": [
                "信用评级下调直接推高企业债利差（Credit Spread）",
                "高收益债（垃圾债）与股票相关性高，避险功能有限",
                "主权债务风险（CDS利差）反映国家信用"
            ],
            "地缘与通胀": [
                "通胀超预期→实际收益率下降→债券价格承压",
                "战争/危机→资金涌入美国国债→收益率下降/价格上升",
                "新兴市场国债承受汇率与信用双重风险"
            ]
        }
    }

    @classmethod
    def get_factors(cls, quote_type: str) -> dict:
        qt = quote_type.upper()
        mapping = {
            "EQUITY":"EQUITY","FUTURE":"FUTURE","OPTION":"OPTION",
            "CRYPTOCURRENCY":"CRYPTOCURRENCY","FOREX":"FOREX",
            "INDEX":"INDEX","ETF":"ETF","MUTUALFUND":"ETF","BOND":"BOND"
        }
        key = mapping.get(qt, "EQUITY")
        return cls.ASSET_FACTORS.get(key, cls.ASSET_FACTORS["EQUITY"])


# ══════════════════════════════════════════════════════════════════
#  投票对话框
# ══════════════════════════════════════════════════════════════════
class VoteDialog(QDialog):
    vote_submitted = pyqtSignal(str, float)

    def __init__(self, symbol, system_score, parent=None):
        super().__init__(parent)
        self.symbol = symbol
        self.system_score = system_score
        self.setWindowTitle(f"市场投票 — {symbol}")
        self.setMinimumWidth(420)
        self.setStyleSheet("""
            QDialog { background:#1e1e2e; color:#cdd6f4; }
            QLabel  { color:#cdd6f4; }
            QGroupBox { border:1px solid #45475a; border-radius:6px;
                        margin-top:10px; color:#f9e2af; font-weight:bold; }
            QGroupBox::title { subcontrol-origin:margin; left:10px; padding:0 5px; }
            QRadioButton { color:#cdd6f4; spacing:8px; }
            QRadioButton::indicator { width:14px; height:14px; }
            QPushButton { background:#89b4fa; color:#1e1e2e; border:none;
                          border-radius:5px; padding:6px 20px; font-weight:bold; }
            QPushButton:hover { background:#74c7ec; }
        """)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        lbl = QLabel(f"系统评分：<b style='color:#89b4fa'>{self.system_score}</b> / 100")
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)

        grp = QGroupBox("您对该公司财务数据真实性的判断")
        grp_lay = QVBoxLayout(grp)
        self.bg = QButtonGroup(self)
        options = [
            ("highly_trust",  "🟢 高度可信 — 财务数据真实，可进行估值分析"),
            ("moderate_trust","🟡 基本可信 — 存在小瑕疵，需结合其他信息"),
            ("low_trust",     "🟠 可信度低 — 数据存疑，建议深度核查"),
            ("not_trust",     "🔴 不可信   — 疑似财务造假，不建议投资"),
        ]
        for val, text in options:
            rb = QRadioButton(text)
            rb.setProperty("value", val)
            self.bg.addButton(rb)
            grp_lay.addWidget(rb)
        self.bg.buttons()[0].setChecked(True)
        layout.addWidget(grp)

        note = QLabel("💡 您的投票将参与市场平均财务真实度计算")
        note.setStyleSheet("color:#6c7086; font-size:9pt;")
        note.setAlignment(Qt.AlignCenter)
        layout.addWidget(note)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("提交投票")
        btns.button(QDialogButtonBox.Cancel).setText("取消")
        btns.accepted.connect(self._submit)
        btns.rejected.connect(self.reject)
        btns.setStyleSheet(
            "QPushButton{background:#89b4fa;color:#1e1e2e;border:none;"
            "border-radius:5px;padding:5px 15px;font-weight:bold;}"
            "QPushButton:hover{background:#74c7ec;}")
        layout.addWidget(btns)

    def _submit(self):
        for btn in self.bg.buttons():
            if btn.isChecked():
                vote_map = {
                    "highly_trust":95.0,"moderate_trust":70.0,
                    "low_trust":40.0,"not_trust":10.0
                }
                val = vote_map.get(btn.property("value"), 50.0)
                self.vote_submitted.emit(self.symbol, val)
                self.accept()
                return


# ══════════════════════════════════════════════════════════════════
#  主窗口
# ══════════════════════════════════════════════════════════════════
class FinancialDataFetcher(QMainWindow):

    # 简易内存投票库 {symbol: [score, ...]}
    _vote_db: dict = {}

    def __init__(self):
        super().__init__()
        self.setWindowTitle("金融衍生品综合分析系统 · Yahoo Finance")
        self.setMinimumSize(1280, 850)
        self.worker      = None
        self._cur_ticker = None
        self._cur_info   = {}
        self._cur_symbol = ""
        self._apply_dark_theme()
        self._build_ui()

    # ── 暗色主题 ────────────────────────────────────────────────
    def _apply_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow,QWidget{background:#1e1e2e;color:#cdd6f4;
                font-family:'Segoe UI';font-size:10pt;}
            QLineEdit{background:#313244;border:1px solid #45475a;
                border-radius:5px;padding:5px 10px;color:#cdd6f4;font-size:11pt;}
            QLineEdit:focus{border:1px solid #89b4fa;}
            QPushButton{background:#89b4fa;color:#1e1e2e;border:none;
                border-radius:5px;padding:6px 16px;font-weight:bold;}
            QPushButton:hover{background:#74c7ec;}
            QPushButton:pressed{background:#b4befe;}
            QPushButton:disabled{background:#45475a;color:#6c7086;}
            QPushButton#quick_btn{background:#313244;color:#cdd6f4;
                font-size:9pt;padding:3px 10px;border-radius:4px;}
            QPushButton#quick_btn:hover{background:#45475a;}
            QPushButton#vote_btn{background:#cba6f7;color:#1e1e2e;}
            QPushButton#vote_btn:hover{background:#b4befe;}
            QComboBox{background:#313244;border:1px solid #45475a;
                border-radius:5px;padding:5px 10px;color:#cdd6f4;}
            QComboBox:focus{border:1px solid #89b4fa;}
            QComboBox QAbstractItemView{background:#313244;
                selection-background-color:#89b4fa;selection-color:#1e1e2e;
                border:1px solid #45475a;}
            QComboBox::drop-down{border:none;}
            QTabWidget::pane{border:1px solid #313244;border-radius:6px;
                background:#181825;}
            QTabBar::tab{background:#313244;color:#cdd6f4;
                padding:8px 18px;border-radius:4px;margin-right:3px;}
            QTabBar::tab:selected{background:#89b4fa;color:#1e1e2e;font-weight:bold;}
            QTabBar::tab:hover:!selected{background:#45475a;}
            QTextEdit{background:#181825;color:#cdd6f4;border:none;
                font-family:Consolas;font-size:10pt;}
            QTableWidget{background:#181825;color:#cdd6f4;
                gridline-color:#313244;border:none;font-size:9pt;}
            QTableWidget::item:selected{background:#313244;}
            QHeaderView::section{background:#313244;color:#89b4fa;
                padding:5px;border:none;font-weight:bold;}
            QGroupBox{border:1px solid #45475a;border-radius:6px;
                margin-top:10px;color:#f9e2af;font-weight:bold;
                padding-top:5px;}
            QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 6px;}
            QDoubleSpinBox,QSpinBox{background:#313244;border:1px solid #45475a;
                border-radius:4px;padding:3px 8px;color:#cdd6f4;}
            QStatusBar{background:#181825;color:#6c7086;font-size:9pt;}
            QProgressBar{background:#313244;border:none;height:3px;}
            QProgressBar::chunk{background:#89b4fa;}
            QScrollBar:vertical{background:#1e1e2e;width:8px;}
            QScrollBar::handle:vertical{background:#45475a;border-radius:4px;}
            QFrame#header_frame{background:#181825;border-bottom:1px solid #313244;}
            QLabel#header_title{color:#89b4fa;font-size:15pt;font-weight:bold;}
            QLabel#header_sub{color:#6c7086;font-size:9pt;}
            QLabel#section_label{color:#a6e3a1;font-weight:bold;}
        """)

    # ── 构建界面 ────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        ml = QVBoxLayout(central)
        ml.setContentsMargins(0,0,0,0)
        ml.setSpacing(0)

        # Header
        header = QFrame(); header.setObjectName("header_frame"); header.setFixedHeight(54)
        hl = QHBoxLayout(header); hl.setContentsMargins(20,0,20,0)
        t = QLabel("📊 金融衍生品综合分析系统"); t.setObjectName("header_title")
        s = QLabel("财务真实度 · 估值分析 · 宏观因素  |  Powered by Yahoo Finance")
        s.setObjectName("header_sub")
        hl.addWidget(t); hl.addStretch(); hl.addWidget(s)
        ml.addWidget(header)

        # 输入区
        inp = QWidget(); inp.setStyleSheet("background:#1e1e2e;")
        il = QVBoxLayout(inp); il.setContentsMargins(20,10,20,4); il.setSpacing(6)

        r1 = QHBoxLayout(); r1.setSpacing(10)
        lbl_t = QLabel("品种类型:"); lbl_t.setObjectName("section_label")
        self.asset_combo = QComboBox(); self.asset_combo.setFixedWidth(150)
        self.asset_combo.addItems(["股票 Stock","期货 Futures","期权 Options",
            "债券 Bond","ETF","外汇 Forex","指数 Index","加密货币 Crypto"])
        lbl_c = QLabel("标的代码:"); lbl_c.setObjectName("section_label")
        self.ticker_input = QLineEdit()
        self.ticker_input.setPlaceholderText("AAPL / BTC-USD / GC=F / EURUSD=X …")
        self.ticker_input.setFixedWidth(250)
        self.ticker_input.returnPressed.connect(self.fetch_data)
        self.fetch_btn = QPushButton("🔍 查询"); self.fetch_btn.setFixedWidth(85)
        self.fetch_btn.clicked.connect(self.fetch_data)
        self.clear_btn = QPushButton("🗑 清空"); self.clear_btn.setFixedWidth(75)
        self.clear_btn.setStyleSheet(
            "QPushButton{background:#313244;color:#cdd6f4;}"
            "QPushButton:hover{background:#45475a;}")
        self.clear_btn.clicked.connect(self.clear_all)
        self.vote_btn = QPushButton("🗳 投票"); self.vote_btn.setObjectName("vote_btn")
        self.vote_btn.setFixedWidth(80); self.vote_btn.setEnabled(False)
        self.vote_btn.clicked.connect(self.open_vote)
        for w in [lbl_t,self.asset_combo,lbl_c,self.ticker_input,
                  self.fetch_btn,self.clear_btn,self.vote_btn]:
            r1.addWidget(w)
        r1.addStretch()
        il.addLayout(r1)

        # 快捷按钮
        r2 = QHBoxLayout(); r2.setSpacing(4)
        r2.addWidget(QLabel("快捷:"))
        for sym,col in [("AAPL","#f38ba8"),("TSLA","#fab387"),("BTC-USD","#a6e3a1"),
                        ("GC=F","#f9e2af"),("SPY","#89b4fa"),("EURUSD=X","#cba6f7"),
                        ("^SPX","#74c7ec"),("0700.HK","#eba0ac"),("600519.SS","#f9e2af"),
                        ("^TNX","#94e2d5"),("CL=F","#fab387")]:
            b = QPushButton(sym); b.setObjectName("quick_btn")
            b.setStyleSheet(f"QPushButton#quick_btn{{color:{col};}}"
                            f"QPushButton#quick_btn:hover{{background:#45475a;}}")
            b.setFixedHeight(22)
            b.clicked.connect(lambda _,s=sym: self.quick_fill(s))
            r2.addWidget(b)
        r2.addStretch()
        il.addLayout(r2)
        ml.addWidget(inp)

        # 分割线 + 进度条
        div = QFrame(); div.setFrameShape(QFrame.HLine)
        div.setStyleSheet("background:#313244; max-height:1px;")
        ml.addWidget(div)
        self.progress = QProgressBar()
        self.progress.setFixedHeight(3); self.progress.setRange(0,0)
        self.progress.setVisible(False)
        ml.addWidget(self.progress)

        # 主 Tab
        self.tabs = QTabWidget(); self.tabs.setDocumentMode(True)

        # Tab 0 基本信息
        self.info_text = QTextEdit(); self.info_text.setReadOnly(True)
        self.tabs.addTab(self.info_text, "📋 基本信息")

        # Tab 1 财务分析 + 真实度评分
        self.fraud_tab = self._make_fraud_tab()
        self.tabs.addTab(self.fraud_tab, "🔍 财务真实度")

        # Tab 2 估值分析
        self.val_tab = self._make_valuation_tab()
        self.tabs.addTab(self.val_tab, "💰 估值分析")

        # Tab 3 宏观因素
        self.macro_tab = self._make_macro_tab()
        self.tabs.addTab(self.macro_tab, "🌐 宏观因素")

        # Tab 4 期权数据
        self.opt_text = QTextEdit(); self.opt_text.setReadOnly(True)
        self.tabs.addTab(self.opt_text, "⚙ 期权数据")

        # Tab 5 财务指标
        self.fin_text = QTextEdit(); self.fin_text.setReadOnly(True)
        self.tabs.addTab(self.fin_text, "💹 财务指标")

        # Tab 6 原始JSON
        self.raw_text = QTextEdit(); self.raw_text.setReadOnly(True)
        self.raw_text.setStyleSheet(
            "background:#181825;color:#a6e3a1;font-family:Consolas;font-size:9pt;")
        self.tabs.addTab(self.raw_text, "🗂 原始 JSON")

        wrap = QWidget(); wl = QVBoxLayout(wrap)
        wl.setContentsMargins(16,8,16,8); wl.addWidget(self.tabs)
        ml.addWidget(wrap, stretch=1)

        self.status_bar = QStatusBar(); self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 · 请输入标的代码并点击查询")

    # ── 财务真实度 Tab ──────────────────────────────────────────
    def _make_fraud_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w); layout.setContentsMargins(8,8,8,8); layout.setSpacing(8)

        # 评分仪表盘
        score_grp = QGroupBox("综合财务真实度评分")
        sg = QHBoxLayout(score_grp)

        # 左侧三个子评分
        sub_grp = QGroupBox("子维度评分")
        sub_lay = QFormLayout(sub_grp)
        self.benford_lbl    = QLabel("— / 100")
        self.fraud_lbl      = QLabel("— / 100")
        self.compliance_lbl = QLabel("— / 100")
        sub_lay.addRow("📐 本福特定律契合度:", self.benford_lbl)
        sub_lay.addRow("🔬 现金流质量检测:",   self.fraud_lbl)
        sub_lay.addRow("🏛️ 合规性评估:",       self.compliance_lbl)
        sg.addWidget(sub_grp)

        # 右侧综合得分
        self.total_score_lbl = QLabel("—")
        self.total_score_lbl.setAlignment(Qt.AlignCenter)
        self.total_score_lbl.setStyleSheet(
            "font-size:42pt;font-weight:bold;color:#89b4fa;"
            "background:#181825;border-radius:8px;min-width:140px;min-height:100px;")
        self.grade_lbl = QLabel("等待查询…")
        self.grade_lbl.setAlignment(Qt.AlignCenter)
        self.grade_lbl.setStyleSheet("font-size:12pt;font-weight:bold;")
        right = QVBoxLayout()
        right.addWidget(QLabel("综合得分", alignment=Qt.AlignCenter))
        right.addWidget(self.total_score_lbl)
        right.addWidget(self.grade_lbl)
        sg.addLayout(right)

        # 投票市场均值
        vote_grp = QGroupBox("市场投票均值")
        vl = QFormLayout(vote_grp)
        self.mkt_avg_lbl  = QLabel("尚无数据")
        self.mkt_cnt_lbl  = QLabel("0 票")
        vl.addRow("市场平均真实度:", self.mkt_avg_lbl)
        vl.addRow("参与投票数:",     self.mkt_cnt_lbl)
        sg.addWidget(vote_grp)

        layout.addWidget(score_grp)

        # 详情文本
        self.fraud_detail = QTextEdit(); self.fraud_detail.setReadOnly(True)
        layout.addWidget(self.fraud_detail, stretch=1)
        return w

    # ── 估值分析 Tab ────────────────────────────────────────────
    def _make_valuation_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w); layout.setContentsMargins(8,8,8,8); layout.setSpacing(8)

        # 参数面板
        param_grp = QGroupBox("DCF 参数调整（实时重算）")
        pg = QHBoxLayout(param_grp)

        def spin(val, mn, mx, step, dec=3):
            s = QDoubleSpinBox()
            s.setRange(mn,mx); s.setSingleStep(step)
            s.setDecimals(dec); s.setValue(val)
            return s

        self.dcf_growth   = spin(0.10, -0.5, 2.0, 0.01)
        self.dcf_terminal = spin(0.03, 0.00, 0.10, 0.005)
        self.dcf_discount = spin(0.10, 0.01, 0.50, 0.005)
        self.dcf_years    = QSpinBox(); self.dcf_years.setRange(3,30); self.dcf_years.setValue(10)

        for lbl,wgt in [("成长率 g:",self.dcf_growth),("永续增长率:",self.dcf_terminal),
                        ("折现率 r:",self.dcf_discount),("预测年数:",self.dcf_years)]:
            pg.addWidget(QLabel(lbl))
            pg.addWidget(wgt)

        recalc = QPushButton("♻ 重新计算")
        recalc.clicked.connect(self.recalc_valuation)
        pg.addWidget(recalc)
        pg.addStretch()
        layout.addWidget(param_grp)

        # 估值结果 Tab
        self.val_sub_tabs = QTabWidget()
        self.val_sub_tabs.setStyleSheet(
            "QTabBar::tab{padding:5px 14px;font-size:9pt;}"
            "QTabBar::tab:selected{background:#cba6f7;color:#1e1e2e;}")

        self.dcf_text   = QTextEdit(); self.dcf_text.setReadOnly(True)
        self.pe_text    = QTextEdit(); self.pe_text.setReadOnly(True)
        self.pb_text    = QTextEdit(); self.pb_text.setReadOnly(True)
        self.ev_text    = QTextEdit(); self.ev_text.setReadOnly(True)
        self.ddm_text   = QTextEdit(); self.ddm_text.setReadOnly(True)
        self.val_summary= QTextEdit(); self.val_summary.setReadOnly(True)

        self.val_sub_tabs.addTab(self.val_summary, "📊 综合汇总")
        self.val_sub_tabs.addTab(self.dcf_text,    "🔵 DCF 法")
        self.val_sub_tabs.addTab(self.pe_text,     "🟡 市盈率法")
        self.val_sub_tabs.addTab(self.pb_text,     "🟠 市净率法")
        self.val_sub_tabs.addTab(self.ev_text,     "🟣 EV/EBITDA")
        self.val_sub_tabs.addTab(self.ddm_text,    "🟢 DDM 法")
        layout.addWidget(self.val_sub_tabs, stretch=1)
        return w

    # ── 宏观因素 Tab ────────────────────────────────────────────
    def _make_macro_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w); layout.setContentsMargins(8,8,8,8)
        self.macro_sub_tabs = QTabWidget()
        self.macro_sub_tabs.setStyleSheet(
            "QTabBar::tab{padding:5px 14px;font-size:9pt;}"
            "QTabBar::tab:selected{background:#74c7ec;color:#1e1e2e;}")
        layout.addWidget(self.macro_sub_tabs)
        return w

    # ── 辅助：彩色文本插入 ─────────────────────────────────────
    @staticmethod
    def _append(widget: QTextEdit, text: str, color="#cdd6f4",
                bold=False, size=None):
        cur = widget.textCursor()
        cur.movePosition(QTextCursor.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        if bold: fmt.setFontWeight(QFont.Bold)
        if size: fmt.setFontPointSize(size)
        cur.insertText(text, fmt)
        widget.setTextCursor(cur)

    # ── 快捷填入 ────────────────────────────────────────────────
    def quick_fill(self, sym):
        self.ticker_input.setText(sym); self.fetch_data()

    # ── 清空 ────────────────────────────────────────────────────
    def clear_all(self):
        self.ticker_input.clear()
        for wgt in [self.info_text, self.fin_text, self.opt_text,
                    self.raw_text, self.fraud_detail, self.dcf_text,
                    self.pe_text, self.pb_text, self.ev_text,
                    self.ddm_text, self.val_summary]:
            wgt.clear()
        self.total_score_lbl.setText("—")
        self.grade_lbl.setText("等待查询…")
        self.grade_lbl.setStyleSheet("font-size:12pt;font-weight:bold;")
        self.benford_lbl.setText("— / 100")
        self.fraud_lbl.setText("— / 100")
        self.compliance_lbl.setText("— / 100")
        self.vote_btn.setEnabled(False)
        self.status_bar.showMessage("就绪 · 请输入标的代码并点击查询")

    # ── 查询 ────────────────────────────────────────────────────
    def fetch_data(self):
        symbol = self.ticker_input.text().strip().upper()
        if not symbol:
            QMessageBox.warning(self,"提示","请输入标的代码"); return
        self.fetch_btn.setEnabled(False); self.vote_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.status_bar.showMessage(f"正在查询 {symbol} …")
        self.worker = FetchWorker(symbol)
        self.worker.result_ready.connect(self._on_result)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.start()

    # ── 数据回调 ────────────────────────────────────────────────
    def _on_result(self, ticker, info, symbol):
        self.progress.setVisible(False)
        self.fetch_btn.setEnabled(True)
        self.vote_btn.setEnabled(True)
        self._cur_ticker = ticker
        self._cur_info   = info
        self._cur_symbol = symbol
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.status_bar.showMessage(f"✅ {symbol} 加载成功  ·  {ts}")

        self._fill_basic_info(info, symbol)
        self._fill_financial(info, symbol)
        self._fill_fraud_analysis(info, symbol)
        self._fill_valuation(info, symbol)
        self._fill_macro(info)
        self._fill_options(ticker, info)
        self._fill_raw(info)
        self._update_vote_display(symbol)

    def _on_error(self, msg):
        self.progress.setVisible(False); self.fetch_btn.setEnabled(True)
        self.status_bar.showMessage(f"❌ 查询失败: {msg}")
        QMessageBox.critical(self,"查询失败",
            f"无法获取数据:\n{msg}\n\n代码示例:\n"
            "  股票: AAPL / 0700.HK / 600519.SS\n"
            "  期货: GC=F  CL=F\n  期权: AAPL240119C00150000\n"
            "  加密: BTC-USD  外汇: EURUSD=X\n  债券: ^TNX")

    # ── Tab 基本信息 ────────────────────────────────────────────
    def _fill_basic_info(self, info, symbol):
        w = self.info_text; w.clear()
        A = lambda t,c="#cdd6f4",b=False: self._append(w,t,c,b)
        price     = info.get("currentPrice") or info.get("regularMarketPrice","N/A")
        prev      = info.get("previousClose")
        currency  = info.get("currency","")
        diff = pct = "N/A"; c_col = "#cdd6f4"
        if price != "N/A" and prev:
            try:
                d = price - prev
                diff = f"{d:+.4f}"; pct = f"{d/prev*100:+.2f}%"
                c_col = "#a6e3a1" if d >= 0 else "#f38ba8"
            except: pass

        A("═"*68+"\n","#313244"); A(f"  🏷  {info.get('longName',symbol)}  ({symbol})\n","#89b4fa",True)
        A("  📌 类型: ","#6c7086"); A(info.get("quoteType","N/A"),"#cba6f7")
        A("  |  交易所: ","#6c7086"); A(info.get("exchange","N/A"),"#cba6f7")
        A("  |  币种: ","#6c7086"); A(f"{currency}\n","#cba6f7")
        A("═"*68+"\n\n","#313244")
        A("【 实时行情 】\n","#f9e2af",True)
        def row(l,v,vc="#cdd6f4"): A(f"  {l:<30}","#6c7086"); A(f"{v}\n",vc)
        row("当前价格",f"{price}  {currency}","#a6e3a1")
        row("涨跌额 / 涨跌幅",f"{diff}  /  {pct}",c_col)
        row("开盘价",info.get("open","N/A"))
        row("昨收价",info.get("previousClose","N/A"))
        row("日内最高",info.get("dayHigh","N/A"),"#a6e3a1")
        row("日内最低",info.get("dayLow","N/A"),"#f38ba8")
        row("52周最高",info.get("fiftyTwoWeekHigh","N/A"),"#a6e3a1")
        row("52周最低",info.get("fiftyTwoWeekLow","N/A"),"#f38ba8")
        vol = info.get("volume"); row("成交量",f"{vol:,}" if vol else "N/A")
        A("\n【 标的基本信息 】\n","#f9e2af",True)
        row("行业",info.get("industry","N/A")); row("板块",info.get("sector","N/A"))
        row("所在国家",info.get("country","N/A"))
        emp=info.get("fullTimeEmployees"); row("员工人数",f"{emp:,}" if emp else "N/A")
        row("网站",info.get("website","N/A"),"#89b4fa")
        A("\n【 公司简介 】\n","#f9e2af",True)
        for line in textwrap.wrap(info.get("longBusinessSummary","暂无描述"),90):
            A(f"  {line}\n","#a6adc8")

    # ── Tab 财务指标 ────────────────────────────────────────────
    def _fill_financial(self, info, symbol):
        w = self.fin_text; w.clear()
        A = lambda t,c="#cdd6f4",b=False: self._append(w,t,c,b)
        def fmt(v):
            if isinstance(v,(int,float)):
                if abs(v)>=1e12: return f"{v/1e12:.3f} T"
                if abs(v)>=1e9:  return f"{v/1e9:.3f} B"
                if abs(v)>=1e6:  return f"{v/1e6:.3f} M"
                return f"{v:,.2f}"
            return str(v)
        def row(l,k,f=None,vc="#cdd6f4"):
            v=info.get(k,"N/A")
            if v!="N/A" and f:
                try: v=f(v)
                except: pass
            A(f"  {l:<34}","#6c7086"); A(f"{v}\n",vc)
        A("═"*68+"\n","#313244"); A(f"  💹 {symbol} 财务指标\n","#89b4fa",True)
        A("═"*68+"\n\n","#313244")
        A("【 估值 】\n","#f9e2af",True)
        row("市盈率(TTM)","trailingPE",lambda v:f"{v:.2f}x")
        row("预期市盈率","forwardPE",lambda v:f"{v:.2f}x")
        row("市净率","priceToBook",lambda v:f"{v:.2f}x")
        row("市销率","priceToSalesTrailing12Months",lambda v:f"{v:.2f}x")
        row("PEG","pegRatio",lambda v:f"{v:.2f}")
        row("企业价值","enterpriseValue",fmt)
        A("\n【 盈利 】\n","#f9e2af",True)
        row("毛利率","grossMargins",lambda v:f"{v*100:.2f}%","#a6e3a1")
        row("营业利润率","operatingMargins",lambda v:f"{v*100:.2f}%","#a6e3a1")
        row("净利润率","profitMargins",lambda v:f"{v*100:.2f}%","#a6e3a1")
        row("ROE","returnOnEquity",lambda v:f"{v*100:.2f}%","#a6e3a1")
        row("ROA","returnOnAssets",lambda v:f"{v*100:.2f}%","#a6e3a1")
        A("\n【 规模 】\n","#f9e2af",True)
        for k,l in [("marketCap","总市值"),("totalRevenue","总营收"),
                    ("grossProfits","毛利润"),("netIncomeToCommon","净利润"),
                    ("freeCashflow","自由现金流"),("operatingCashflow","经营现金流"),
                    ("totalCash","总现金"),("totalDebt","总债务")]:
            row(l,k,fmt)
        A("\n【 技术 】\n","#f9e2af",True)
        row("50日均线","fiftyDayAverage",lambda v:f"{v:.4f}")
        row("200日均线","twoHundredDayAverage",lambda v:f"{v:.4f}")
        row("Beta","beta",lambda v:f"{v:.4f}")

    # ── Tab 财务真实度 ──────────────────────────────────────────
    def _fill_fraud_analysis(self, info, symbol):
        benford     = BenfordAnalyzer.analyze(info)
        fraud       = FraudDetector.analyze(info)
        compliance  = ComplianceAnalyzer.analyze(info)
        integrity   = FinancialIntegrityScorer.compute(
            benford["score"], fraud["score"], compliance["score"])

        # 更新仪表盘
        self.benford_lbl.setText(f"{benford['score']} / 100")
        self.fraud_lbl.setText(f"{fraud['score']} / 100")
        self.compliance_lbl.setText(f"{compliance['score']} / 100")
        self.total_score_lbl.setText(str(integrity["score"]))
        self.total_score_lbl.setStyleSheet(
            f"font-size:42pt;font-weight:bold;color:{integrity['color']};"
            "background:#181825;border-radius:8px;min-width:140px;min-height:100px;")
        self.grade_lbl.setText(integrity["grade"])
        self.grade_lbl.setStyleSheet(
            f"font-size:12pt;font-weight:bold;color:{integrity['color']};")

        # 详细报告
        w = self.fraud_detail; w.clear()
        A = lambda t,c="#cdd6f4",b=False: self._append(w,t,c,b)

        A("═"*68+"\n","#313244"); A(f"  🔍 {symbol} 财务真实度深度报告\n","#89b4fa",True)
        A("═"*68+"\n\n","#313244")

        # 本福特
        A("【 📐 本福特定律分析 】\n","#f9e2af",True)
        chi2_str = f"{benford['chi2']}" if benford["chi2"] is not None else "N/A"
        A(f"  χ²统计量: "); A(chi2_str+"\n","#cba6f7")
        A(f"  样本数:   "); A(f"{benford.get('n','N/A')}\n","#cba6f7")
        A(f"  结论: "); A(benford["detail"]+"\n\n","#f9e2af")
        if benford.get("dist"):
            A("  首位数字分布对比:\n","#6c7086")
            A(f"  {'数字':>4} {'实际':>10} {'本福特期望':>12}\n","#6c7086")
            A("  " + "─"*30+"\n","#313244")
            for d in range(1,10):
                obs_v = benford["dist"][str(d)]["observed"]
                exp_v = benford["dist"][str(d)]["expected"]
                diff  = abs(obs_v - exp_v)
                col   = "#f38ba8" if diff > 0.05 else "#a6e3a1"
                A(f"    {d}   {obs_v*100:>8.1f}%  {exp_v*100:>10.1f}%\n", col)

        # 现金流/造假检测
        A("\n【 🔬 经营现金流质量 & 造假风险 】\n","#f9e2af",True)
        for icon, msg in fraud["flags"]:
            col = "#a6e3a1" if icon=="✅" else "#f9e2af" if icon=="⚠️" else "#f38ba8"
            A(f"  {icon} {msg}\n", col)

        # 体外循环说明
        A("\n【 🔄 体外循环风险说明 】\n","#f9e2af",True)
        A("  体外循环是指企业通过关联方交易将资金从上市公司转移到\n","#a6adc8")
        A("  体外账户，再以收入或资产形式注回，虚增营收利润。\n","#a6adc8")
        A("  主要信号:\n","#6c7086")
        for sig in ["• 应收账款增速远超营收增速","• 经营现金流持续低于净利润",
                    "• 大额资本支出无法对应固定资产增加","• 与关联方大规模异常交易"]:
            A(f"  {sig}\n","#a6adc8")

        # 合规
        A("\n【 🏛️ 合规性 & 监管规避风险 】\n","#f9e2af",True)
        for icon, msg in compliance["flags"]:
            col = "#a6e3a1" if icon=="✅" else "#f9e2af" if icon=="⚠️" else "#f38ba8"
            A(f"  {icon} {msg}\n", col)

        A("\n【 ⚠️ 免责声明 】\n","#f9e2af",True)
        A("  本分析基于公开市场数据与统计模型，不构成投资建议。\n","#6c7086")
        A("  财务造假判断需结合审计报告、实地调研等多方信息综合评估。\n","#6c7086")

        # 缓存结果供估值使用
        self._integrity = integrity

    # ── Tab 估值分析 ────────────────────────────────────────────
    def _fill_valuation(self, info, symbol):
        integrity = getattr(self,"_integrity",{"score":50})
        if integrity["score"] < 35:
            for wgt in [self.dcf_text,self.pe_text,self.pb_text,
                        self.ev_text,self.ddm_text,self.val_summary]:
                wgt.clear()
                self._append(wgt,
                    "⚠️ 系统评分低于35分，财务数据可信度不足，不建议进行估值分析。\n"
                    "请先通过投票确认数据真实性，或参阅人工审计报告后再行估值。\n",
                    "#f38ba8", True)
            return
        self._do_valuation(info, symbol)

    def _do_valuation(self, info, symbol):
        current_price = info.get("currentPrice") or info.get("regularMarketPrice",0)
        engines = ValuationEngine()

        dcf_r  = engines.dcf(info, self.dcf_growth.value(),
                              self.dcf_terminal.value(),
                              self.dcf_discount.value(),
                              self.dcf_years.value())
        pe_r   = engines.pe_valuation(info)
        pb_r   = engines.pb_valuation(info)
        ev_r   = engines.ev_ebitda(info)
        ddm_r  = engines.ddm(info)

        def write_result(widget, result, color="#89b4fa"):
            widget.clear()
            A = lambda t,c="#cdd6f4",b=False: self._append(widget,t,c,b)
            if "error" in result:
                A(f"⚠️ {result['error']}\n","#f9e2af")
                return
            method = result.get("method","")
            fv     = result.get("fair_value")
            A("═"*60+"\n","#313244"); A(f"  {method}\n",color,True)
            A("═"*60+"\n\n","#313244")
            if fv:
                diff_pct = (fv - current_price)/current_price*100 if current_price else 0
                updown   = "🔼 低估" if diff_pct > 0 else "🔽 高估"
                col      = "#a6e3a1" if diff_pct > 0 else "#f38ba8"
                A(f"  当前价格:    "); A(f"{current_price}\n","#cdd6f4")
                A(f"  估算公平价值:"); A(f"{fv}\n",color,True)
                A(f"  偏离度:      "); A(f"{diff_pct:+.2f}%  {updown}\n",col,True)
                A("\n")
            for k,v in result.items():
                if k in ("method","fair_value","error","projections"): continue
                A(f"  {k:<28}","#6c7086"); A(f"{v}\n")
            if "projections" in result:
                A("\n  现金流预测:\n","#f9e2af",True)
                A(f"  {'年份':>6} {'预测FCF':>18} {'现值PV':>18}\n","#6c7086")
                A("  "+"─"*44+"\n","#313244")
                for p in result["projections"][:10]:
                    def fmt(v):
                        if abs(v)>=1e9: return f"{v/1e9:.3f}B"
                        if abs(v)>=1e6: return f"{v/1e6:.3f}M"
                        return f"{v:,.0f}"
                    A(f"  {p['year']:>6}  {fmt(p['fcf']):>18}  {fmt(p['pv']):>18}\n")

        write_result(self.dcf_text, dcf_r,  "#89b4fa")
        write_result(self.pe_text,  pe_r,   "#f9e2af")
        write_result(self.pb_text,  pb_r,   "#fab387")
        write_result(self.ev_text,  ev_r,   "#cba6f7")
        write_result(self.ddm_text, ddm_r,  "#a6e3a1")

        # 综合汇总
        w = self.val_summary; w.clear()
        A = lambda t,c="#cdd6f4",b=False: self._append(w,t,c,b)
        A("═"*68+"\n","#313244"); A(f"  💰 {symbol} 估值综合汇总\n","#89b4fa",True)
        A("═"*68+"\n\n","#313244")
        A(f"  {'方法':<22} {'公平价值':>12} {'当前价':>12} {'偏离%':>10}\n","#6c7086")
        A("  "+"─"*58+"\n","#313244")
        fair_vals = []
        for r, name in [(dcf_r,"DCF"),(pe_r,"P/E"),(pb_r,"P/B"),(ev_r,"EV/EBITDA"),(ddm_r,"DDM")]:
            fv = r.get("fair_value") if "error" not in r else None
            if fv and fv > 0 and current_price:
                pct = (fv - current_price)/current_price*100
                col = "#a6e3a1" if pct > 0 else "#f38ba8"
                A(f"  {name:<22}"); A(f"{fv:>12.2f}","#cdd6f4")
                A(f"{current_price:>12.2f}","#cdd6f4"); A(f"{pct:>+10.2f}%\n",col)
                fair_vals.append(fv)
            elif "error" in r:
                A(f"  {name:<22}"); A(f"{'N/A':>12}  {'N/A':>12}  {'—':>10}\n","#6c7086")
        if fair_vals:
            avg = sum(fair_vals)/len(fair_vals)
            pct_avg = (avg - current_price)/current_price*100 if current_price else 0
            col = "#a6e3a1" if pct_avg > 0 else "#f38ba8"
            A("  "+"─"*58+"\n","#313244")
            A(f"  {'加权平均估值':<22}"); A(f"{avg:>12.2f}","#89b4fa",True)
            A(f"{current_price:>12.2f}"); A(f"{pct_avg:>+10.2f}%\n",col,True)
            A("\n  综合判断: ","#f9e2af",True)
            if   pct_avg >  25: A("🔥 明显低估，具有较高安全边际\n","#a6e3a1",True)
            elif pct_avg >   5: A("📈 略有低估，可关注\n","#a6e3a1")
            elif pct_avg >  -5: A("⚖️ 估值合理，处于公平价值区间\n","#f9e2af")
            elif pct_avg > -25: A("📉 略有高估，需谨慎\n","#fab387")
            else:               A("⚠️ 明显高估，风险较高\n","#f38ba8",True)

    def recalc_valuation(self):
        if self._cur_info:
            self._do_valuation(self._cur_info, self._cur_symbol)

    # ── Tab 宏观因素 ────────────────────────────────────────────
    def _fill_macro(self, info):
        # 清除旧 Tab
        while self.macro_sub_tabs.count():
            self.macro_sub_tabs.removeTab(0)

        quote_type = info.get("quoteType","EQUITY")
        factors    = MacroAnalyzer.get_factors(quote_type)
        icon_map   = {
            "地缘政治":"🌍","运输与供应链":"🚢","货币与利率":"💵",
            "行业周期":"🔄","气候与季节":"🌦","美元与通胀":"📊",
            "隐含波动率":"📈","时间价值衰减":"⏳","地缘与政策事件":"🏛️",
            "监管与合规":"⚖️","链上数据":"🔗","宏观相关性":"🌐",
            "技术与分叉":"⚙️","货币政策差异":"🏦","贸易与经常账户":"📦",
            "地缘政治避险":"🛡️","宏观经济":"📊","流动性与利率":"💧",
            "地缘与政策":"🗺️","跟踪误差":"📐","成份股集中度":"🎯",
            "利率风险":"📉","信用风险":"🔴","地缘与通胀":"🌍",
            "运输与仓储":"🏭"
        }
        for category, points in factors.items():
            tab_widget = QWidget()
            scroll = QScrollArea(); scroll.setWidgetResizable(True)
            scroll.setStyleSheet("QScrollArea{border:none;background:#181825;}")
            inner = QWidget(); inner.setStyleSheet("background:#181825;")
            vl = QVBoxLayout(inner); vl.setContentsMargins(16,12,16,12); vl.setSpacing(10)

            txt = QTextEdit(); txt.setReadOnly(True)
            txt.setStyleSheet("background:#181825;color:#cdd6f4;border:none;"
                              "font-family:'Segoe UI';font-size:10pt;")
            A = lambda t,c="#cdd6f4",b=False,wgt=txt: self._append(wgt,t,c,b)
            icon = icon_map.get(category,"📌")
            A(f"{icon}  {category}\n","#89b4fa",True)
            A("─"*60+"\n","#313244")
            for i, pt in enumerate(points, 1):
                A(f"\n  {i}. ","#f9e2af",True); A(f"{pt}\n","#cdd6f4")

            A("\n\n  📌 延伸分析建议\n","#cba6f7",True)
            A("─"*60+"\n","#313244")
            suggestions = self._get_suggestions(category, info)
            for sg in suggestions:
                A(f"  → {sg}\n","#a6adc8")

            vl.addWidget(txt)
            scroll.setWidget(inner)
            tl = QVBoxLayout(tab_widget); tl.setContentsMargins(0,0,0,0)
            tl.addWidget(scroll)
            self.macro_sub_tabs.addTab(tab_widget, f"{icon} {category}")

    def _get_suggestions(self, category: str, info: dict) -> list:
        sector  = info.get("sector","")
        country = info.get("country","")
        qt      = info.get("quoteType","")
        base = {
            "地缘政治":     [f"关注{country}与主要贸易伙伴的外交关系变化",
                             "跟踪MSCI地缘政治风险指数（GPRI）",
                             "评估营收中来自高风险地区的比例"],
            "运输与供应链": ["参考波罗的海干散货指数（BDI）走势",
                             "关注上海出口集装箱运价指数（SCFI）",
                             f"分析{sector}行业库存周转数据是否出现异常"],
            "货币与利率":   ["关注联邦基金利率期货隐含的未来路径",
                             "评估公司债券久期敞口对利率变动的敏感性",
                             "分析美元指数（DXY）对跨国营收的影响"],
            "隐含波动率":   ["查看IV Rank/IV Percentile判断期权定价水平",
                             "财报日前后IV通常出现骤升骤降（IV Crush）",
                             "使用Delta对冲策略降低方向性风险"],
            "链上数据":     ["参考Glassnode / CryptoQuant提供的链上指标",
                             "关注交易所储备量变化反映的买卖压力",
                             "分析鲸鱼地址持仓变化"],
            "利率风险":     ["计算修正久期（Modified Duration）量化利率敏感性",
                             "关注收益率曲线形态（平坦/倒挂/陡峭）",
                             "评估通胀保值债券（TIPS）相对吸引力"],
        }
        return base.get(category, [
            f"结合{sector or qt}行业特性深入研究该因素",
            "建议查阅最新宏观研报及行业分析报告",
            "关注相关宏观数据发布时间窗口（FOMC / CPI / PMI）"
        ])

    # ── Tab 期权数据 ────────────────────────────────────────────
    def _fill_options(self, ticker, info):
        w = self.opt_text; w.clear()
        A = lambda t,c="#cdd6f4",b=False: self._append(w,t,c,b)
        A("═"*68+"\n","#313244"); A("  ⚙ 期权 / 合约 信息\n","#89b4fa",True)
        A("═"*68+"\n\n","#313244")
        if info.get("quoteType","").upper() == "FUTURE":
            A("【 期货合约信息 】\n","#f9e2af",True)
            for k in ["contractSymbol","underlyingSymbol","expireDate",
                      "openInterest","contractSize","currency"]:
                A(f"  {k:<30}","#6c7086"); A(f"{info.get(k,'N/A')}\n")
        try:
            expirations = ticker.options or []
        except: expirations = []
        if expirations:
            A("\n【 可用期权到期日 】\n","#f9e2af",True)
            for exp in expirations: A(f"  📅 {exp}\n","#cba6f7")
            for df_attr, label in [("calls","看涨 Call"),("puts","看跌 Put")]:
                A(f"\n【 {expirations[0]}  {label}  前10条 】\n","#f9e2af",True)
                A(f"  {'Strike':>10} {'Last':>10} {'Bid':>10} {'Ask':>10}"
                  f" {'Volume':>10} {'OI':>10} {'IV':>10}\n","#6c7086")
                A("  "+"─"*72+"\n","#313244")
                try:
                    chain = ticker.option_chain(expirations[0])
                    for _,r in getattr(chain,df_attr).head(10).iterrows():
                        iv  = f"{r.get('impliedVolatility',0)*100:.1f}%" if r.get('impliedVolatility') else "N/A"
                        chg = r.get('change',0) or 0
                        col = "#a6e3a1" if chg>=0 else "#f38ba8"
                        A(f"  {r.get('strike',0):>10.2f}","#cdd6f4")
                        A(f" {r.get('lastPrice',0):>10.4f}",col)
                        A(f" {r.get('bid',0):>10.4f} {r.get('ask',0):>10.4f}"
                          f" {int(r.get('volume',0) or 0):>10,}"
                          f" {int(r.get('openInterest',0) or 0):>10,}"
                          f" {iv:>10}\n","#cdd6f4")
                except Exception as e: A(f"  获取失败: {e}\n","#f38ba8")
        else:
            A("  该标的无期权数据\n","#6c7086")

    # ── Tab 原始JSON ────────────────────────────────────────────
    def _fill_raw(self, info):
        try:    pretty = json.dumps(info, indent=2, ensure_ascii=False, default=str)
        except: pretty = str(info)
        self.raw_text.setPlainText(pretty)

    # ── 投票系统 ────────────────────────────────────────────────
    def open_vote(self):
        if not self._cur_symbol: return
        score = getattr(self,"_integrity",{"score":50})["score"]
        dlg = VoteDialog(self._cur_symbol, score, self)
        dlg.vote_submitted.connect(self._record_vote)
        dlg.exec_()

    def _record_vote(self, symbol, vote_score):
        if symbol not in self._vote_db:
            self._vote_db[symbol] = []
        self._vote_db[symbol].append(vote_score)
        self._update_vote_display(symbol)
        QMessageBox.information(self,"投票成功",
            f"您的投票已记录！\n当前市场共 {len(self._vote_db[symbol])} 票\n"
            f"市场平均真实度: {sum(self._vote_db[symbol])/len(self._vote_db[symbol]):.1f} / 100")

    def _update_vote_display(self, symbol):
        votes = self._vote_db.get(symbol,[])
        if votes:
            avg = sum(votes)/len(votes)
            col = "#a6e3a1" if avg>=65 else "#f9e2af" if avg>=40 else "#f38ba8"
            self.mkt_avg_lbl.setText(f"<span style='color:{col};font-weight:bold'>"
                                     f"{avg:.1f} / 100</span>")
            self.mkt_cnt_lbl.setText(f"{len(votes)} 票")
        else:
            self.mkt_avg_lbl.setText("尚无投票数据")
            self.mkt_cnt_lbl.setText("0 票")


# ══════════════════════════════════════════════════════════════════
#  入口
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    win = FinancialDataFetcher()
    win.show()
    sys.exit(app.exec_())import json
from datetime import datetime
import yfinance as yf
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QTabWidget,
    QTextEdit, QStatusBar, QProgressBar, QFrame, QScrollArea,
    QGridLayout, QSizePolicy, QMessageBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QPalette, QTextCharFormat, QTextCursor


# ── 后台数据抓取线程 ──────────────────────────────────────────────
class FetchWorker(QThread):
    result_ready  = pyqtSignal(object, object, str)   # ticker, info, symbol
    error_occurred = pyqtSignal(str)

    def __init__(self, symbol):
        super().__init__()
        self.symbol = symbol

    def run(self):
        try:
            ticker = yf.Ticker(self.symbol)
            info   = ticker.info
            price  = info.get("currentPrice") or info.get("regularMarketPrice")
            if not info or price is None:
                hist = ticker.history(period="5d")
                if hist.empty:
                    raise ValueError(f"未找到 '{self.symbol}' 的数据，请检查代码是否正确")
            self.result_ready.emit(ticker, info, self.symbol)
        except Exception as e:
            self.error_occurred.emit(str(e))


# ── 主窗口 ────────────────────────────────────────────────────────
class FinancialDataFetcher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("金融衍生品数据查询系统 · Yahoo Finance")
        self.setMinimumSize(1100, 780)
        self.worker = None
        self._apply_dark_theme()
        self._build_ui()

    # ── 全局暗色主题 ─────────────────────────────────────────────
    def _apply_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e2e;
                color: #cdd6f4;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }
            QLineEdit {
                background: #313244;
                border: 1px solid #45475a;
                border-radius: 5px;
                padding: 5px 10px;
                color: #cdd6f4;
                font-size: 11pt;
            }
            QLineEdit:focus { border: 1px solid #89b4fa; }
            QPushButton {
                background: #89b4fa;
                color: #1e1e2e;
                border: none;
                border-radius: 5px;
                padding: 6px 16px;
                font-weight: bold;
            }
            QPushButton:hover   { background: #74c7ec; }
            QPushButton:pressed { background: #b4befe; }
            QPushButton:disabled { background: #45475a; color: #6c7086; }
            QPushButton#quick_btn {
                background: #313244;
                color: #cdd6f4;
                font-size: 9pt;
                padding: 3px 10px;
                border-radius: 4px;
            }
            QPushButton#quick_btn:hover { background: #45475a; }
            QComboBox {
                background: #313244;
                border: 1px solid #45475a;
                border-radius: 5px;
                padding: 5px 10px;
                color: #cdd6f4;
            }
            QComboBox:focus { border: 1px solid #89b4fa; }
            QComboBox QAbstractItemView {
                background: #313244;
                selection-background-color: #89b4fa;
                selection-color: #1e1e2e;
                border: 1px solid #45475a;
            }
            QComboBox::drop-down { border: none; }
            QTabWidget::pane {
                border: 1px solid #313244;
                border-radius: 6px;
                background: #181825;
            }
            QTabBar::tab {
                background: #313244;
                color: #cdd6f4;
                padding: 8px 20px;
                border-radius: 4px;
                margin-right: 3px;
            }
            QTabBar::tab:selected { background: #89b4fa; color: #1e1e2e; font-weight: bold; }
            QTabBar::tab:hover:!selected { background: #45475a; }
            QTextEdit {
                background: #181825;
                color: #cdd6f4;
                border: none;
                font-family: Consolas;
                font-size: 10pt;
            }
            QStatusBar {
                background: #181825;
                color: #6c7086;
                font-size: 9pt;
            }
            QProgressBar {
                background: #313244;
                border: none;
                height: 3px;
            }
            QProgressBar::chunk { background: #89b4fa; }
            QLabel#header_title {
                color: #89b4fa;
                font-size: 16pt;
                font-weight: bold;
            }
            QLabel#header_sub {
                color: #6c7086;
                font-size: 9pt;
            }
            QFrame#header_frame {
                background: #181825;
                border-bottom: 1px solid #313244;
            }
            QFrame#divider {
                background: #313244;
                max-height: 1px;
            }
            QLabel#section_label {
                color: #a6e3a1;
                font-weight: bold;
            }
        """)

    # ── 构建界面 ──────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Header ────────────────────────────────────────────────
        header = QFrame()
        header.setObjectName("header_frame")
        header.setFixedHeight(58)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 0, 20, 0)
        title = QLabel("📈 金融衍生品数据查询系统")
        title.setObjectName("header_title")
        sub = QLabel("Powered by Yahoo Finance")
        sub.setObjectName("header_sub")
        h_layout.addWidget(title)
        h_layout.addStretch()
        h_layout.addWidget(sub)
        main_layout.addWidget(header)

        # ── 输入区 ────────────────────────────────────────────────
        input_area = QWidget()
        input_area.setStyleSheet("background:#1e1e2e;")
        input_layout = QVBoxLayout(input_area)
        input_layout.setContentsMargins(20, 12, 20, 4)
        input_layout.setSpacing(8)

        row1 = QHBoxLayout()
        row1.setSpacing(10)

        lbl_type = QLabel("品种类型:")
        lbl_type.setObjectName("section_label")
        self.asset_combo = QComboBox()
        self.asset_combo.setFixedWidth(155)
        self.asset_combo.addItems([
            "股票 Stock", "期货 Futures", "期权 Options",
            "债券 Bond", "ETF", "外汇 Forex", "指数 Index", "加密货币 Crypto"
        ])

        lbl_code = QLabel("标的代码:")
        lbl_code.setObjectName("section_label")
        self.ticker_input = QLineEdit()
        self.ticker_input.setPlaceholderText("输入代码，如 AAPL / BTC-USD / GC=F …")
        self.ticker_input.setFixedWidth(260)
        self.ticker_input.returnPressed.connect(self.fetch_data)

        self.fetch_btn = QPushButton("🔍 查询")
        self.fetch_btn.setFixedWidth(90)
        self.fetch_btn.clicked.connect(self.fetch_data)

        self.clear_btn = QPushButton("🗑 清空")
        self.clear_btn.setFixedWidth(80)
        self.clear_btn.setStyleSheet(
            "QPushButton{background:#313244;color:#cdd6f4;}"
            "QPushButton:hover{background:#45475a;}")
        self.clear_btn.clicked.connect(self.clear_all)

        row1.addWidget(lbl_type)
        row1.addWidget(self.asset_combo)
        row1.addSpacing(10)
        row1.addWidget(lbl_code)
        row1.addWidget(self.ticker_input)
        row1.addWidget(self.fetch_btn)
        row1.addWidget(self.clear_btn)
        row1.addStretch()
        input_layout.addLayout(row1)

        # 快捷按钮
        row2 = QHBoxLayout()
        row2.setSpacing(5)
        row2.addWidget(QLabel("快捷:"))
        quicklist = [
            ("AAPL",   "#f38ba8"), ("TSLA",    "#fab387"),
            ("BTC-USD","#a6e3a1"), ("GC=F",    "#f9e2af"),
            ("SPY",    "#89b4fa"), ("EURUSD=X","#cba6f7"),
            ("^SPX",   "#74c7ec"), ("0700.HK", "#eba0ac"),
            ("600519.SS","#f9e2af"),
        ]
        for sym, color in quicklist:
            btn = QPushButton(sym)
            btn.setObjectName("quick_btn")
            btn.setStyleSheet(
                f"QPushButton#quick_btn{{color:{color};}}"
                f"QPushButton#quick_btn:hover{{background:#45475a;}}")
            btn.setFixedHeight(24)
            btn.clicked.connect(lambda _, s=sym: self.quick_fill(s))
            row2.addWidget(btn)
        row2.addStretch()
        input_layout.addLayout(row2)
        main_layout.addWidget(input_area)

        # 分割线
        div = QFrame()
        div.setObjectName("divider")
        div.setFrameShape(QFrame.HLine)
        main_layout.addWidget(div)

        # ── 进度条 ────────────────────────────────────────────────
        self.progress = QProgressBar()
        self.progress.setFixedHeight(3)
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        main_layout.addWidget(self.progress)

        # ── Tab 区域 ──────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.info_text = QTextEdit(); self.info_text.setReadOnly(True)
        self.fin_text  = QTextEdit(); self.fin_text.setReadOnly(True)
        self.opt_text  = QTextEdit(); self.opt_text.setReadOnly(True)
        self.raw_text  = QTextEdit(); self.raw_text.setReadOnly(True)
        self.raw_text.setStyleSheet(
            "background:#181825; color:#a6e3a1; font-family:Consolas; font-size:9pt;")

        self.tabs.addTab(self.info_text, "📋  基本信息")
        self.tabs.addTab(self.fin_text,  "💹  财务指标")
        self.tabs.addTab(self.opt_text,  "⚙   期权数据")
        self.tabs.addTab(self.raw_text,  "🗂   原始 JSON")

        tab_wrapper = QWidget()
        tw_layout = QVBoxLayout(tab_wrapper)
        tw_layout.setContentsMargins(20, 8, 20, 8)
        tw_layout.addWidget(self.tabs)
        main_layout.addWidget(tab_wrapper, stretch=1)

        # ── 状态栏 ────────────────────────────────────────────────
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 · 请输入标的代码并点击查询")

    # ── 快捷填入 ──────────────────────────────────────────────────
    def quick_fill(self, symbol):
        self.ticker_input.setText(symbol)
        self.fetch_data()

    # ── 清空 ──────────────────────────────────────────────────────
    def clear_all(self):
        self.ticker_input.clear()
        for w in [self.info_text, self.fin_text, self.opt_text, self.raw_text]:
            w.clear()
        self.status_bar.showMessage("就绪 · 请输入标的代码并点击查询")

    # ── 查询 ──────────────────────────────────────────────────────
    def fetch_data(self):
        symbol = self.ticker_input.text().strip().upper()
        if not symbol:
            QMessageBox.warning(self, "提示", "请输入标的代码，例如：AAPL、BTC-USD、GC=F")
            return
        self.fetch_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.status_bar.showMessage(f"正在查询 {symbol} …")

        self.worker = FetchWorker(symbol)
        self.worker.result_ready.connect(self._on_result)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.start()

    # ── 数据回调 ──────────────────────────────────────────────────
    def _on_result(self, ticker, info, symbol):
        self.progress.setVisible(False)
        self.fetch_btn.setEnabled(True)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.status_bar.showMessage(f"✅  {symbol} 数据加载成功  ·  {ts}")
        self._fill_basic_info(info, symbol)
        self._fill_financial(info, symbol)
        self._fill_options(ticker, info)
        self._fill_raw(info)

    # ── 错误回调 ──────────────────────────────────────────────────
    def _on_error(self, msg):
        self.progress.setVisible(False)
        self.fetch_btn.setEnabled(True)
        self.status_bar.showMessage(f"❌ 查询失败: {msg}")
        QMessageBox.critical(self, "查询失败",
            f"无法获取数据:\n{msg}\n\n"
            "代码示例:\n"
            "  股票:    AAPL / 0700.HK / 600519.SS\n"
            "  期货:    GC=F (黄金)  CL=F (原油)\n"
            "  期权:    AAPL240119C00150000\n"
            "  债券:    ^TNX (10年美债)\n"
            "  加密:    BTC-USD / ETH-USD\n"
            "  外汇:    EURUSD=X\n"
            "  指数:    ^SPX / ^DJI / ^HSI")

    # ── 辅助：带颜色插入 ─────────────────────────────────────────
    @staticmethod
    def _append(widget: QTextEdit, text: str, color: str = "#cdd6f4",
                bold: bool = False, mono: bool = False):
        cur = widget.textCursor()
        cur.movePosition(QTextCursor.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        if bold:
            fmt.setFontWeight(QFont.Bold)
        if mono:
            fmt.setFontFamily("Consolas")
        cur.insertText(text, fmt)
        widget.setTextCursor(cur)

    # ── Tab1 基本信息 ─────────────────────────────────────────────
    def _fill_basic_info(self, info, symbol):
        w = self.info_text
        w.clear()
        A = lambda t, c="#cdd6f4", b=False: self._append(w, t, c, b)

        price      = info.get("currentPrice") or info.get("regularMarketPrice", "N/A")
        prev_close = info.get("previousClose", None)
        currency   = info.get("currency", "")
        change = change_pct = "N/A"
        c_color = "#cdd6f4"
        if price != "N/A" and prev_close:
            try:
                diff = price - prev_close
                change     = f"{diff:+.4f}"
                change_pct = f"{diff / prev_close * 100:+.2f}%"
                c_color    = "#a6e3a1" if diff >= 0 else "#f38ba8"
            except: pass

        A("═" * 68 + "\n", "#313244")
        A(f"  🏷  {info.get('longName', symbol)}  ({symbol})\n", "#89b4fa", True)
        A(f"  📌 类型: ", "#6c7086"); A(info.get("quoteType","N/A"), "#cba6f7")
        A(f"  |  交易所: ", "#6c7086"); A(info.get("exchange","N/A"), "#cba6f7")
        A(f"  |  币种: ", "#6c7086");  A(f"{currency}\n", "#cba6f7")
        A("═" * 68 + "\n\n", "#313244")

        A("【 实时行情 】\n", "#f9e2af", True)

        def row(label, val, val_color="#cdd6f4"):
            A(f"  {label:<30}", "#6c7086")
            A(f"{val}\n", val_color)

        row("当前价格", f"{price}  {currency}", "#a6e3a1" if price else "#cdd6f4")
        row("涨跌额 / 涨跌幅", f"{change}  /  {change_pct}", c_color)
        row("开盘价",     info.get("open",      "N/A"))
        row("昨收价",     info.get("previousClose", "N/A"))
        row("日内最高",   info.get("dayHigh",    "N/A"), "#a6e3a1")
        row("日内最低",   info.get("dayLow",     "N/A"), "#f38ba8")
        row("52周最高",   info.get("fiftyTwoWeekHigh", "N/A"), "#a6e3a1")
        row("52周最低",   info.get("fiftyTwoWeekLow",  "N/A"), "#f38ba8")

        vol = info.get("volume")
        row("成交量",      f"{vol:,}" if vol else "N/A")
        avg_vol = info.get("averageVolume10days")
        row("平均成交量(10日)", f"{avg_vol:,}" if avg_vol else "N/A")

        A("\n【 标的基本信息 】\n", "#f9e2af", True)
        row("行业",     info.get("industry", "N/A"))
        row("板块",     info.get("sector",   "N/A"))
        row("所在国家", info.get("country",  "N/A"))
        emp = info.get("fullTimeEmployees")
        row("员工人数", f"{emp:,}" if emp else "N/A")
        row("网站",     info.get("website",  "N/A"), "#89b4fa")

        A("\n【 公司简介 】\n", "#f9e2af", True)
        desc = info.get("longBusinessSummary", "暂无描述")
        # 每行约 90 字符自动折行
        import textwrap
        for line in textwrap.wrap(desc, width=90):
            A(f"  {line}\n", "#a6adc8")

    # ── Tab2 财务指标 ─────────────────────────────────────────────
    def _fill_financial(self, info, symbol):
        w = self.fin_text
        w.clear()
        A = lambda t, c="#cdd6f4", b=False: self._append(w, t, c, b)

        def fmt_large(v):
            if isinstance(v, (int, float)):
                if abs(v) >= 1e12: return f"{v/1e12:.3f} T"
                if abs(v) >= 1e9:  return f"{v/1e9:.3f} B"
                if abs(v) >= 1e6:  return f"{v/1e6:.3f} M"
                return f"{v:,.2f}"
            return str(v)

        def row(label, key, fmt=None, val_color="#cdd6f4"):
            val = info.get(key, "N/A")
            if val != "N/A" and fmt:
                try: val = fmt(val)
                except: pass
            A(f"  {label:<34}", "#6c7086")
            A(f"{val}\n", val_color)

        A("═" * 68 + "\n", "#313244")
        A(f"  💹 {symbol} 财务指标摘要\n", "#89b4fa", True)
        A("═" * 68 + "\n\n", "#313244")

        A("【 估值指标 】\n", "#f9e2af", True)
        row("市盈率 (TTM)",    "trailingPE",  lambda v: f"{v:.2f}x")
        row("预期市盈率",      "forwardPE",   lambda v: f"{v:.2f}x")
        row("市净率",          "priceToBook", lambda v: f"{v:.2f}x")
        row("市销率 (TTM)",    "priceToSalesTrailing12Months", lambda v: f"{v:.2f}x")
        row("PEG 比率",        "pegRatio",    lambda v: f"{v:.2f}")
        row("企业价值 (EV)",   "enterpriseValue", fmt_large)

        A("\n【 盈利能力 】\n", "#f9e2af", True)
        row("毛利率",          "grossMargins",     lambda v: f"{v*100:.2f}%", "#a6e3a1")
        row("营业利润率",      "operatingMargins", lambda v: f"{v*100:.2f}%", "#a6e3a1")
        row("净利润率",        "profitMargins",    lambda v: f"{v*100:.2f}%", "#a6e3a1")
        row("ROE",             "returnOnEquity",   lambda v: f"{v*100:.2f}%", "#a6e3a1")
        row("ROA",             "returnOnAssets",   lambda v: f"{v*100:.2f}%", "#a6e3a1")

        A("\n【 规模数据 】\n", "#f9e2af", True)
        row("总市值",          "marketCap",          fmt_large)
        row("总营收 (TTM)",    "totalRevenue",        fmt_large)
        row("毛利润",          "grossProfits",        fmt_large)
        row("净利润",          "netIncomeToCommon",   fmt_large)
        row("自由现金流",      "freeCashflow",        fmt_large)
        row("总现金",          "totalCash",           fmt_large)
        row("总债务",          "totalDebt",           fmt_large)

        A("\n【 股息分红 】\n", "#f9e2af", True)
        row("股息率",          "dividendYield", lambda v: f"{v*100:.2f}%")
        row("每股股息",        "dividendRate",  lambda v: f"{v:.4f}")
        row("派息比例",        "payoutRatio",   lambda v: f"{v*100:.2f}%")
        ex = info.get("exDividendDate")
        A(f"  {'最近除息日':<34}", "#6c7086")
        try:
            A(f"{datetime.fromtimestamp(ex).strftime('%Y-%m-%d')}\n" if ex else "N/A\n")
        except:
            A("N/A\n")

        A("\n【 技术指标 】\n", "#f9e2af", True)
        row("50日均线",        "fiftyDayAverage",      lambda v: f"{v:.4f}")
        row("200日均线",       "twoHundredDayAverage", lambda v: f"{v:.4f}")
        row("Beta (5年/月)",   "beta",                 lambda v: f"{v:.4f}")
        row("52周涨跌幅",      "52WeekChange",         lambda v: f"{v*100:+.2f}%",
            "#a6e3a1" if (info.get("52WeekChange") or 0) >= 0 else "#f38ba8")

    # ── Tab3 期权数据 ─────────────────────────────────────────────
    def _fill_options(self, ticker, info):
        w = self.opt_text
        w.clear()
        A = lambda t, c="#cdd6f4", b=False: self._append(w, t, c, b)

        A("═" * 68 + "\n", "#313244")
        A("  ⚙ 期权 / 合约 信息\n", "#89b4fa", True)
        A("═" * 68 + "\n\n", "#313244")

        if info.get("quoteType", "").upper() == "FUTURE":
            A("【 期货合约信息 】\n", "#f9e2af", True)
            for k in ["contractSymbol","underlyingSymbol","expireDate",
                      "openInterest","contractSize","currency"]:
                A(f"  {k:<30}", "#6c7086")
                A(f"{info.get(k,'N/A')}\n")

        try:
            expirations = ticker.options
        except:
            expirations = []

        if expirations:
            A("\n【 可用期权到期日 】\n", "#f9e2af", True)
            for exp in expirations:
                A(f"  📅 {exp}\n", "#cba6f7")

            # 最近到期日期权链
            for opt_type, label, df_attr in [
                ("看涨 Call", "calls"), ("看跌 Put", "puts")
            ]:
                A(f"\n【 {expirations[0]}  {opt_type}  前10条 】\n", "#f9e2af", True)
                A(f"  {'Strike':>10} {'Last':>10} {'Bid':>10} {'Ask':>10}"
                  f" {'Volume':>10} {'OI':>10} {'IV':>10}\n", "#6c7086")
                A("  " + "─" * 72 + "\n", "#313244")
                try:
                    chain = ticker.option_chain(expirations[0])
                    rows  = getattr(chain, df_attr).head(10)
                    for _, r in rows.iterrows():
                        iv  = f"{r.get('impliedVolatility',0)*100:.1f}%" if r.get('impliedVolatility') else "N/A"
                        chg = r.get('change', 0) or 0
                        color = "#a6e3a1" if chg >= 0 else "#f38ba8"
                        A(f"  {r.get('strike',0):>10.2f}", "#cdd6f4")
                        A(f" {r.get('lastPrice',0):>10.4f}", color)
                        A(f" {r.get('bid',0):>10.4f}"
                          f" {r.get('ask',0):>10.4f}"
                          f" {int(r.get('volume',0) or 0):>10,}"
                          f" {int(r.get('openInterest',0) or 0):>10,}"
                          f" {iv:>10}\n", "#cdd6f4")
                except Exception as e:
                    A(f"  获取期权链失败: {e}\n", "#f38ba8")
        else:
            A("  该标的无期权数据（期货/加密/外汇标的通常无期权链）\n", "#6c7086")

    # ── Tab4 原始JSON ─────────────────────────────────────────────
    def _fill_raw(self, info):
        try:
            pretty = json.dumps(info, indent=2, ensure_ascii=False, default=str)
        except:
            pretty = str(info)
        self.raw_text.setPlainText(pretty)


# ── 入口 ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    win = FinancialDataFetcher()
    win.show()
    sys.exit(app.exec_())
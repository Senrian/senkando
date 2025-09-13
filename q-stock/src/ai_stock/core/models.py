"""
核心数据模型定义
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
import pandas as pd

class MarketType(Enum):
    """市场类型"""
    SHANGHAI = "SH"  # 上海证券交易所
    SHENZHEN = "SZ"  # 深圳证券交易所
    BEIJING = "BJ"   # 北京证券交易所
    HONGKONG = "HK"  # 香港证券交易所
    NASDAQ = "NASDAQ"
    NYSE = "NYSE"

class SecurityType(Enum):
    """证券类型"""
    STOCK = "stock"      # 股票
    ETF = "etf"          # ETF
    INDEX = "index"      # 指数
    BOND = "bond"        # 债券
    FUTURE = "future"    # 期货
    OPTION = "option"    # 期权

class OrderType(Enum):
    """订单类型"""
    MARKET = "market"    # 市价单
    LIMIT = "limit"      # 限价单
    STOP = "stop"        # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单

class OrderSide(Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"      # 待处理
    SUBMITTED = "submitted"  # 已提交
    PARTIAL = "partial"      # 部分成交
    FILLED = "filled"        # 完全成交
    CANCELLED = "cancelled"  # 已取消
    REJECTED = "rejected"    # 已拒绝

@dataclass
class Security:
    """证券信息"""
    symbol: str                    # 证券代码
    name: str                      # 证券名称
    market: MarketType            # 市场
    security_type: SecurityType   # 证券类型
    currency: str = "CNY"         # 货币
    lot_size: int = 100          # 每手股数
    tick_size: float = 0.01      # 最小价格变动
    is_active: bool = True       # 是否活跃
    
    @property
    def full_symbol(self) -> str:
        """完整证券代码"""
        return f"{self.symbol}.{self.market.value}"

@dataclass
class MarketData:
    """市场数据"""
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: float = 0.0          # 成交金额
    pre_close: Optional[float] = None  # 前收盘价
    
    @property
    def change(self) -> Optional[float]:
        """涨跌额"""
        if self.pre_close is not None:
            return self.close - self.pre_close
        return None
    
    @property
    def change_pct(self) -> Optional[float]:
        """涨跌幅"""
        if self.pre_close is not None and self.pre_close != 0:
            return (self.close - self.pre_close) / self.pre_close
        return None

@dataclass
class Order:
    """订单"""
    order_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: int
    price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0
    avg_fill_price: float = 0.0
    commission: float = 0.0
    created_time: datetime = field(default_factory=datetime.now)
    updated_time: Optional[datetime] = None
    strategy_id: Optional[str] = None
    notes: str = ""
    
    @property
    def remaining_quantity(self) -> int:
        """剩余数量"""
        return self.quantity - self.filled_quantity
    
    @property
    def is_filled(self) -> bool:
        """是否完全成交"""
        return self.filled_quantity >= self.quantity

@dataclass
class Position:
    """持仓"""
    symbol: str
    quantity: int                 # 持仓数量（正数为多头，负数为空头）
    avg_cost: float              # 平均成本
    market_value: float          # 市值
    unrealized_pnl: float        # 未实现盈亏
    realized_pnl: float = 0.0    # 已实现盈亏
    last_price: float = 0.0      # 最新价格
    updated_time: datetime = field(default_factory=datetime.now)
    
    @property
    def is_long(self) -> bool:
        """是否多头"""
        return self.quantity > 0
    
    @property
    def is_short(self) -> bool:
        """是否空头"""
        return self.quantity < 0
    
    @property
    def total_pnl(self) -> float:
        """总盈亏"""
        return self.realized_pnl + self.unrealized_pnl

@dataclass
class Portfolio:
    """投资组合"""
    account_id: str
    total_value: float           # 总资产
    available_cash: float        # 可用现金
    positions: Dict[str, Position] = field(default_factory=dict)
    orders: List[Order] = field(default_factory=list)
    updated_time: datetime = field(default_factory=datetime.now)
    
    @property
    def market_value(self) -> float:
        """市值"""
        return sum(pos.market_value for pos in self.positions.values())
    
    @property
    def total_pnl(self) -> float:
        """总盈亏"""
        return sum(pos.total_pnl for pos in self.positions.values())
    
    @property
    def position_count(self) -> int:
        """持仓数量"""
        return len([pos for pos in self.positions.values() if pos.quantity != 0])

@dataclass
class TradingSignal:
    """交易信号"""
    symbol: str
    signal_type: str             # 信号类型：buy, sell, hold
    strength: float              # 信号强度 (0-1)
    price: Optional[float] = None
    quantity: Optional[int] = None
    confidence: float = 0.5      # 置信度
    source: str = "unknown"      # 信号来源
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_buy_signal(self) -> bool:
        return self.signal_type.lower() == "buy"
    
    @property
    def is_sell_signal(self) -> bool:
        return self.signal_type.lower() == "sell"

@dataclass
class ModelPrediction:
    """模型预测结果"""
    symbol: str
    model_name: str
    prediction_type: str         # 预测类型：price, return, direction
    predicted_value: float
    confidence: float
    features_used: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class RiskMetrics:
    """风险指标"""
    symbol: Optional[str] = None  # None表示组合级别
    var_1d: float = 0.0          # 1日VaR
    var_5d: float = 0.0          # 5日VaR
    max_drawdown: float = 0.0    # 最大回撤
    sharpe_ratio: float = 0.0    # 夏普比率
    volatility: float = 0.0      # 波动率
    beta: float = 0.0            # Beta值
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class PerformanceMetrics:
    """绩效指标"""
    total_return: float = 0.0    # 总收益率
    annual_return: float = 0.0   # 年化收益率
    max_drawdown: float = 0.0    # 最大回撤
    sharpe_ratio: float = 0.0    # 夏普比率
    sortino_ratio: float = 0.0   # 索提诺比率
    calmar_ratio: float = 0.0    # 卡玛比率
    win_rate: float = 0.0        # 胜率
    profit_factor: float = 0.0   # 盈利因子
    avg_win: float = 0.0         # 平均盈利
    avg_loss: float = 0.0        # 平均亏损
    total_trades: int = 0        # 总交易次数
    winning_trades: int = 0      # 盈利交易次数
    losing_trades: int = 0       # 亏损交易次数
    timestamp: datetime = field(default_factory=datetime.now)

# 工具函数
def create_stock_security(symbol: str, name: str, market: MarketType = MarketType.SHANGHAI) -> Security:
    """创建股票证券对象"""
    return Security(
        symbol=symbol,
        name=name,
        market=market,
        security_type=SecurityType.STOCK
    )

def create_market_order(symbol: str, side: OrderSide, quantity: int, 
                       strategy_id: Optional[str] = None) -> Order:
    """创建市价单"""
    import uuid
    return Order(
        order_id=str(uuid.uuid4()),
        symbol=symbol,
        side=side,
        order_type=OrderType.MARKET,
        quantity=quantity,
        strategy_id=strategy_id
    )

def create_limit_order(symbol: str, side: OrderSide, quantity: int, price: float,
                      strategy_id: Optional[str] = None) -> Order:
    """创建限价单"""
    import uuid
    return Order(
        order_id=str(uuid.uuid4()),
        symbol=symbol,
        side=side,
        order_type=OrderType.LIMIT,
        quantity=quantity,
        price=price,
        strategy_id=strategy_id
    ) 
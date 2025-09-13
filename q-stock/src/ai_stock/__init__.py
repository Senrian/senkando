"""
AI驱动股票预测与量化交易系统

一个现代化、模块化的股票预测和量化交易平台，集成了：
- 多源数据获取与处理
- AI/ML模型预测
- 量化策略构建与回测
- 自动化交易执行
- 风险控制与监控
- 可视化界面
"""

__version__ = "1.0.0"
__author__ = "AI Stock Trading Team"
__email__ = "team@example.com"

from .core.engine import TradingEngine
from .core.event_bus import EventBus
from .data.providers import DataProviderFactory
from .models.factory import ModelFactory
from .strategies.factory import StrategyFactory

__all__ = [
    "TradingEngine",
    "EventBus", 
    "DataProviderFactory",
    "ModelFactory",
    "StrategyFactory",
] 
"""
策略工厂 - 交易策略创建和管理
"""

from typing import Dict, Any, List
import pandas as pd
from loguru import logger

class BaseStrategy:
    """策略基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.parameters = {}
    
    def generate_signals(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """生成交易信号"""
        raise NotImplementedError
    
    def set_parameters(self, **kwargs):
        """设置策略参数"""
        self.parameters.update(kwargs)

class MockStrategy(BaseStrategy):
    """模拟策略 - 用于演示"""
    
    def __init__(self, name: str = "MockStrategy"):
        super().__init__(name)
    
    def generate_signals(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """生成模拟交易信号"""
        signals = []
        
        if data.empty:
            return signals
        
        # 模拟生成一些交易信号
        for i in range(0, len(data), 10):  # 每10个数据点生成一个信号
            if i < len(data):
                signal = {
                    "date": data.iloc[i]['date'] if 'date' in data.columns else f"day_{i}",
                    "signal": "buy" if i % 20 == 0 else "sell",
                    "price": data.iloc[i]['close'] if 'close' in data.columns else 100.0,
                    "confidence": 0.75,
                    "strategy": self.name
                }
                signals.append(signal)
        
        logger.info(f"{self.name} 生成 {len(signals)} 个交易信号")
        return signals

class StrategyFactory:
    """策略工厂"""
    
    _strategies = {
        "ma_cross": MockStrategy,
        "rsi": MockStrategy,
        "macd": MockStrategy,
        "bollinger": MockStrategy,
        "mock": MockStrategy,
    }
    
    @classmethod
    def create_strategy(cls, strategy_type: str, **kwargs) -> BaseStrategy:
        """创建策略"""
        if strategy_type not in cls._strategies:
            raise ValueError(f"不支持的策略类型: {strategy_type}")
        
        strategy_class = cls._strategies[strategy_type]
        return strategy_class(name=strategy_type, **kwargs)
    
    @classmethod
    def get_available_strategies(cls):
        """获取可用策略列表"""
        return list(cls._strategies.keys())
    
    @classmethod
    def register_strategy(cls, strategy_type: str, strategy_class):
        """注册新策略"""
        cls._strategies[strategy_type] = strategy_class
        logger.info(f"注册策略: {strategy_type}")

# 默认策略实例
default_strategy = StrategyFactory.create_strategy("mock") 
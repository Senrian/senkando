"""
交易引擎 - 系统核心引擎
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import pandas as pd
from loguru import logger

from .event_bus import EventBus, EventType, publish
from .models import Portfolio, Order, Position, TradingSignal, PerformanceMetrics
from ..data.providers import DataProviderFactory, MultiDataProvider
from ..data.processors import DataProcessor
from ..config.settings import system_config, trading_config, data_config

class TradingEngine:
    """交易引擎 - 系统核心"""
    
    def __init__(self):
        self.event_bus = EventBus()
        self.data_provider: Optional[MultiDataProvider] = None
        self.data_processor = DataProcessor()
        
        # 系统状态
        self.is_initialized = False
        self.is_running = False
        
        # 数据缓存
        self._data_cache: Dict[str, pd.DataFrame] = {}
        
        # 投资组合
        self.portfolio = Portfolio(
            account_id="default",
            total_value=trading_config.initial_capital,
            available_cash=trading_config.initial_capital
        )
        
        # 订阅事件
        self._setup_event_handlers()
        
        logger.info("交易引擎初始化完成")
    
    def _setup_event_handlers(self):
        """设置事件处理器"""
        self.event_bus.subscribe(EventType.DATA_UPDATED, self._on_data_updated)
        self.event_bus.subscribe(EventType.SIGNAL_GENERATED, self._on_signal_generated)
        self.event_bus.subscribe(EventType.ORDER_FILLED, self._on_order_filled)
        self.event_bus.subscribe(EventType.ERROR_OCCURRED, self._on_error)
    
    async def initialize(self):
        """初始化引擎"""
        if self.is_initialized:
            return
        
        try:
            # 初始化数据提供器
            providers = []
            
            # 尝试初始化各种数据源
            if data_config.akshare_enabled:
                providers.append("akshare")
            
            if data_config.yfinance_enabled:
                providers.append("yfinance")
            
            if data_config.tushare_token:
                providers.append("tushare")
            
            # 如果没有配置任何数据源，使用模拟数据
            if not providers:
                providers.append("mock")
                logger.warning("未配置数据源，使用模拟数据")
            
            self.data_provider = await DataProviderFactory.create_multi_provider(providers)
            
            # 启动异步事件处理
            asyncio.create_task(self.event_bus.start_async_processing())
            
            self.is_initialized = True
            
            # 发布系统启动事件
            publish(EventType.SYSTEM_STARTED, {
                "timestamp": datetime.now(),
                "providers": providers
            }, source="TradingEngine")
            
            logger.info("交易引擎初始化成功")
            
        except Exception as e:
            logger.error(f"交易引擎初始化失败: {e}")
            raise
    
    async def shutdown(self):
        """关闭引擎"""
        try:
            self.is_running = False
            
            # 断开数据源连接
            if self.data_provider:
                await self.data_provider.disconnect_all()
            
            # 关闭事件总线
            self.event_bus.shutdown()
            
            # 发布系统停止事件
            publish(EventType.SYSTEM_STOPPED, {
                "timestamp": datetime.now()
            }, source="TradingEngine")
            
            logger.info("交易引擎已关闭")
            
        except Exception as e:
            logger.error(f"交易引擎关闭时出错: {e}")
    
    async def load_historical_data(self, symbol: str, days: int = 252) -> pd.DataFrame:
        """加载历史数据"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 检查缓存
            cache_key = f"{symbol}_{days}"
            if cache_key in self._data_cache:
                logger.debug(f"从缓存获取 {symbol} 数据")
                return self._data_cache[cache_key]
            
            # 计算日期范围
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days * 2)  # 多获取一些数据以防节假日
            
            # 获取数据
            df = await self.data_provider.get_historical_data(symbol, start_date, end_date)
            
            if df.empty:
                logger.warning(f"未获取到 {symbol} 的历史数据")
                return df
            
            # 数据处理
            df = self.data_processor.clean_data(df)
            df = self.data_processor.add_technical_indicators(df)
            df = self.data_processor.create_features(df)
            
            # 限制数据量
            if len(df) > days:
                df = df.tail(days)
            
            # 缓存数据
            self._data_cache[cache_key] = df
            
            # 发布数据更新事件
            publish(EventType.HISTORICAL_DATA_LOADED, {
                "symbol": symbol,
                "data_length": len(df),
                "start_date": df['date'].min() if 'date' in df.columns else None,
                "end_date": df['date'].max() if 'date' in df.columns else None
            }, source="TradingEngine")
            
            logger.info(f"成功加载 {symbol} 历史数据，共 {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"加载历史数据失败: {e}")
            publish(EventType.ERROR_OCCURRED, {
                "error": str(e),
                "function": "load_historical_data",
                "symbol": symbol
            }, source="TradingEngine")
            return pd.DataFrame()
    
    async def load_historical_data_range(self, symbol: str, start_date: datetime, 
                                       end_date: datetime) -> pd.DataFrame:
        """加载指定日期范围的历史数据"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # 获取数据
            df = await self.data_provider.get_historical_data(symbol, start_date, end_date)
            
            if df.empty:
                logger.warning(f"未获取到 {symbol} 在 {start_date} 到 {end_date} 的数据")
                return df
            
            # 数据处理
            df = self.data_processor.clean_data(df)
            df = self.data_processor.add_technical_indicators(df)
            df = self.data_processor.create_features(df)
            
            logger.info(f"成功加载 {symbol} 历史数据，时间范围: {start_date} 到 {end_date}，共 {len(df)} 条记录")
            return df
            
        except Exception as e:
            logger.error(f"加载历史数据失败: {e}")
            return pd.DataFrame()
    
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, Any]:
        """获取实时数据"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            data = await self.data_provider.get_realtime_data(symbols)
            
            # 发布实时数据事件
            for symbol, market_data in data.items():
                publish(EventType.REALTIME_TICK, {
                    "symbol": symbol,
                    "data": market_data.__dict__
                }, source="TradingEngine")
            
            return data
            
        except Exception as e:
            logger.error(f"获取实时数据失败: {e}")
            return {}
    
    async def search_securities(self, keyword: str) -> List[Any]:
        """搜索证券"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            securities = await self.data_provider.search_securities(keyword)
            logger.debug(f"搜索 '{keyword}' 找到 {len(securities)} 个结果")
            return securities
            
        except Exception as e:
            logger.error(f"搜索证券失败: {e}")
            return []
    
    async def run_strategy(self, strategy_name: str, symbol: str, data: pd.DataFrame) -> Dict[str, Any]:
        """运行策略"""
        try:
            # 这里是策略运行的简化实现
            # 实际实现需要策略工厂和具体策略类
            
            logger.info(f"运行策略 {strategy_name} 于 {symbol}")
            
            # 模拟策略结果
            results = {
                "strategy": strategy_name,
                "symbol": symbol,
                "total_return": 0.15,  # 15%收益率
                "sharpe_ratio": 1.2,
                "max_drawdown": -0.08,  # 8%最大回撤
                "win_rate": 0.65,
                "total_trades": 25,
                "start_date": data['date'].min() if 'date' in data.columns else None,
                "end_date": data['date'].max() if 'date' in data.columns else None
            }
            
            # 发布策略完成事件
            publish(EventType.STRATEGY_STOPPED, {
                "strategy": strategy_name,
                "symbol": symbol,
                "results": results
            }, source="TradingEngine")
            
            return results
            
        except Exception as e:
            logger.error(f"运行策略失败: {e}")
            return {}
    
    async def run_backtest(self, strategy: str, symbol: str, data: pd.DataFrame, 
                          initial_capital: float) -> Dict[str, Any]:
        """运行回测"""
        try:
            logger.info(f"开始回测策略 {strategy}")
            
            # 这里是回测的简化实现
            # 实际实现需要完整的回测引擎
            
            # 模拟回测结果
            results = {
                "strategy": strategy,
                "symbol": symbol,
                "initial_capital": initial_capital,
                "final_capital": initial_capital * 1.18,  # 18%收益
                "total_return": 0.18,
                "annual_return": 0.15,
                "sharpe_ratio": 1.35,
                "max_drawdown": -0.12,
                "win_rate": 0.68,
                "total_trades": 42,
                "winning_trades": 29,
                "losing_trades": 13,
                "avg_win": 0.045,
                "avg_loss": -0.025,
                "profit_factor": 2.1,
                "start_date": data['date'].min() if 'date' in data.columns else None,
                "end_date": data['date'].max() if 'date' in data.columns else None
            }
            
            logger.info(f"回测完成，总收益率: {results['total_return']:.2%}")
            return results
            
        except Exception as e:
            logger.error(f"回测失败: {e}")
            return {}
    
    def _on_data_updated(self, event):
        """数据更新事件处理"""
        logger.debug(f"数据更新: {event.data}")
    
    def _on_signal_generated(self, event):
        """交易信号事件处理"""
        signal_data = event.data
        logger.info(f"收到交易信号: {signal_data}")
        
        # 这里可以添加自动交易逻辑
        # 目前只是记录信号
    
    def _on_order_filled(self, event):
        """订单成交事件处理"""
        order_data = event.data
        logger.info(f"订单成交: {order_data}")
        
        # 更新投资组合
        # 这里需要实现具体的持仓更新逻辑
    
    def _on_error(self, event):
        """错误事件处理"""
        error_data = event.data
        logger.error(f"系统错误: {error_data}")
    
    def get_portfolio(self) -> Portfolio:
        """获取投资组合"""
        return self.portfolio
    
    def get_performance_metrics(self) -> PerformanceMetrics:
        """获取绩效指标"""
        # 这里应该计算实际的绩效指标
        # 目前返回模拟数据
        return PerformanceMetrics(
            total_return=0.15,
            annual_return=0.12,
            sharpe_ratio=1.25,
            max_drawdown=-0.08,
            win_rate=0.65
        )
    
    def clear_cache(self):
        """清空数据缓存"""
        self._data_cache.clear()
        logger.info("数据缓存已清空") 
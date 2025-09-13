"""
数据提供器 - 多源数据获取
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Union
import pandas as pd
from datetime import datetime, timedelta
import asyncio
import aiohttp
import requests
from loguru import logger

from ..core.models import MarketData, Security, MarketType
from ..core.event_bus import EventType, publish
from ..config.settings import data_config

class BaseDataProvider(ABC):
    """数据提供器基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.is_connected = False
        self._session: Optional[aiohttp.ClientSession] = None
    
    @abstractmethod
    async def connect(self) -> bool:
        """连接数据源"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """断开连接"""
        pass
    
    @abstractmethod
    async def get_historical_data(self, symbol: str, start_date: datetime, 
                                 end_date: datetime, frequency: str = "1d") -> pd.DataFrame:
        """获取历史数据"""
        pass
    
    @abstractmethod
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, MarketData]:
        """获取实时数据"""
        pass
    
    @abstractmethod
    async def search_securities(self, keyword: str) -> List[Security]:
        """搜索证券"""
        pass
    
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()

class TushareProvider(BaseDataProvider):
    """Tushare数据提供器"""
    
    def __init__(self):
        super().__init__("Tushare")
        self.token = data_config.tushare_token
        self.api = None
    
    async def connect(self) -> bool:
        """连接Tushare"""
        if not self.token:
            logger.warning("Tushare token未配置")
            return False
        
        try:
            import tushare as ts
            ts.set_token(self.token)
            self.api = ts.get_api()
            self.is_connected = True
            logger.info("Tushare连接成功")
            return True
        except Exception as e:
            logger.error(f"Tushare连接失败: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开连接"""
        self.api = None
        self.is_connected = False
        logger.info("Tushare连接已断开")
    
    async def get_historical_data(self, symbol: str, start_date: datetime, 
                                 end_date: datetime, frequency: str = "1d") -> pd.DataFrame:
        """获取历史数据"""
        if not self.is_connected:
            raise ConnectionError("Tushare未连接")
        
        try:
            # 转换日期格式
            start_str = start_date.strftime("%Y%m%d")
            end_str = end_date.strftime("%Y%m%d")
            
            # 获取数据
            df = self.api.daily(ts_code=symbol, start_date=start_str, end_date=end_str)
            
            if df.empty:
                return pd.DataFrame()
            
            # 数据格式化
            df = df.sort_values('trade_date')
            df['date'] = pd.to_datetime(df['trade_date'])
            df = df.rename(columns={
                'open': 'open',
                'high': 'high', 
                'low': 'low',
                'close': 'close',
                'vol': 'volume',
                'amount': 'amount'
            })
            
            return df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount']]
            
        except Exception as e:
            logger.error(f"获取Tushare历史数据失败: {e}")
            return pd.DataFrame()
    
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, MarketData]:
        """获取实时数据"""
        # Tushare实时数据需要付费，这里返回空字典
        return {}
    
    async def search_securities(self, keyword: str) -> List[Security]:
        """搜索证券"""
        if not self.is_connected:
            return []
        
        try:
            # 获取股票基本信息
            df = self.api.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,market')
            
            # 搜索匹配的股票
            mask = df['name'].str.contains(keyword, na=False) | df['symbol'].str.contains(keyword, na=False)
            matched = df[mask]
            
            securities = []
            for _, row in matched.iterrows():
                market = MarketType.SHANGHAI if row['market'] == '主板' else MarketType.SHENZHEN
                security = Security(
                    symbol=row['ts_code'],
                    name=row['name'],
                    market=market,
                    security_type=SecurityType.STOCK
                )
                securities.append(security)
            
            return securities[:20]  # 限制返回数量
            
        except Exception as e:
            logger.error(f"搜索证券失败: {e}")
            return []

class AkshareProvider(BaseDataProvider):
    """AkShare数据提供器"""
    
    def __init__(self):
        super().__init__("AkShare")
    
    async def connect(self) -> bool:
        """连接AkShare"""
        try:
            import akshare as ak
            self.ak = ak
            self.is_connected = True
            logger.info("AkShare连接成功")
            return True
        except Exception as e:
            logger.error(f"AkShare连接失败: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开连接"""
        self.is_connected = False
        logger.info("AkShare连接已断开")
    
    async def get_historical_data(self, symbol: str, start_date: datetime, 
                                 end_date: datetime, frequency: str = "1d") -> pd.DataFrame:
        """获取历史数据"""
        if not self.is_connected:
            raise ConnectionError("AkShare未连接")
        
        try:
            # 转换股票代码格式
            if '.' in symbol:
                code, market = symbol.split('.')
                if market.upper() == 'SH':
                    ak_symbol = code
                elif market.upper() == 'SZ':
                    ak_symbol = code
                else:
                    ak_symbol = code
            else:
                ak_symbol = symbol
            
            # 获取历史数据
            df = self.ak.stock_zh_a_hist(
                symbol=ak_symbol,
                period="daily",
                start_date=start_date.strftime("%Y%m%d"),
                end_date=end_date.strftime("%Y%m%d"),
                adjust=""
            )
            
            if df.empty:
                return pd.DataFrame()
            
            # 数据格式化
            df = df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '最高': 'high',
                '最低': 'low', 
                '收盘': 'close',
                '成交量': 'volume',
                '成交额': 'amount'
            })
            
            df['date'] = pd.to_datetime(df['date'])
            return df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount']]
            
        except Exception as e:
            logger.error(f"获取AkShare历史数据失败: {e}")
            return pd.DataFrame()
    
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, MarketData]:
        """获取实时数据"""
        if not self.is_connected:
            return {}
        
        result = {}
        try:
            # 获取实时行情
            df = self.ak.stock_zh_a_spot_em()
            
            for symbol in symbols:
                # 查找匹配的股票
                code = symbol.split('.')[0] if '.' in symbol else symbol
                matched = df[df['代码'] == code]
                
                if not matched.empty:
                    row = matched.iloc[0]
                    market_data = MarketData(
                        symbol=symbol,
                        timestamp=datetime.now(),
                        open=float(row['今开']),
                        high=float(row['最高']),
                        low=float(row['最低']),
                        close=float(row['最新价']),
                        volume=int(row['成交量']),
                        amount=float(row['成交额']),
                        pre_close=float(row['昨收'])
                    )
                    result[symbol] = market_data
            
            return result
            
        except Exception as e:
            logger.error(f"获取AkShare实时数据失败: {e}")
            return {}
    
    async def search_securities(self, keyword: str) -> List[Security]:
        """搜索证券"""
        if not self.is_connected:
            return []
        
        try:
            # 获取股票列表
            df = self.ak.stock_info_a_code_name()
            
            # 搜索匹配的股票
            mask = df['name'].str.contains(keyword, na=False) | df['code'].str.contains(keyword, na=False)
            matched = df[mask]
            
            securities = []
            for _, row in matched.iterrows():
                # 判断市场
                code = row['code']
                if code.startswith('6'):
                    market = MarketType.SHANGHAI
                elif code.startswith('0') or code.startswith('3'):
                    market = MarketType.SHENZHEN
                else:
                    market = MarketType.SHANGHAI
                
                security = Security(
                    symbol=f"{code}.{market.value}",
                    name=row['name'],
                    market=market,
                    security_type=SecurityType.STOCK
                )
                securities.append(security)
            
            return securities[:20]  # 限制返回数量
            
        except Exception as e:
            logger.error(f"搜索证券失败: {e}")
            return []

class YfinanceProvider(BaseDataProvider):
    """Yahoo Finance数据提供器"""
    
    def __init__(self):
        super().__init__("YFinance")
    
    async def connect(self) -> bool:
        """连接Yahoo Finance"""
        try:
            import yfinance as yf
            self.yf = yf
            self.is_connected = True
            logger.info("Yahoo Finance连接成功")
            return True
        except Exception as e:
            logger.error(f"Yahoo Finance连接失败: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开连接"""
        self.is_connected = False
        logger.info("Yahoo Finance连接已断开")
    
    async def get_historical_data(self, symbol: str, start_date: datetime, 
                                 end_date: datetime, frequency: str = "1d") -> pd.DataFrame:
        """获取历史数据"""
        if not self.is_connected:
            raise ConnectionError("Yahoo Finance未连接")
        
        try:
            # 转换股票代码格式（中国股票）
            if '.' in symbol:
                code, market = symbol.split('.')
                if market.upper() == 'SH':
                    yf_symbol = f"{code}.SS"
                elif market.upper() == 'SZ':
                    yf_symbol = f"{code}.SZ"
                else:
                    yf_symbol = symbol
            else:
                yf_symbol = symbol
            
            # 获取数据
            ticker = self.yf.Ticker(yf_symbol)
            df = ticker.history(start=start_date, end=end_date, interval=frequency)
            
            if df.empty:
                return pd.DataFrame()
            
            # 数据格式化
            df = df.reset_index()
            df = df.rename(columns={
                'Date': 'date',
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
            
            df['amount'] = df['close'] * df['volume']  # 估算成交额
            
            return df[['date', 'open', 'high', 'low', 'close', 'volume', 'amount']]
            
        except Exception as e:
            logger.error(f"获取Yahoo Finance历史数据失败: {e}")
            return pd.DataFrame()
    
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, MarketData]:
        """获取实时数据"""
        # Yahoo Finance实时数据获取较复杂，这里返回空字典
        return {}
    
    async def search_securities(self, keyword: str) -> List[Security]:
        """搜索证券"""
        # Yahoo Finance没有直接的搜索API，返回空列表
        return []

class MockDataProvider(BaseDataProvider):
    """模拟数据提供器 - 用于测试和演示"""
    
    def __init__(self):
        super().__init__("Mock")
    
    async def connect(self) -> bool:
        """连接模拟数据源"""
        self.is_connected = True
        logger.info("模拟数据提供器连接成功")
        return True
    
    async def disconnect(self) -> None:
        """断开连接"""
        self.is_connected = False
        logger.info("模拟数据提供器连接已断开")
    
    async def get_historical_data(self, symbol: str, start_date: datetime, 
                                 end_date: datetime, frequency: str = "1d") -> pd.DataFrame:
        """生成模拟历史数据"""
        import numpy as np
        
        # 生成日期序列
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        dates = [d for d in dates if d.weekday() < 5]  # 只保留工作日
        
        if not dates:
            return pd.DataFrame()
        
        # 生成模拟价格数据
        np.random.seed(hash(symbol) % 2**32)  # 确保相同股票的数据一致
        
        n_days = len(dates)
        base_price = 10.0 + np.random.random() * 90  # 基础价格10-100
        
        # 生成价格序列（随机游走）
        returns = np.random.normal(0.001, 0.02, n_days)  # 日收益率
        prices = [base_price]
        
        for ret in returns[1:]:
            new_price = prices[-1] * (1 + ret)
            prices.append(max(new_price, 0.01))  # 确保价格为正
        
        # 生成OHLC数据
        data = []
        for i, (date, close) in enumerate(zip(dates, prices)):
            # 生成开高低价
            volatility = 0.02
            high = close * (1 + np.random.uniform(0, volatility))
            low = close * (1 - np.random.uniform(0, volatility))
            
            if i == 0:
                open_price = close
            else:
                open_price = prices[i-1] * (1 + np.random.normal(0, 0.01))
            
            # 确保价格关系合理
            high = max(high, open_price, close)
            low = min(low, open_price, close)
            
            volume = int(np.random.uniform(1000000, 10000000))  # 成交量
            amount = close * volume  # 成交额
            
            data.append({
                'date': date,
                'open': round(open_price, 2),
                'high': round(high, 2),
                'low': round(low, 2),
                'close': round(close, 2),
                'volume': volume,
                'amount': round(amount, 2)
            })
        
        return pd.DataFrame(data)
    
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, MarketData]:
        """生成模拟实时数据"""
        import numpy as np
        
        result = {}
        for symbol in symbols:
            np.random.seed(hash(symbol + str(datetime.now().hour)) % 2**32)
            
            base_price = 10.0 + np.random.random() * 90
            volatility = 0.01
            
            close = base_price * (1 + np.random.normal(0, volatility))
            open_price = close * (1 + np.random.normal(0, volatility/2))
            high = max(open_price, close) * (1 + np.random.uniform(0, volatility/2))
            low = min(open_price, close) * (1 - np.random.uniform(0, volatility/2))
            
            market_data = MarketData(
                symbol=symbol,
                timestamp=datetime.now(),
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close, 2),
                volume=int(np.random.uniform(1000000, 5000000)),
                amount=round(close * np.random.uniform(1000000, 5000000), 2),
                pre_close=round(close * (1 + np.random.normal(0, 0.01)), 2)
            )
            result[symbol] = market_data
        
        return result
    
    async def search_securities(self, keyword: str) -> List[Security]:
        """搜索模拟证券"""
        # 返回一些模拟的上证股票
        mock_stocks = [
            ("000001", "平安银行", MarketType.SHENZHEN),
            ("000002", "万科A", MarketType.SHENZHEN),
            ("600000", "浦发银行", MarketType.SHANGHAI),
            ("600036", "招商银行", MarketType.SHANGHAI),
            ("600519", "贵州茅台", MarketType.SHANGHAI),
            ("000858", "五粮液", MarketType.SHENZHEN),
        ]
        
        securities = []
        for code, name, market in mock_stocks:
            if keyword.lower() in name.lower() or keyword in code:
                security = Security(
                    symbol=f"{code}.{market.value}",
                    name=name,
                    market=market,
                    security_type=SecurityType.STOCK
                )
                securities.append(security)
        
        return securities

class DataProviderFactory:
    """数据提供器工厂"""
    
    _providers = {
        "tushare": TushareProvider,
        "akshare": AkshareProvider,
        "yfinance": YfinanceProvider,
        "mock": MockDataProvider,
    }
    
    @classmethod
    def create_provider(cls, provider_type: str) -> BaseDataProvider:
        """创建数据提供器"""
        if provider_type not in cls._providers:
            raise ValueError(f"不支持的数据提供器类型: {provider_type}")
        
        return cls._providers[provider_type]()
    
    @classmethod
    def get_available_providers(cls) -> List[str]:
        """获取可用的数据提供器列表"""
        return list(cls._providers.keys())
    
    @classmethod
    async def create_multi_provider(cls, provider_types: List[str]) -> "MultiDataProvider":
        """创建多数据源提供器"""
        providers = []
        for provider_type in provider_types:
            provider = cls.create_provider(provider_type)
            if await provider.connect():
                providers.append(provider)
            else:
                logger.warning(f"数据提供器 {provider_type} 连接失败")
        
        return MultiDataProvider(providers)

class MultiDataProvider:
    """多数据源提供器"""
    
    def __init__(self, providers: List[BaseDataProvider]):
        self.providers = providers
        self.primary_provider = providers[0] if providers else None
    
    async def get_historical_data(self, symbol: str, start_date: datetime, 
                                 end_date: datetime, frequency: str = "1d") -> pd.DataFrame:
        """从多个数据源获取历史数据"""
        for provider in self.providers:
            try:
                df = await provider.get_historical_data(symbol, start_date, end_date, frequency)
                if not df.empty:
                    logger.info(f"从 {provider.name} 获取到 {symbol} 的历史数据")
                    return df
            except Exception as e:
                logger.warning(f"从 {provider.name} 获取数据失败: {e}")
                continue
        
        logger.error(f"所有数据源都无法获取 {symbol} 的历史数据")
        return pd.DataFrame()
    
    async def get_realtime_data(self, symbols: List[str]) -> Dict[str, MarketData]:
        """从多个数据源获取实时数据"""
        result = {}
        
        for provider in self.providers:
            try:
                data = await provider.get_realtime_data(symbols)
                result.update(data)
                
                # 如果获取到所有需要的数据，就返回
                if len(result) >= len(symbols):
                    break
                    
            except Exception as e:
                logger.warning(f"从 {provider.name} 获取实时数据失败: {e}")
                continue
        
        return result
    
    async def search_securities(self, keyword: str) -> List[Security]:
        """从多个数据源搜索证券"""
        all_securities = []
        seen_symbols = set()
        
        for provider in self.providers:
            try:
                securities = await provider.search_securities(keyword)
                for security in securities:
                    if security.symbol not in seen_symbols:
                        all_securities.append(security)
                        seen_symbols.add(security.symbol)
            except Exception as e:
                logger.warning(f"从 {provider.name} 搜索证券失败: {e}")
                continue
        
        return all_securities
    
    async def disconnect_all(self):
        """断开所有数据源连接"""
        for provider in self.providers:
            await provider.disconnect() 
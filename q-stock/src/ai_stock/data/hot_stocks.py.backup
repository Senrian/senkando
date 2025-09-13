"""
热点股票池数据提供器
从多个数据源获取热门股票列表
"""

import requests
import pandas as pd
import json
import time
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import asyncio
import aiohttp
from loguru import logger


class HotStocksProvider:
    """热点股票池数据提供器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def get_eastmoney_hot_stocks(self) -> List[Dict]:
        """从东方财富获取热门股票"""
        try:
            # 东方财富API - 获取A股列表
            url = "http://86.push2.eastmoney.com/api/qt/clist/get"
            params = {
                'pn': 1,
                'pz': 8000,  # 增加到8000只股票
                'po': 1,
                'np': 1,
                'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
                'fltt': 2,
                'invt': 2,
                'fid': 'f3',
                'fs': 'm:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81',  # 添加更多市场
                'fields': 'f12,f14,f2,f3,f4,f5,f6,f7,f15,f16,f17,f18,f9,f10,f19,f20,f21,f22,f11'  # 增加更多字段
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            stocks = []
            
            if 'data' in data and 'diff' in data['data']:
                for item in data['data']['diff']:
                    # 安全转换数值字段
                    def safe_float(value, default=0.0):
                        try:
                            return float(value) if value is not None and value != '' else default
                        except (ValueError, TypeError):
                            return default
                    
                    stock_info = {
                        'code': str(item.get('f12', '')),
                        'name': str(item.get('f14', '')),
                        'current_price': safe_float(item.get('f2')),
                        'change_percent': safe_float(item.get('f3')),
                        'change_amount': safe_float(item.get('f4')),
                        'volume': safe_float(item.get('f5')),
                        'amount': safe_float(item.get('f6')),
                        'high': safe_float(item.get('f15')),
                        'low': safe_float(item.get('f16')),
                        'open': safe_float(item.get('f17')),
                        'prev_close': safe_float(item.get('f18')),
                        'turnover_rate': safe_float(item.get('f8')),  # 换手率
                        'pe_ratio': safe_float(item.get('f9')),       # 市盈率
                        'pb_ratio': safe_float(item.get('f23')),      # 市净率
                        'total_market_cap': safe_float(item.get('f20')),  # 总市值
                        'circulation_market_cap': safe_float(item.get('f21')),  # 流通市值
                        'amplitude': safe_float(item.get('f7')),      # 振幅
                        'volume_ratio': safe_float(item.get('f10')),  # 量比
                        'market': self._determine_market(item.get('f12', '')),
                        'source': 'eastmoney',
                        'update_time': datetime.now()
                    }
                    
                    if stock_info['code'] and stock_info['name']:
                        stocks.append(stock_info)
            
            logger.info(f"从东方财富获取到 {len(stocks)} 只股票")
            return stocks
            
        except Exception as e:
            logger.error(f"从东方财富获取股票数据失败: {e}")
            return []
    
    def get_sina_hot_stocks(self) -> List[Dict]:
        """从新浪财经获取热门股票"""
        try:
            # 新浪财经热门股票API
            url = "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
            params = {
                'page': 1,
                'num': 1000,
                'sort': 'changepercent',
                'asc': 0,
                'node': 'hs_a'
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            # 新浪返回的是JavaScript格式，需要处理
            text = response.text
            if text.startswith('var '):
                text = text.split('=', 1)[1].strip().rstrip(';')
            
            data = json.loads(text)
            stocks = []
            
            for item in data:
                stock_info = {
                    'code': item.get('code', ''),
                    'name': item.get('name', ''),
                    'current_price': float(item.get('trade', 0)),
                    'change_percent': float(item.get('changepercent', 0)),
                    'change_amount': float(item.get('pricechange', 0)),
                    'volume': float(item.get('volume', 0)),
                    'amount': float(item.get('amount', 0)),
                    'high': float(item.get('high', 0)),
                    'low': float(item.get('low', 0)),
                    'open': float(item.get('open', 0)),
                    'prev_close': float(item.get('settlement', 0)),
                    'market': self._determine_market(item.get('code', '')),
                    'source': 'sina',
                    'update_time': datetime.now()
                }
                
                if stock_info['code'] and stock_info['name']:
                    stocks.append(stock_info)
            
            logger.info(f"从新浪财经获取到 {len(stocks)} 只股票")
            return stocks
            
        except Exception as e:
            logger.error(f"从新浪财经获取股票数据失败: {e}")
            return []
    
    def get_tencent_hot_stocks(self) -> List[Dict]:
        """从腾讯财经获取热门股票"""
        try:
            # 腾讯财经API
            url = "http://qt.gtimg.cn/q="
            
            # 构建股票代码列表（示例）
            stock_codes = []
            for i in range(600000, 600100):  # 上证主板示例
                stock_codes.append(f"sh{i}")
            for i in range(0, 100):  # 深证主板示例
                stock_codes.append(f"sz{i:06d}")
            
            # 分批请求（腾讯API有长度限制）
            batch_size = 50
            all_stocks = []
            
            for i in range(0, min(len(stock_codes), 500), batch_size):
                batch_codes = stock_codes[i:i+batch_size]
                codes_str = ','.join(batch_codes)
                
                response = self.session.get(url + codes_str, timeout=10)
                response.raise_for_status()
                
                # 解析腾讯返回的数据
                lines = response.text.strip().split('\n')
                for line in lines:
                    if '~' in line:
                        parts = line.split('~')
                        if len(parts) >= 45:
                            try:
                                stock_info = {
                                    'code': parts[2],
                                    'name': parts[1],
                                    'current_price': float(parts[3]) if parts[3] else 0,
                                    'change_percent': float(parts[32]) if parts[32] else 0,
                                    'change_amount': float(parts[31]) if parts[31] else 0,
                                    'volume': float(parts[36]) if parts[36] else 0,
                                    'amount': float(parts[37]) if parts[37] else 0,
                                    'high': float(parts[33]) if parts[33] else 0,
                                    'low': float(parts[34]) if parts[34] else 0,
                                    'open': float(parts[5]) if parts[5] else 0,
                                    'prev_close': float(parts[4]) if parts[4] else 0,
                                    'market': self._determine_market(parts[2]),
                                    'source': 'tencent',
                                    'update_time': datetime.now()
                                }
                                
                                if stock_info['current_price'] > 0:  # 过滤无效数据
                                    all_stocks.append(stock_info)
                            except (ValueError, IndexError):
                                continue
                
                time.sleep(0.1)  # 避免请求过快
            
            logger.info(f"从腾讯财经获取到 {len(all_stocks)} 只股票")
            return all_stocks
            
        except Exception as e:
            logger.error(f"从腾讯财经获取股票数据失败: {e}")
            return []
    
    def _determine_market(self, code: str) -> str:
        """根据股票代码判断市场类型"""
        if not code or len(code) < 6:
            return "未知"
        
        # 提取数字部分
        numeric_code = ''.join(filter(str.isdigit, code))
        if len(numeric_code) != 6:
            return "未知"
        
        # 判断市场
        if numeric_code.startswith('60'):
            return "上证主板"
        elif numeric_code.startswith('688'):
            return "科创板"
        elif numeric_code.startswith('00'):
            return "深证主板"
        elif numeric_code.startswith('002'):
            return "中小板"
        elif numeric_code.startswith('300'):
            return "创业板"
        elif numeric_code.startswith('8'):
            return "北交所"
        else:
            return "其他"
    
    def get_hot_stocks_combined(self) -> pd.DataFrame:
        """获取综合热门股票数据"""
        all_stocks = []
        
        # 从多个数据源获取数据
        eastmoney_stocks = self.get_eastmoney_hot_stocks()
        all_stocks.extend(eastmoney_stocks)
        
        # 可以添加更多数据源
        # sina_stocks = self.get_sina_hot_stocks()
        # all_stocks.extend(sina_stocks)
        
        if not all_stocks:
            logger.warning("未能获取到任何股票数据")
            return pd.DataFrame()
        
        # 转换为DataFrame
        df = pd.DataFrame(all_stocks)
        
        # 去重（以股票代码为准）
        df = df.drop_duplicates(subset=['code'], keep='first')
        
        # 按涨跌幅排序
        df = df.sort_values('change_percent', ascending=False)
        
        # 过滤异常数据
        df = df[
            (df['current_price'] > 0) & 
            (df['current_price'] < 1000) &  # 过滤异常高价
            (df['change_percent'] > -20) &  # 过滤异常跌幅
            (df['change_percent'] < 20)     # 过滤异常涨幅
        ]
        
        logger.info(f"获取到 {len(df)} 只有效股票数据")
        return df
    
    def get_hot_stocks_by_criteria(self, 
                                   min_volume: float = 0,
                                   min_amount: float = 0,
                                   min_change_percent: float = -100,
                                   max_change_percent: float = 100,
                                   markets: List[str] = None) -> pd.DataFrame:
        """根据条件筛选热门股票"""
        df = self.get_hot_stocks_combined()
        
        if df.empty:
            return df
        
        # 应用筛选条件
        if min_volume > 0:
            df = df[df['volume'] >= min_volume]
        
        if min_amount > 0:
            df = df[df['amount'] >= min_amount]
        
        df = df[
            (df['change_percent'] >= min_change_percent) &
            (df['change_percent'] <= max_change_percent)
        ]
        
        if markets:
            df = df[df['market'].isin(markets)]
        
        return df
    
    def save_hot_stocks_to_csv(self, df: pd.DataFrame, filename: str = None) -> str:
        """保存热门股票数据到CSV文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"hot_stocks_{timestamp}.csv"
        
        filepath = f"data/{filename}"
        
        # 确保目录存在
        import os
        os.makedirs("data", exist_ok=True)
        
        # 保存数据
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        logger.info(f"热门股票数据已保存到: {filepath}")
        return filepath


class StockBreakoutPredictor:
    """股票涨停预测器"""
    
    def __init__(self):
        self.stock_history = {}  # 存储股票历史数据
        self.technical_indicators = {}  # 存储技术指标
        
    def add_stock_data(self, code: str, data: Dict):
        """添加股票数据"""
        if code not in self.stock_history:
            self.stock_history[code] = []
        
        self.stock_history[code].append({
            'timestamp': datetime.now(),
            'price': data.get('current_price', 0),
            'high': data.get('high', 0),
            'low': data.get('low', 0),
            'open': data.get('open', 0),
            'volume': data.get('volume', 0),
            'amount': data.get('amount', 0),
            'change_percent': data.get('change_percent', 0)
        })
        
        # 只保留最近1000条记录
        if len(self.stock_history[code]) > 1000:
            self.stock_history[code] = self.stock_history[code][-1000:]
        
        # 更新技术指标
        self._update_technical_indicators(code, data)
    
    def _update_technical_indicators(self, code: str, data: Dict):
        """更新技术指标"""
        if code not in self.technical_indicators:
            self.technical_indicators[code] = {
                # 基础指标
                'td_sequence_up': 0,      # 神奇九转上涨序列
                'td_sequence_down': 0,    # 神奇九转下跌序列
                'volume_ratio': 0,        # 量比
                'price_change_ratio': 0,  # 价格变化率
                'macd_diff': 0,          # MACD差值
                
                # 新增技术指标
                'rsi': 0,                # RSI相对强弱指数
                'kdj_k': 0,              # KDJ指标K值
                'kdj_d': 0,              # KDJ指标D值
                'kdj_j': 0,              # KDJ指标J值
                'boll_position': 0,      # 布林带位置
                'ma_trend': 0,           # 均线趋势
                'volume_surge': 0,       # 成交量激增指标
                'price_momentum': 0,     # 价格动量
                'breakthrough': 0,       # 突破指标
                'consolidation': 0,      # 整理形态
                'gap_signal': 0,         # 缺口信号
                'hammer_signal': 0,      # 锤子线信号
                'doji_signal': 0,        # 十字星信号
                'engulfing_signal': 0,   # 吞没形态信号
                'turnover_surge': 0,     # 换手率激增
                
                # 历史数据
                'price_trend': [],        # 价格趋势
                'volume_trend': [],       # 成交量趋势
                'high_trend': [],         # 最高价趋势
                'low_trend': [],          # 最低价趋势
                'turnover_trend': [],     # 换手率趋势
                
                'breakout_score': 0       # 涨停评分
            }
        
        indicators = self.technical_indicators[code]
        history = self.stock_history[code]
        
        # 更新历史数据趋势
        indicators['price_trend'].append(data.get('current_price', 0))
        indicators['volume_trend'].append(data.get('volume', 0))
        indicators['high_trend'].append(data.get('high', 0))
        indicators['low_trend'].append(data.get('low', 0))
        indicators['turnover_trend'].append(data.get('turnover_rate', 0))
        
        # 保留最近20个数据点用于更精确的技术分析
        max_history = 20
        for trend_key in ['price_trend', 'volume_trend', 'high_trend', 'low_trend', 'turnover_trend']:
            if len(indicators[trend_key]) > max_history:
                indicators[trend_key] = indicators[trend_key][-max_history:]
        
        # 计算神奇九转指标
        if len(history) >= 5:
            current_price = history[-1]['price']
            four_days_ago_price = history[-5]['price']
            
            if current_price > four_days_ago_price:
                indicators['td_sequence_up'] += 1
                indicators['td_sequence_down'] = 0
            elif current_price < four_days_ago_price:
                indicators['td_sequence_down'] += 1
                indicators['td_sequence_up'] = 0
            else:
                # 价格相等，序列重置
                indicators['td_sequence_up'] = 0
                indicators['td_sequence_down'] = 0
        
        # 计算量比
        if len(history) >= 5:
            recent_volumes = [h['volume'] for h in history[-5:]]
            avg_volume = sum(recent_volumes) / len(recent_volumes)
            current_volume = history[-1]['volume']
            indicators['volume_ratio'] = current_volume / avg_volume if avg_volume > 0 else 0
        
        # 计算价格变化率
        indicators['price_change_ratio'] = data.get('change_percent', 0)
        
        # 计算新增技术指标
        self._calculate_advanced_indicators(code, data, indicators)
        
        # 计算涨停评分
        indicators['breakout_score'] = self._calculate_breakout_score(code)
    
    def _calculate_advanced_indicators(self, code: str, data: Dict, indicators: Dict):
        """计算高级技术指标"""
        history = self.stock_history[code]
        
        if len(history) < 5:
            return
        
        # 1. RSI相对强弱指数
        indicators['rsi'] = self._calculate_rsi(indicators['price_trend'])
        
        # 2. KDJ指标
        kdj_k, kdj_d, kdj_j = self._calculate_kdj(
            indicators['high_trend'], 
            indicators['low_trend'], 
            indicators['price_trend']
        )
        indicators['kdj_k'] = kdj_k
        indicators['kdj_d'] = kdj_d
        indicators['kdj_j'] = kdj_j
        
        # 3. 布林带位置
        indicators['boll_position'] = self._calculate_bollinger_position(indicators['price_trend'])
        
        # 4. 均线趋势
        indicators['ma_trend'] = self._calculate_ma_trend(indicators['price_trend'])
        
        # 5. 成交量激增指标
        indicators['volume_surge'] = self._calculate_volume_surge(indicators['volume_trend'])
        
        # 6. 价格动量
        indicators['price_momentum'] = self._calculate_price_momentum(indicators['price_trend'])
        
        # 7. 突破指标
        indicators['breakthrough'] = self._calculate_breakthrough(
            indicators['price_trend'], 
            indicators['high_trend'], 
            indicators['volume_trend']
        )
        
        # 8. 整理形态
        indicators['consolidation'] = self._calculate_consolidation(
            indicators['high_trend'], 
            indicators['low_trend']
        )
        
        # 9. 缺口信号
        indicators['gap_signal'] = self._calculate_gap_signal(history)
        
        # 10. K线形态信号
        current_data = history[-1]
        indicators['hammer_signal'] = self._calculate_hammer_signal(current_data)
        indicators['doji_signal'] = self._calculate_doji_signal(current_data)
        indicators['engulfing_signal'] = self._calculate_engulfing_signal(history)
        
        # 11. 换手率激增
        indicators['turnover_surge'] = self._calculate_turnover_surge(indicators['turnover_trend'])
    
    def _calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """计算RSI指标"""
        if len(prices) < period + 1:
            return 50.0
        
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        if len(gains) < period:
            return 50.0
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_kdj(self, highs: List[float], lows: List[float], closes: List[float], period: int = 9) -> tuple:
        """计算KDJ指标"""
        if len(closes) < period:
            return 50.0, 50.0, 50.0
        
        # 计算RSV
        recent_high = max(highs[-period:])
        recent_low = min(lows[-period:])
        current_close = closes[-1]
        
        if recent_high == recent_low:
            rsv = 50.0
        else:
            rsv = (current_close - recent_low) / (recent_high - recent_low) * 100
        
        # 简化的KDJ计算
        k = rsv * 0.33 + 50 * 0.67  # 简化的K值
        d = k * 0.33 + 50 * 0.67    # 简化的D值
        j = 3 * k - 2 * d           # J值
        
        return k, d, j
    
    def _calculate_bollinger_position(self, prices: List[float], period: int = 20) -> float:
        """计算布林带位置 (0-1之间，0.5为中轨)"""
        if len(prices) < period:
            return 0.5
        
        recent_prices = prices[-period:]
        mean_price = sum(recent_prices) / len(recent_prices)
        
        # 计算标准差
        variance = sum((p - mean_price) ** 2 for p in recent_prices) / len(recent_prices)
        std_dev = variance ** 0.5
        
        if std_dev == 0:
            return 0.5
        
        current_price = prices[-1]
        upper_band = mean_price + 2 * std_dev
        lower_band = mean_price - 2 * std_dev
        
        # 计算在布林带中的位置
        if upper_band == lower_band:
            return 0.5
        
        position = (current_price - lower_band) / (upper_band - lower_band)
        return max(0, min(1, position))
    
    def _calculate_ma_trend(self, prices: List[float]) -> float:
        """计算均线趋势 (-1到1之间，正数表示上升趋势)"""
        if len(prices) < 10:
            return 0
        
        ma5 = sum(prices[-5:]) / 5
        ma10 = sum(prices[-10:]) / 10
        
        if ma10 == 0:
            return 0
        
        trend = (ma5 - ma10) / ma10
        return max(-1, min(1, trend * 10))  # 放大10倍并限制在[-1,1]
    
    def _calculate_volume_surge(self, volumes: List[float]) -> float:
        """计算成交量激增指标"""
        if len(volumes) < 5:
            return 0
        
        current_volume = volumes[-1]
        avg_volume = sum(volumes[-5:]) / 5
        
        if avg_volume == 0:
            return 0
        
        surge = current_volume / avg_volume
        return min(5.0, surge)  # 最大5倍
    
    def _calculate_price_momentum(self, prices: List[float]) -> float:
        """计算价格动量"""
        if len(prices) < 5:
            return 0
        
        current_price = prices[-1]
        old_price = prices[-5]
        
        if old_price == 0:
            return 0
        
        momentum = (current_price - old_price) / old_price
        return momentum
    
    def _calculate_breakthrough(self, prices: List[float], highs: List[float], volumes: List[float]) -> float:
        """计算突破指标"""
        if len(prices) < 10 or len(highs) < 10:
            return 0
        
        current_price = prices[-1]
        recent_high = max(highs[-10:-1])  # 排除当日最高价
        
        if recent_high == 0:
            return 0
        
        # 价格突破 + 成交量配合
        price_breakthrough = (current_price - recent_high) / recent_high
        volume_support = self._calculate_volume_surge(volumes)
        
        if price_breakthrough > 0 and volume_support > 1.5:
            return min(1.0, price_breakthrough * 10 + (volume_support - 1) * 0.2)
        
        return 0
    
    def _calculate_consolidation(self, highs: List[float], lows: List[float]) -> float:
        """计算整理形态指标"""
        if len(highs) < 10 or len(lows) < 10:
            return 0
        
        recent_highs = highs[-10:]
        recent_lows = lows[-10:]
        
        high_range = max(recent_highs) - min(recent_highs)
        low_range = max(recent_lows) - min(recent_lows)
        avg_price = (max(recent_highs) + min(recent_lows)) / 2
        
        if avg_price == 0:
            return 0
        
        # 整理度 = 1 - 波动幅度
        volatility = (high_range + low_range) / (2 * avg_price)
        consolidation = max(0, 1 - volatility * 10)
        
        return consolidation
    
    def _calculate_gap_signal(self, history: List[Dict]) -> float:
        """计算缺口信号"""
        if len(history) < 2:
            return 0
        
        current = history[-1]
        previous = history[-2]
        
        # 向上跳空缺口
        if current['low'] > previous['high']:
            gap_size = (current['low'] - previous['high']) / previous['high']
            return min(1.0, gap_size * 20)  # 放大20倍
        
        # 向下跳空缺口
        if current['high'] < previous['low']:
            gap_size = (previous['low'] - current['high']) / previous['low']
            return max(-1.0, -gap_size * 20)
        
        return 0
    
    def _calculate_hammer_signal(self, candle_data: Dict) -> float:
        """计算锤子线信号"""
        high = candle_data['high']
        low = candle_data['low']
        open_price = candle_data['open']
        close_price = candle_data['price']
        
        if high == low:
            return 0
        
        # 实体大小
        body_size = abs(close_price - open_price)
        # 下影线长度
        lower_shadow = min(open_price, close_price) - low
        # 上影线长度
        upper_shadow = high - max(open_price, close_price)
        
        total_range = high - low
        
        if total_range == 0:
            return 0
        
        # 锤子线特征：下影线长，上影线短，实体小
        if (lower_shadow > body_size * 2 and 
            upper_shadow < body_size and 
            lower_shadow > total_range * 0.6):
            return 1.0
        
        return 0
    
    def _calculate_doji_signal(self, candle_data: Dict) -> float:
        """计算十字星信号"""
        high = candle_data['high']
        low = candle_data['low']
        open_price = candle_data['open']
        close_price = candle_data['price']
        
        if high == low:
            return 0
        
        body_size = abs(close_price - open_price)
        total_range = high - low
        
        if total_range == 0:
            return 0
        
        # 十字星特征：实体很小
        if body_size < total_range * 0.1:
            return 1.0
        
        return 0
    
    def _calculate_engulfing_signal(self, history: List[Dict]) -> float:
        """计算吞没形态信号"""
        if len(history) < 2:
            return 0
        
        current = history[-1]
        previous = history[-2]
        
        curr_open = current['open']
        curr_close = current['price']
        prev_open = previous['open']
        prev_close = previous['price']
        
        # 看涨吞没：前日阴线，当日阳线，且当日实体完全包含前日实体
        if (prev_close < prev_open and  # 前日阴线
            curr_close > curr_open and  # 当日阳线
            curr_open < prev_close and  # 当日开盘低于前日收盘
            curr_close > prev_open):    # 当日收盘高于前日开盘
            return 1.0
        
        return 0
    
    def _calculate_turnover_surge(self, turnovers: List[float]) -> float:
        """计算换手率激增指标"""
        if len(turnovers) < 5:
            return 0
        
        current_turnover = turnovers[-1]
        avg_turnover = sum(turnovers[-5:]) / 5
        
        if avg_turnover == 0:
            return 0
        
        surge = current_turnover / avg_turnover
        return min(3.0, surge)  # 最大3倍
    
    def _calculate_breakout_score(self, code: str) -> int:
        """计算涨停可能性评分（0-100分）"""
        if code not in self.technical_indicators:
            return 0
        
        indicators = self.technical_indicators[code]
        history = self.stock_history[code]
        
        if not history:
            return 0
        
        score = 0
        current_data = history[-1]
        
        # 1. 神奇九转指标评分（满分15分）
        if 7 <= indicators['td_sequence_down'] <= 9:
            score += 15  # 下跌序列接近完成，可能反转
        elif 5 <= indicators['td_sequence_down'] < 7:
            score += 10  # 下跌序列形成中
        elif indicators['td_sequence_up'] in [1, 2]:
            score += 12  # 刚开始上涨序列
        
        # 2. 量价关系评分（满分20分）
        volume_ratio = indicators['volume_ratio']
        if volume_ratio > 3.0:
            score += 20  # 成交量显著放大
        elif volume_ratio > 2.0:
            score += 15
        elif volume_ratio > 1.5:
            score += 8
        
        # 3. RSI指标评分（满分10分）
        rsi = indicators['rsi']
        if 20 <= rsi <= 30:  # 超卖区域
            score += 10
        elif 30 < rsi <= 40:  # 偏超卖
            score += 6
        elif 60 <= rsi <= 70:  # 强势区域
            score += 4
        
        # 4. KDJ指标评分（满分10分）
        kdj_j = indicators['kdj_j']
        if kdj_j < 20:  # J值超卖
            score += 10
        elif kdj_j < 40:
            score += 6
        elif kdj_j > 80:  # J值超买但可能继续上涨
            score += 3
        
        # 5. 布林带位置评分（满分8分）
        boll_pos = indicators['boll_position']
        if boll_pos <= 0.1:  # 接近下轨
            score += 8
        elif boll_pos <= 0.3:
            score += 5
        elif boll_pos >= 0.9:  # 接近上轨，突破信号
            score += 6
        
        # 6. 均线趋势评分（满分8分）
        ma_trend = indicators['ma_trend']
        if ma_trend > 0.5:  # 强上升趋势
            score += 8
        elif ma_trend > 0.2:  # 上升趋势
            score += 5
        elif ma_trend > 0:  # 微弱上升
            score += 2
        
        # 7. 突破指标评分（满分12分）
        breakthrough = indicators['breakthrough']
        if breakthrough > 0.5:
            score += 12
        elif breakthrough > 0.2:
            score += 8
        elif breakthrough > 0:
            score += 4
        
        # 8. 价格动量评分（满分8分）
        momentum = indicators['price_momentum']
        if momentum > 0.05:  # 5%以上动量
            score += 8
        elif momentum > 0.02:  # 2%以上动量
            score += 5
        elif momentum > 0:
            score += 2
        
        # 9. K线形态评分（满分9分）
        # 锤子线
        if indicators['hammer_signal'] > 0:
            score += 4
        # 十字星
        if indicators['doji_signal'] > 0:
            score += 3
        # 吞没形态
        if indicators['engulfing_signal'] > 0:
            score += 5
        # 缺口信号
        if indicators['gap_signal'] > 0.1:
            score += 4
        
        # 10. 换手率激增评分（满分5分）
        turnover_surge = indicators['turnover_surge']
        if turnover_surge > 2.0:
            score += 5
        elif turnover_surge > 1.5:
            score += 3
        
        # 11. 成交量激增评分（满分5分）
        volume_surge = indicators['volume_surge']
        if volume_surge > 3.0:
            score += 5
        elif volume_surge > 2.0:
            score += 3
        
        return min(100, score)
    
    def get_breakout_predictions(self, min_score: int = 40) -> List[Dict]:
        """获取涨停预测结果"""
        predictions = []
        
        for code, indicators in self.technical_indicators.items():
            if indicators['breakout_score'] >= min_score:
                history = self.stock_history.get(code, [])
                if history:
                    latest_data = history[-1]
                    
                    prediction = {
                        'code': code,
                        'score': indicators['breakout_score'],
                        'current_price': latest_data['price'],
                        'change_percent': latest_data['change_percent'],
                        'volume_ratio': indicators['volume_ratio'],
                        'td_sequence_up': indicators['td_sequence_up'],
                        'td_sequence_down': indicators['td_sequence_down'],
                        'rsi': indicators['rsi'],
                        'kdj_j': indicators['kdj_j'],
                        'boll_position': indicators['boll_position'],
                        'breakthrough': indicators['breakthrough'],
                        'ma_trend': indicators['ma_trend'],
                        'price_momentum': indicators['price_momentum'],
                        'reason': self._get_breakout_reason(indicators),
                        'update_time': latest_data['timestamp']
                    }
                    predictions.append(prediction)
        
        # 按评分排序
        predictions.sort(key=lambda x: x['score'], reverse=True)
        return predictions
    
    def _get_breakout_reason(self, indicators: Dict) -> str:
        """获取涨停预测原因"""
        reasons = []
        
        # 神奇九转原因
        if 7 <= indicators['td_sequence_down'] <= 9:
            reasons.append(f"神奇九转下跌序列({indicators['td_sequence_down']})接近完成")
        elif 5 <= indicators['td_sequence_down'] < 7:
            reasons.append(f"神奇九转下跌序列({indicators['td_sequence_down']})形成中")
        elif indicators['td_sequence_up'] in [1, 2]:
            reasons.append(f"神奇九转上涨序列启动({indicators['td_sequence_up']})")
        
        # RSI指标原因
        rsi = indicators['rsi']
        if 20 <= rsi <= 30:
            reasons.append(f"RSI超卖({rsi:.1f})，反弹概率大")
        elif 60 <= rsi <= 70:
            reasons.append(f"RSI强势区({rsi:.1f})，上涨动能足")
        
        # KDJ指标原因
        kdj_j = indicators['kdj_j']
        if kdj_j < 20:
            reasons.append(f"KDJ-J值超卖({kdj_j:.1f})，底部信号")
        elif kdj_j > 80:
            reasons.append(f"KDJ-J值超买({kdj_j:.1f})，强势突破")
        
        # 布林带位置原因
        boll_pos = indicators['boll_position']
        if boll_pos <= 0.1:
            reasons.append("布林带下轨支撑，反弹信号")
        elif boll_pos >= 0.9:
            reasons.append("布林带上轨突破，强势信号")
        
        # 均线趋势原因
        ma_trend = indicators['ma_trend']
        if ma_trend > 0.5:
            reasons.append("均线多头排列，趋势向上")
        elif ma_trend > 0.2:
            reasons.append("均线上升趋势，动能积聚")
        
        # 突破指标原因
        breakthrough = indicators['breakthrough']
        if breakthrough > 0.5:
            reasons.append("价格强势突破，量能配合")
        elif breakthrough > 0.2:
            reasons.append("价格温和突破，关注后续")
        
        # 价格动量原因
        momentum = indicators['price_momentum']
        if momentum > 0.05:
            reasons.append("价格动量强劲，上涨加速")
        elif momentum > 0.02:
            reasons.append("价格动量良好，持续上涨")
        
        # K线形态原因
        if indicators['hammer_signal'] > 0:
            reasons.append("锤子线形态，底部反转")
        if indicators['doji_signal'] > 0:
            reasons.append("十字星形态，变盘信号")
        if indicators['engulfing_signal'] > 0:
            reasons.append("看涨吞没形态，反转确认")
        if indicators['gap_signal'] > 0.1:
            reasons.append("向上跳空缺口，强势信号")
        
        # 成交量原因
        volume_ratio = indicators['volume_ratio']
        if volume_ratio > 3.0:
            reasons.append(f"量比{volume_ratio:.1f}倍，成交量爆发")
        elif volume_ratio > 2.0:
            reasons.append(f"量比{volume_ratio:.1f}倍，成交活跃")
        
        volume_surge = indicators['volume_surge']
        if volume_surge > 3.0:
            reasons.append("成交量激增，资金关注")
        
        # 换手率原因
        turnover_surge = indicators['turnover_surge']
        if turnover_surge > 2.0:
            reasons.append("换手率激增，筹码活跃")
        
        return "；".join(reasons) if reasons else "多项技术指标共振，涨停概率较高" 
"""
数据处理器 - 数据预处理和技术指标计算
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from loguru import logger

class TechnicalIndicators:
    """技术指标计算器"""
    
    @staticmethod
    def sma(data: pd.Series, window: int) -> pd.Series:
        """简单移动平均线"""
        return data.rolling(window=window).mean()
    
    @staticmethod
    def ema(data: pd.Series, window: int) -> pd.Series:
        """指数移动平均线"""
        return data.ewm(span=window).mean()
    
    @staticmethod
    def rsi(data: pd.Series, window: int = 14) -> pd.Series:
        """相对强弱指数"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """MACD指标"""
        ema_fast = TechnicalIndicators.ema(data, fast)
        ema_slow = TechnicalIndicators.ema(data, slow)
        macd_line = ema_fast - ema_slow
        signal_line = TechnicalIndicators.ema(macd_line, signal)
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }
    
    @staticmethod
    def bollinger_bands(data: pd.Series, window: int = 20, num_std: float = 2) -> Dict[str, pd.Series]:
        """布林带"""
        sma = TechnicalIndicators.sma(data, window)
        std = data.rolling(window=window).std()
        
        return {
            'middle': sma,
            'upper': sma + (std * num_std),
            'lower': sma - (std * num_std)
        }
    
    @staticmethod
    def stochastic(high: pd.Series, low: pd.Series, close: pd.Series, 
                   k_window: int = 14, d_window: int = 3) -> Dict[str, pd.Series]:
        """随机指标"""
        lowest_low = low.rolling(window=k_window).min()
        highest_high = high.rolling(window=k_window).max()
        
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_window).mean()
        
        return {
            'k': k_percent,
            'd': d_percent
        }
    
    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """平均真实波幅"""
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return true_range.rolling(window=window).mean()
    
    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """能量潮指标"""
        obv = pd.Series(index=close.index, dtype=float)
        obv.iloc[0] = volume.iloc[0]
        
        for i in range(1, len(close)):
            if close.iloc[i] > close.iloc[i-1]:
                obv.iloc[i] = obv.iloc[i-1] + volume.iloc[i]
            elif close.iloc[i] < close.iloc[i-1]:
                obv.iloc[i] = obv.iloc[i-1] - volume.iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]
        
        return obv
    
    @staticmethod
    def williams_r(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """威廉指标"""
        highest_high = high.rolling(window=window).max()
        lowest_low = low.rolling(window=window).min()
        
        return -100 * ((highest_high - close) / (highest_high - lowest_low))

class DataProcessor:
    """数据处理器"""
    
    def __init__(self):
        self.indicators = TechnicalIndicators()
    
    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """数据清洗"""
        if df.empty:
            return df
        
        # 复制数据
        cleaned_df = df.copy()
        
        # 处理缺失值
        cleaned_df = cleaned_df.dropna()
        
        # 确保数据类型正确
        numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
        for col in numeric_columns:
            if col in cleaned_df.columns:
                cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors='coerce')
        
        # 确保日期格式正确
        if 'date' in cleaned_df.columns:
            cleaned_df['date'] = pd.to_datetime(cleaned_df['date'])
        
        # 排序
        if 'date' in cleaned_df.columns:
            cleaned_df = cleaned_df.sort_values('date')
        
        # 重置索引
        cleaned_df = cleaned_df.reset_index(drop=True)
        
        logger.debug(f"数据清洗完成，剩余 {len(cleaned_df)} 条记录")
        return cleaned_df
    
    def validate_data(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """数据验证"""
        errors = []
        
        if df.empty:
            errors.append("数据为空")
            return False, errors
        
        # 检查必需列
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            errors.append(f"缺少必需列: {missing_columns}")
        
        # 检查价格关系
        if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
            invalid_prices = df[
                (df['high'] < df['low']) |
                (df['high'] < df['open']) |
                (df['high'] < df['close']) |
                (df['low'] > df['open']) |
                (df['low'] > df['close'])
            ]
            if not invalid_prices.empty:
                errors.append(f"发现 {len(invalid_prices)} 条价格关系异常的记录")
        
        # 检查负值
        numeric_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_columns:
            if col in df.columns:
                negative_values = df[df[col] < 0]
                if not negative_values.empty:
                    errors.append(f"列 {col} 存在 {len(negative_values)} 个负值")
        
        return len(errors) == 0, errors
    
    def add_technical_indicators(self, df: pd.DataFrame, 
                               indicators: Optional[List[str]] = None) -> pd.DataFrame:
        """添加技术指标"""
        if df.empty:
            return df
        
        result_df = df.copy()
        
        # 默认指标
        if indicators is None:
            indicators = ['sma_5', 'sma_20', 'ema_12', 'ema_26', 'rsi', 'macd', 'bollinger']
        
        try:
            # 移动平均线
            if any('sma' in ind for ind in indicators):
                for period in [5, 10, 20, 50]:
                    if f'sma_{period}' in indicators:
                        result_df[f'sma_{period}'] = self.indicators.sma(df['close'], period)
            
            # 指数移动平均线
            if any('ema' in ind for ind in indicators):
                for period in [12, 26]:
                    if f'ema_{period}' in indicators:
                        result_df[f'ema_{period}'] = self.indicators.ema(df['close'], period)
            
            # RSI
            if 'rsi' in indicators:
                result_df['rsi'] = self.indicators.rsi(df['close'])
            
            # MACD
            if 'macd' in indicators:
                macd_data = self.indicators.macd(df['close'])
                result_df['macd'] = macd_data['macd']
                result_df['macd_signal'] = macd_data['signal']
                result_df['macd_histogram'] = macd_data['histogram']
            
            # 布林带
            if 'bollinger' in indicators:
                bb_data = self.indicators.bollinger_bands(df['close'])
                result_df['bb_upper'] = bb_data['upper']
                result_df['bb_middle'] = bb_data['middle']
                result_df['bb_lower'] = bb_data['lower']
            
            # 随机指标
            if 'stochastic' in indicators:
                stoch_data = self.indicators.stochastic(df['high'], df['low'], df['close'])
                result_df['stoch_k'] = stoch_data['k']
                result_df['stoch_d'] = stoch_data['d']
            
            # ATR
            if 'atr' in indicators:
                result_df['atr'] = self.indicators.atr(df['high'], df['low'], df['close'])
            
            # OBV
            if 'obv' in indicators and 'volume' in df.columns:
                result_df['obv'] = self.indicators.obv(df['close'], df['volume'])
            
            # 威廉指标
            if 'williams_r' in indicators:
                result_df['williams_r'] = self.indicators.williams_r(df['high'], df['low'], df['close'])
            
            logger.debug(f"添加技术指标完成，共 {len([col for col in result_df.columns if col not in df.columns])} 个指标")
            
        except Exception as e:
            logger.error(f"添加技术指标时出错: {e}")
        
        return result_df
    
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建机器学习特征"""
        if df.empty:
            return df
        
        feature_df = df.copy()
        
        try:
            # 价格特征
            feature_df['price_change'] = df['close'].pct_change()
            feature_df['price_change_5d'] = df['close'].pct_change(5)
            feature_df['price_change_20d'] = df['close'].pct_change(20)
            
            # 成交量特征
            if 'volume' in df.columns:
                feature_df['volume_change'] = df['volume'].pct_change()
                feature_df['volume_ma_5'] = df['volume'].rolling(5).mean()
                feature_df['volume_ratio'] = df['volume'] / feature_df['volume_ma_5']
            
            # 波动率特征
            feature_df['volatility_5d'] = df['close'].rolling(5).std()
            feature_df['volatility_20d'] = df['close'].rolling(20).std()
            
            # 价格位置特征
            feature_df['high_low_ratio'] = df['high'] / df['low']
            feature_df['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
            
            # 趋势特征
            feature_df['trend_5d'] = (df['close'] - df['close'].shift(5)) / df['close'].shift(5)
            feature_df['trend_20d'] = (df['close'] - df['close'].shift(20)) / df['close'].shift(20)
            
            # 相对强度特征
            feature_df['rsi_normalized'] = (feature_df.get('rsi', 50) - 50) / 50
            
            # 布林带位置
            if all(col in feature_df.columns for col in ['bb_upper', 'bb_lower']):
                bb_width = feature_df['bb_upper'] - feature_df['bb_lower']
                feature_df['bb_position'] = (df['close'] - feature_df['bb_lower']) / bb_width
                feature_df['bb_width_normalized'] = bb_width / df['close']
            
            # 移除无穷大和NaN值
            feature_df = feature_df.replace([np.inf, -np.inf], np.nan)
            
            logger.debug(f"特征工程完成，共创建 {len([col for col in feature_df.columns if col not in df.columns])} 个特征")
            
        except Exception as e:
            logger.error(f"特征工程时出错: {e}")
        
        return feature_df
    
    def normalize_features(self, df: pd.DataFrame, 
                          feature_columns: Optional[List[str]] = None) -> Tuple[pd.DataFrame, Dict[str, Tuple[float, float]]]:
        """特征标准化"""
        if df.empty:
            return df, {}
        
        normalized_df = df.copy()
        normalization_params = {}
        
        # 如果没有指定特征列，自动检测数值列
        if feature_columns is None:
            feature_columns = df.select_dtypes(include=[np.number]).columns.tolist()
            # 排除基础价格列
            exclude_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
            feature_columns = [col for col in feature_columns if col not in exclude_columns]
        
        try:
            for col in feature_columns:
                if col in df.columns:
                    values = df[col].dropna()
                    if len(values) > 0:
                        mean_val = values.mean()
                        std_val = values.std()
                        
                        if std_val > 0:
                            normalized_df[col] = (df[col] - mean_val) / std_val
                            normalization_params[col] = (mean_val, std_val)
                        else:
                            # 如果标准差为0，保持原值
                            normalization_params[col] = (mean_val, 1.0)
            
            logger.debug(f"特征标准化完成，处理了 {len(normalization_params)} 个特征")
            
        except Exception as e:
            logger.error(f"特征标准化时出错: {e}")
        
        return normalized_df, normalization_params
    
    def create_sequences(self, df: pd.DataFrame, sequence_length: int = 60, 
                        target_column: str = 'close') -> Tuple[np.ndarray, np.ndarray]:
        """创建时序数据序列（用于LSTM等模型）"""
        if df.empty or len(df) < sequence_length + 1:
            return np.array([]), np.array([])
        
        try:
            # 选择特征列（排除日期列）
            feature_columns = [col for col in df.columns if col != 'date' and pd.api.types.is_numeric_dtype(df[col])]
            
            # 获取特征数据
            feature_data = df[feature_columns].values
            target_data = df[target_column].values
            
            # 创建序列
            X, y = [], []
            for i in range(sequence_length, len(feature_data)):
                X.append(feature_data[i-sequence_length:i])
                y.append(target_data[i])
            
            X = np.array(X)
            y = np.array(y)
            
            logger.debug(f"创建时序序列完成，X形状: {X.shape}, y形状: {y.shape}")
            
            return X, y
            
        except Exception as e:
            logger.error(f"创建时序序列时出错: {e}")
            return np.array([]), np.array([])
    
    def split_data(self, df: pd.DataFrame, train_ratio: float = 0.8, 
                   val_ratio: float = 0.1) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """数据分割"""
        if df.empty:
            return df, df, df
        
        n = len(df)
        train_end = int(n * train_ratio)
        val_end = int(n * (train_ratio + val_ratio))
        
        train_df = df.iloc[:train_end].copy()
        val_df = df.iloc[train_end:val_end].copy()
        test_df = df.iloc[val_end:].copy()
        
        logger.debug(f"数据分割完成 - 训练集: {len(train_df)}, 验证集: {len(val_df)}, 测试集: {len(test_df)}")
        
        return train_df, val_df, test_df
    
    def resample_data(self, df: pd.DataFrame, frequency: str = '1D') -> pd.DataFrame:
        """数据重采样"""
        if df.empty or 'date' not in df.columns:
            return df
        
        try:
            # 设置日期为索引
            resampled_df = df.set_index('date')
            
            # 重采样规则
            agg_rules = {
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum',
                'amount': 'sum'
            }
            
            # 只对存在的列进行重采样
            available_rules = {k: v for k, v in agg_rules.items() if k in resampled_df.columns}
            
            # 对其他数值列使用平均值
            for col in resampled_df.columns:
                if col not in available_rules and pd.api.types.is_numeric_dtype(resampled_df[col]):
                    available_rules[col] = 'mean'
            
            # 执行重采样
            resampled_df = resampled_df.resample(frequency).agg(available_rules)
            
            # 重置索引
            resampled_df = resampled_df.reset_index()
            
            # 移除NaN行
            resampled_df = resampled_df.dropna()
            
            logger.debug(f"数据重采样完成，频率: {frequency}, 剩余 {len(resampled_df)} 条记录")
            
            return resampled_df
            
        except Exception as e:
            logger.error(f"数据重采样时出错: {e}")
            return df 
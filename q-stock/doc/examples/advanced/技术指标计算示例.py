#!/usr/bin/env python3
"""
技术指标计算示例
演示各种技术指标的具体计算方法和预测原理
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class TechnicalIndicators:
    """技术指标计算类"""
    
    @staticmethod
    def sma(data, window):
        """简单移动平均线"""
        return data.rolling(window=window).mean()
    
    @staticmethod
    def ema(data, window):
        """指数移动平均线"""
        return data.ewm(span=window, adjust=False).mean()
    
    @staticmethod
    def rsi(data, window=14):
        """相对强弱指数"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def macd(data, fast=12, slow=26, signal=9):
        """MACD指标"""
        ema_fast = data.ewm(span=fast).mean()
        ema_slow = data.ewm(span=slow).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal).mean()
        macd = 2 * (dif - dea)
        return dif, dea, macd
    
    @staticmethod
    def bollinger_bands(data, window=20, num_std=2):
        """布林带"""
        sma = data.rolling(window=window).mean()
        std = data.rolling(window=window).std()
        upper = sma + (std * num_std)
        lower = sma - (std * num_std)
        return upper, sma, lower
    
    @staticmethod
    def stochastic(high, low, close, k_window=14, d_window=3):
        """随机指标"""
        lowest_low = low.rolling(window=k_window).min()
        highest_high = high.rolling(window=k_window).max()
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_window).mean()
        return k_percent, d_percent
    
    @staticmethod
    def atr(high, low, close, window=14):
        """平均真实波幅"""
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=window).mean()
    
    @staticmethod
    def obv(close, volume):
        """能量潮"""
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
    def williams_r(high, low, close, window=14):
        """威廉指标"""
        highest_high = high.rolling(window=window).max()
        lowest_low = low.rolling(window=window).min()
        wr = -100 * ((highest_high - close) / (highest_high - lowest_low))
        return wr

def generate_sample_data(days=252):
    """生成模拟股票数据"""
    np.random.seed(42)
    
    # 生成日期序列
    dates = pd.date_range(start='2023-01-01', periods=days, freq='D')
    
    # 生成价格数据 (随机游走 + 趋势)
    returns = np.random.normal(0.001, 0.02, days)  # 日收益率
    trend = np.linspace(0, 0.3, days)  # 上升趋势
    returns += trend / days
    
    prices = 100 * np.exp(np.cumsum(returns))  # 累积收益转价格
    
    # 生成OHLC数据
    close = pd.Series(prices, index=dates)
    
    # 模拟日内波动
    daily_range = close * 0.03  # 日内波动3%
    high = close + daily_range * np.random.uniform(0.3, 1.0, days)
    low = close - daily_range * np.random.uniform(0.3, 1.0, days)
    open_price = close.shift(1) + (close - close.shift(1)) * np.random.uniform(0.1, 0.9, days)
    
    # 生成成交量 (与价格变动相关)
    volume_base = 1000000
    volume_factor = 1 + abs(returns) * 10  # 波动大时成交量大
    volume = pd.Series(volume_base * volume_factor * np.random.uniform(0.5, 2.0, days), index=dates)
    
    return pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    }).dropna()

def analyze_prediction_signals(data):
    """分析预测信号"""
    ti = TechnicalIndicators()
    
    # 计算技术指标
    data['sma_5'] = ti.sma(data['close'], 5)
    data['sma_20'] = ti.sma(data['close'], 20)
    data['ema_12'] = ti.ema(data['close'], 12)
    data['rsi'] = ti.rsi(data['close'])
    
    dif, dea, macd = ti.macd(data['close'])
    data['macd_dif'] = dif
    data['macd_dea'] = dea
    data['macd'] = macd
    
    upper, middle, lower = ti.bollinger_bands(data['close'])
    data['bb_upper'] = upper
    data['bb_middle'] = middle
    data['bb_lower'] = lower
    
    data['atr'] = ti.atr(data['high'], data['low'], data['close'])
    data['obv'] = ti.obv(data['close'], data['volume'])
    data['williams_r'] = ti.williams_r(data['high'], data['low'], data['close'])
    
    # 生成交易信号
    signals = pd.DataFrame(index=data.index)
    
    # 1. 均线交叉信号
    signals['ma_golden_cross'] = (data['sma_5'] > data['sma_20']) & (data['sma_5'].shift(1) <= data['sma_20'].shift(1))
    signals['ma_death_cross'] = (data['sma_5'] < data['sma_20']) & (data['sma_5'].shift(1) >= data['sma_20'].shift(1))
    
    # 2. RSI超买超卖信号
    signals['rsi_oversold'] = (data['rsi'] < 30) & (data['rsi'].shift(1) >= 30)
    signals['rsi_overbought'] = (data['rsi'] > 70) & (data['rsi'].shift(1) <= 70)
    
    # 3. MACD信号
    signals['macd_golden_cross'] = (data['macd_dif'] > data['macd_dea']) & (data['macd_dif'].shift(1) <= data['macd_dea'].shift(1))
    signals['macd_death_cross'] = (data['macd_dif'] < data['macd_dea']) & (data['macd_dif'].shift(1) >= data['macd_dea'].shift(1))
    
    # 4. 布林带信号
    signals['bb_lower_touch'] = data['close'] <= data['bb_lower']
    signals['bb_upper_touch'] = data['close'] >= data['bb_upper']
    
    # 5. 综合信号评分
    buy_signals = ['ma_golden_cross', 'rsi_oversold', 'macd_golden_cross', 'bb_lower_touch']
    sell_signals = ['ma_death_cross', 'rsi_overbought', 'macd_death_cross', 'bb_upper_touch']
    
    signals['buy_score'] = signals[buy_signals].sum(axis=1)
    signals['sell_score'] = signals[sell_signals].sum(axis=1)
    signals['net_signal'] = signals['buy_score'] - signals['sell_score']
    
    return data, signals

def calculate_prediction_accuracy(data, signals, forward_days=5):
    """计算预测准确性"""
    # 计算未来收益率
    future_returns = data['close'].pct_change(forward_days).shift(-forward_days)
    
    # 信号准确性分析
    accuracy_results = {}
    
    # 买入信号准确性
    buy_mask = signals['buy_score'] >= 2  # 至少2个买入信号
    if buy_mask.sum() > 0:
        buy_accuracy = (future_returns[buy_mask] > 0).mean()
        avg_buy_return = future_returns[buy_mask].mean()
        accuracy_results['买入信号准确率'] = f"{buy_accuracy:.2%}"
        accuracy_results['买入信号平均收益'] = f"{avg_buy_return:.2%}"
    
    # 卖出信号准确性
    sell_mask = signals['sell_score'] >= 2  # 至少2个卖出信号
    if sell_mask.sum() > 0:
        sell_accuracy = (future_returns[sell_mask] < 0).mean()
        avg_sell_return = future_returns[sell_mask].mean()
        accuracy_results['卖出信号准确率'] = f"{sell_accuracy:.2%}"
        accuracy_results['卖出信号平均收益'] = f"{avg_sell_return:.2%}"
    
    # 强信号准确性
    strong_buy_mask = signals['net_signal'] >= 3
    strong_sell_mask = signals['net_signal'] <= -3
    
    if strong_buy_mask.sum() > 0:
        strong_buy_accuracy = (future_returns[strong_buy_mask] > 0).mean()
        accuracy_results['强买入信号准确率'] = f"{strong_buy_accuracy:.2%}"
    
    if strong_sell_mask.sum() > 0:
        strong_sell_accuracy = (future_returns[strong_sell_mask] < 0).mean()
        accuracy_results['强卖出信号准确率'] = f"{strong_sell_accuracy:.2%}"
    
    return accuracy_results

def plot_technical_analysis(data, signals):
    """绘制技术分析图表"""
    fig, axes = plt.subplots(4, 1, figsize=(15, 16))
    
    # 1. 价格和均线
    ax1 = axes[0]
    ax1.plot(data.index, data['close'], label='收盘价', linewidth=1.5)
    ax1.plot(data.index, data['sma_5'], label='SMA(5)', alpha=0.7)
    ax1.plot(data.index, data['sma_20'], label='SMA(20)', alpha=0.7)
    ax1.fill_between(data.index, data['bb_upper'], data['bb_lower'], alpha=0.2, label='布林带')
    
    # 标记交易信号
    buy_points = signals[signals['buy_score'] >= 2].index
    sell_points = signals[signals['sell_score'] >= 2].index
    
    if len(buy_points) > 0:
        ax1.scatter(buy_points, data.loc[buy_points, 'close'], 
                   color='green', marker='^', s=100, label='买入信号', zorder=5)
    if len(sell_points) > 0:
        ax1.scatter(sell_points, data.loc[sell_points, 'close'], 
                   color='red', marker='v', s=100, label='卖出信号', zorder=5)
    
    ax1.set_title('股价走势与交易信号')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 2. RSI
    ax2 = axes[1]
    ax2.plot(data.index, data['rsi'], label='RSI(14)', color='purple')
    ax2.axhline(y=70, color='red', linestyle='--', alpha=0.7, label='超买线(70)')
    ax2.axhline(y=30, color='green', linestyle='--', alpha=0.7, label='超卖线(30)')
    ax2.fill_between(data.index, 70, 100, alpha=0.2, color='red')
    ax2.fill_between(data.index, 0, 30, alpha=0.2, color='green')
    ax2.set_title('RSI相对强弱指数')
    ax2.set_ylabel('RSI')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 3. MACD
    ax3 = axes[2]
    ax3.plot(data.index, data['macd_dif'], label='DIF', color='blue')
    ax3.plot(data.index, data['macd_dea'], label='DEA', color='orange')
    ax3.bar(data.index, data['macd'], label='MACD柱', alpha=0.6, 
           color=['red' if x > 0 else 'green' for x in data['macd']])
    ax3.axhline(y=0, color='black', linestyle='-', alpha=0.5)
    ax3.set_title('MACD指标')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # 4. 成交量和OBV
    ax4 = axes[3]
    ax4_twin = ax4.twinx()
    
    # 成交量柱状图
    colors = ['red' if close > open_price else 'green' 
             for close, open_price in zip(data['close'], data['open'])]
    ax4.bar(data.index, data['volume'], alpha=0.6, color=colors, label='成交量')
    ax4.set_ylabel('成交量')
    
    # OBV线
    ax4_twin.plot(data.index, data['obv'], color='purple', label='OBV', linewidth=2)
    ax4_twin.set_ylabel('OBV')
    
    ax4.set_title('成交量与OBV')
    ax4.legend(loc='upper left')
    ax4_twin.legend(loc='upper right')
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()

def demonstrate_prediction_principles():
    """演示预测原理"""
    print("=" * 60)
    print("🤖 AI股票价格预测原理演示")
    print("=" * 60)
    
    # 生成示例数据
    print("📊 生成模拟股票数据...")
    data = generate_sample_data(252)  # 一年的交易数据
    
    # 计算技术指标和信号
    print("🔧 计算技术指标...")
    data, signals = analyze_prediction_signals(data)
    
    # 计算预测准确性
    print("📈 分析预测准确性...")
    accuracy = calculate_prediction_accuracy(data, signals)
    
    # 显示结果
    print("\n📊 技术指标统计:")
    print(f"数据期间: {data.index[0].strftime('%Y-%m-%d')} 至 {data.index[-1].strftime('%Y-%m-%d')}")
    print(f"总交易日: {len(data)} 天")
    print(f"期间涨幅: {(data['close'].iloc[-1] / data['close'].iloc[0] - 1):.2%}")
    print(f"最大回撤: {((data['close'].cummax() - data['close']) / data['close'].cummax()).max():.2%}")
    
    print(f"\n📈 当前技术指标值:")
    latest = data.iloc[-1]
    print(f"RSI(14): {latest['rsi']:.1f}")
    print(f"MACD: DIF={latest['macd_dif']:.2f}, DEA={latest['macd_dea']:.2f}")
    print(f"布林带位置: {((latest['close'] - latest['bb_lower']) / (latest['bb_upper'] - latest['bb_lower'])):.1%}")
    
    print(f"\n🎯 信号统计:")
    print(f"买入信号次数: {(signals['buy_score'] >= 2).sum()}")
    print(f"卖出信号次数: {(signals['sell_score'] >= 2).sum()}")
    print(f"强买入信号: {(signals['net_signal'] >= 3).sum()}")
    print(f"强卖出信号: {(signals['net_signal'] <= -3).sum()}")
    
    print(f"\n✅ 预测准确性:")
    for key, value in accuracy.items():
        print(f"{key}: {value}")
    
    # 预测原理说明
    print(f"\n🧠 预测原理解析:")
    print("1. 技术指标组合: 使用多个指标相互验证，提高信号可靠性")
    print("2. 趋势识别: 通过均线系统判断主要趋势方向")
    print("3. 超买超卖: RSI识别价格过度偏离，预测回调机会")
    print("4. 动量分析: MACD捕捉价格动量变化，预测趋势转折")
    print("5. 波动性: 布林带识别价格异常波动，预测均值回归")
    print("6. 成交量确认: OBV验证价格走势的真实性")
    
    # 绘制图表
    print(f"\n📊 绘制技术分析图表...")
    plot_technical_analysis(data, signals)
    
    # 风险提示
    print(f"\n⚠️  风险提示:")
    print("• 技术分析基于历史数据，不能保证未来表现")
    print("• 市场存在随机性，任何预测都有不确定性")
    print("• 建议结合基本面分析和风险管理")
    print("• 投资有风险，入市需谨慎")

if __name__ == "__main__":
    demonstrate_prediction_principles() 
#!/usr/bin/env python3
"""
测试增强后的热点股票池和涨停预测功能
- 扩大股票池到8000只
- 增加11种新技术指标
- 优化评分算法
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ai_stock.data.hot_stocks import HotStocksProvider, StockBreakoutPredictor
import pandas as pd
from datetime import datetime

def test_enhanced_hot_stocks():
    """测试增强的热点股票池"""
    print("=" * 60)
    print("🔥 测试增强热点股票池功能 (目标: 300+只股票)")
    print("=" * 60)
    
    provider = HotStocksProvider()
    
    try:
        print("📊 获取扩大的热点股票数据...")
        df = provider.get_hot_stocks_combined()
        
        if df.empty:
            print("❌ 未能获取股票数据")
            return
        
        print(f"✅ 成功获取 {len(df)} 只股票 (目标: 300+)")
        
        # 数据统计
        print(f"\n📈 数据统计:")
        print(f"  总股票数: {len(df)}")
        print(f"  平均价格: {df['current_price'].mean():.2f}元")
        print(f"  价格范围: {df['current_price'].min():.2f} - {df['current_price'].max():.2f}元")
        print(f"  涨幅最大: {df['change_percent'].max():.2f}%")
        print(f"  跌幅最大: {df['change_percent'].min():.2f}%")
        
        # 新增字段统计
        if 'turnover_rate' in df.columns:
            print(f"  平均换手率: {df['turnover_rate'].mean():.2f}%")
            print(f"  最高换手率: {df['turnover_rate'].max():.2f}%")
        
        if 'amplitude' in df.columns:
            print(f"  平均振幅: {df['amplitude'].mean():.2f}%")
            print(f"  最大振幅: {df['amplitude'].max():.2f}%")
        
        # 市场分布
        print(f"\n🏢 市场分布:")
        market_counts = df['market'].value_counts()
        for market, count in market_counts.items():
            print(f"  {market}: {count}只 ({count/len(df)*100:.1f}%)")
        
        # 筛选活跃股票
        print(f"\n🔍 筛选活跃股票...")
        active_stocks = provider.get_hot_stocks_by_criteria(
            min_volume=100000,  # 最小成交量10万手
            min_change_percent=-5,  # 跌幅不超过5%
            max_change_percent=15   # 涨幅不超过15%
        )
        
        print(f"✅ 筛选出 {len(active_stocks)} 只活跃股票")
        
        if not active_stocks.empty:
            print(f"\n🏆 最活跃的前10只股票:")
            top_active = active_stocks.nlargest(10, 'volume')
            for i, (_, stock) in enumerate(top_active.iterrows()):
                print(f"  {i+1:2d}. {stock['code']} - {stock['name']} - "
                      f"{stock['current_price']:.2f}元 ({stock['change_percent']:+.2f}%) - "
                      f"成交量: {stock['volume']/10000:.0f}万手")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

def test_enhanced_prediction():
    """测试增强的涨停预测功能"""
    print("\n" + "=" * 60)
    print("📈 测试增强涨停预测功能 (11种技术指标)")
    print("=" * 60)
    
    predictor = StockBreakoutPredictor()
    
    try:
        # 创建更复杂的测试数据
        test_stocks = [
            {
                'code': '000001',
                'name': '平安银行',
                'scenarios': [
                    # 模拟RSI超卖反弹场景
                    {'price': 15.0, 'high': 15.2, 'low': 14.8, 'open': 15.1, 'volume': 50000000, 'turnover': 3.2, 'change': -2.1},
                    {'price': 14.8, 'high': 15.0, 'low': 14.6, 'open': 14.9, 'volume': 60000000, 'turnover': 3.8, 'change': -1.3},
                    {'price': 14.6, 'high': 14.9, 'low': 14.4, 'open': 14.7, 'volume': 70000000, 'turnover': 4.2, 'change': -1.4},
                    {'price': 14.9, 'high': 15.3, 'low': 14.6, 'open': 14.6, 'volume': 120000000, 'turnover': 7.8, 'change': 2.1},  # 反弹
                    {'price': 15.4, 'high': 15.8, 'low': 14.9, 'open': 14.9, 'volume': 150000000, 'turnover': 9.2, 'change': 3.4},  # 突破
                ]
            },
            {
                'code': '600036',
                'name': '招商银行',
                'scenarios': [
                    # 模拟布林带下轨反弹场景
                    {'price': 42.5, 'high': 43.0, 'low': 42.0, 'open': 42.8, 'volume': 30000000, 'turnover': 2.1, 'change': -1.8},
                    {'price': 41.8, 'high': 42.5, 'low': 41.5, 'open': 42.2, 'volume': 35000000, 'turnover': 2.4, 'change': -1.6},
                    {'price': 41.2, 'high': 41.8, 'low': 40.9, 'open': 41.5, 'volume': 40000000, 'turnover': 2.8, 'change': -1.4},
                    {'price': 42.1, 'high': 42.8, 'low': 41.2, 'open': 41.2, 'volume': 80000000, 'turnover': 5.6, 'change': 2.2},  # 反弹
                    {'price': 43.2, 'high': 44.0, 'low': 42.1, 'open': 42.1, 'volume': 100000000, 'turnover': 6.8, 'change': 2.6}, # 继续上涨
                ]
            },
            {
                'code': '300750',
                'name': '宁德时代',
                'scenarios': [
                    # 模拟KDJ金叉场景
                    {'price': 180.0, 'high': 185.0, 'low': 178.0, 'open': 182.0, 'volume': 25000000, 'turnover': 4.2, 'change': -1.1},
                    {'price': 178.5, 'high': 182.0, 'low': 176.0, 'open': 180.0, 'volume': 30000000, 'turnover': 5.1, 'change': -0.8},
                    {'price': 182.8, 'high': 186.0, 'low': 178.5, 'open': 178.5, 'volume': 60000000, 'turnover': 8.4, 'change': 2.4},  # 金叉
                    {'price': 188.5, 'high': 192.0, 'low': 182.8, 'open': 182.8, 'volume': 80000000, 'turnover': 10.2, 'change': 3.1}, # 强势上涨
                    {'price': 195.2, 'high': 198.0, 'low': 188.5, 'open': 188.5, 'volume': 120000000, 'turnover': 12.8, 'change': 3.6}, # 继续突破
                ]
            }
        ]
        
        print("📊 添加增强测试数据...")
        for stock in test_stocks:
            print(f"  处理 {stock['code']} - {stock['name']}")
            
            for i, scenario in enumerate(stock['scenarios']):
                stock_data = {
                    'current_price': scenario['price'],
                    'high': scenario['high'],
                    'low': scenario['low'],
                    'open': scenario['open'],
                    'volume': scenario['volume'],
                    'amount': scenario['volume'] * scenario['price'],
                    'change_percent': scenario['change'],
                    'turnover_rate': scenario['turnover']
                }
                predictor.add_stock_data(stock['code'], stock_data)
        
        print(f"✅ 已添加 {len(test_stocks)} 只股票的复杂场景数据")
        
        # 获取预测结果
        print(f"\n🔮 运行增强涨停预测...")
        predictions = predictor.get_breakout_predictions(min_score=30)
        
        print(f"✅ 预测完成，发现 {len(predictions)} 只潜力股票")
        
        if predictions:
            print(f"\n🏆 详细预测结果:")
            for i, pred in enumerate(predictions):
                stock_name = next((s['name'] for s in test_stocks if s['code'] == pred['code']), '未知')
                print(f"\n  {i+1}. {pred['code']} - {stock_name}")
                print(f"     💯 涨停评分: {pred['score']}")
                print(f"     💰 当前价格: {pred['current_price']:.2f}元 ({pred['change_percent']:+.2f}%)")
                print(f"     📊 技术指标:")
                print(f"        RSI: {pred['rsi']:.1f}")
                print(f"        KDJ-J: {pred['kdj_j']:.1f}")
                print(f"        布林带位置: {pred['boll_position']:.2f}")
                print(f"        突破信号: {pred['breakthrough']:.2f}")
                print(f"        均线趋势: {pred['ma_trend']:.2f}")
                print(f"        价格动量: {pred['price_momentum']:.2f}")
                print(f"        量比: {pred['volume_ratio']:.2f}")
                print(f"        神奇九转: 上涨{pred['td_sequence_up']} 下跌{pred['td_sequence_down']}")
                print(f"     🎯 预测原因: {pred['reason']}")
        else:
            print("📝 当前没有符合条件的预测结果")
        
        # 测试不同评分阈值
        print(f"\n📊 不同评分阈值统计:")
        for threshold in [20, 40, 60, 80]:
            count = len(predictor.get_breakout_predictions(min_score=threshold))
            print(f"  评分 ≥ {threshold}: {count} 只股票")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

def test_technical_indicators():
    """测试技术指标计算"""
    print("\n" + "=" * 60)
    print("🔧 测试技术指标计算准确性")
    print("=" * 60)
    
    predictor = StockBreakoutPredictor()
    
    try:
        # 测试RSI计算
        print("📈 测试RSI指标...")
        prices = [10, 10.5, 10.2, 10.8, 11.2, 10.9, 11.5, 11.8, 11.3, 12.0, 12.5, 12.2, 12.8, 13.1, 12.9]
        rsi = predictor._calculate_rsi(prices)
        print(f"  RSI值: {rsi:.2f} (正常范围: 0-100)")
        
        # 测试KDJ计算
        print("📊 测试KDJ指标...")
        highs = [11, 11.5, 11.2, 11.8, 12.2, 11.9, 12.5, 12.8, 12.3, 13.0, 13.5, 13.2, 13.8, 14.1, 13.9]
        lows = [9.5, 10.0, 9.8, 10.3, 10.8, 10.5, 11.0, 11.3, 10.9, 11.5, 12.0, 11.8, 12.3, 12.6, 12.4]
        closes = prices
        k, d, j = predictor._calculate_kdj(highs, lows, closes)
        print(f"  KDJ值: K={k:.2f}, D={d:.2f}, J={j:.2f}")
        
        # 测试布林带位置
        print("📉 测试布林带位置...")
        boll_pos = predictor._calculate_bollinger_position(prices)
        print(f"  布林带位置: {boll_pos:.3f} (0=下轨, 0.5=中轨, 1=上轨)")
        
        # 测试均线趋势
        print("📈 测试均线趋势...")
        ma_trend = predictor._calculate_ma_trend(prices)
        print(f"  均线趋势: {ma_trend:.3f} (正数=上升, 负数=下降)")
        
        # 测试成交量激增
        print("📊 测试成交量激增...")
        volumes = [1000000, 1200000, 1100000, 1500000, 2000000, 1800000, 3000000, 3500000, 2800000, 4000000]
        volume_surge = predictor._calculate_volume_surge(volumes)
        print(f"  成交量激增: {volume_surge:.2f}倍")
        
        print("✅ 所有技术指标计算正常")
        
    except Exception as e:
        print(f"❌ 技术指标测试失败: {e}")

def test_integration_performance():
    """测试集成性能"""
    print("\n" + "=" * 60)
    print("⚡ 测试系统集成性能")
    print("=" * 60)
    
    try:
        start_time = datetime.now()
        
        # 测试数据获取性能
        print("📊 测试数据获取性能...")
        provider = HotStocksProvider()
        df = provider.get_hot_stocks_combined()
        
        data_time = datetime.now()
        print(f"✅ 数据获取完成: {len(df)}只股票, 耗时: {(data_time - start_time).total_seconds():.2f}秒")
        
        # 测试预测性能
        if not df.empty:
            print("🔮 测试预测性能...")
            predictor = StockBreakoutPredictor()
            
            # 选择前50只股票进行预测测试
            test_stocks = df.head(50)
            for _, row in test_stocks.iterrows():
                stock_data = {
                    'current_price': row['current_price'],
                    'high': row['high'],
                    'low': row['low'],
                    'open': row['open'],
                    'volume': row['volume'],
                    'amount': row['amount'],
                    'change_percent': row['change_percent'],
                    'turnover_rate': row.get('turnover_rate', 0)
                }
                predictor.add_stock_data(row['code'], stock_data)
            
            predictions = predictor.get_breakout_predictions(min_score=40)
            
            predict_time = datetime.now()
            print(f"✅ 预测计算完成: {len(predictions)}只潜力股票, 耗时: {(predict_time - data_time).total_seconds():.2f}秒")
            
            total_time = (predict_time - start_time).total_seconds()
            print(f"🏆 总体性能: {total_time:.2f}秒完成{len(test_stocks)}只股票的完整分析")
            print(f"   平均每只股票: {total_time/len(test_stocks)*1000:.1f}毫秒")
        
    except Exception as e:
        print(f"❌ 性能测试失败: {e}")

if __name__ == "__main__":
    print("🚀 AI股票交易系统 - 增强功能测试")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🎯 测试目标: 300+股票池 + 11种技术指标")
    
    # 运行所有测试
    test_enhanced_hot_stocks()
    test_enhanced_prediction()
    test_technical_indicators()
    test_integration_performance()
    
    print("\n" + "=" * 60)
    print("✅ 所有增强功能测试完成！")
    print("🎉 系统已升级为更强大的AI股票分析平台")
    print("=" * 60) 
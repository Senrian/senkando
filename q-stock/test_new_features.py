#!/usr/bin/env python3
"""
测试新增的热点股票池和涨停预测功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ai_stock.data.hot_stocks import HotStocksProvider, StockBreakoutPredictor
import pandas as pd
from datetime import datetime

def test_hot_stocks_provider():
    """测试热点股票提供器"""
    print("=" * 50)
    print("🔥 测试热点股票池功能")
    print("=" * 50)
    
    provider = HotStocksProvider()
    
    try:
        # 测试获取东方财富数据
        print("📊 获取东方财富热门股票...")
        stocks = provider.get_eastmoney_hot_stocks()
        print(f"✅ 成功获取 {len(stocks)} 只股票")
        
        if stocks:
            print("📋 前5只股票示例:")
            for i, stock in enumerate(stocks[:5]):
                print(f"  {i+1}. {stock['code']} - {stock['name']} - {stock['current_price']:.2f}元 ({stock['change_percent']:+.2f}%)")
        
        # 测试综合数据获取
        print("\n📈 获取综合热门股票数据...")
        df = provider.get_hot_stocks_combined()
        print(f"✅ 成功获取 {len(df)} 只有效股票")
        
        if not df.empty:
            print("📊 数据统计:")
            print(f"  平均价格: {df['current_price'].mean():.2f}元")
            print(f"  涨幅最大: {df['change_percent'].max():.2f}%")
            print(f"  跌幅最大: {df['change_percent'].min():.2f}%")
            
            # 测试筛选功能
            print("\n🔍 测试数据筛选...")
            filtered_df = provider.get_hot_stocks_by_criteria(
                min_change_percent=0,  # 只看上涨的股票
                max_change_percent=10  # 涨幅不超过10%
            )
            print(f"✅ 筛选出 {len(filtered_df)} 只上涨股票")
            
            # 测试保存功能
            if not filtered_df.empty:
                print("\n💾 测试保存功能...")
                filepath = provider.save_hot_stocks_to_csv(filtered_df, "test_hot_stocks.csv")
                print(f"✅ 数据已保存到: {filepath}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

def test_breakout_predictor():
    """测试涨停预测器"""
    print("\n" + "=" * 50)
    print("📈 测试涨停预测功能")
    print("=" * 50)
    
    predictor = StockBreakoutPredictor()
    
    try:
        # 模拟添加一些股票数据
        test_stocks = [
            {
                'code': '000001',
                'data': {
                    'current_price': 15.50,
                    'high': 15.80,
                    'low': 15.20,
                    'open': 15.30,
                    'volume': 50000000,
                    'amount': 775000000,
                    'change_percent': 3.2
                }
            },
            {
                'code': '600000',
                'data': {
                    'current_price': 8.90,
                    'high': 9.10,
                    'low': 8.75,
                    'open': 8.80,
                    'volume': 80000000,
                    'amount': 712000000,
                    'change_percent': 1.8
                }
            },
            {
                'code': '300001',
                'data': {
                    'current_price': 25.60,
                    'high': 26.20,
                    'low': 25.10,
                    'open': 25.20,
                    'volume': 30000000,
                    'amount': 768000000,
                    'change_percent': 4.5
                }
            }
        ]
        
        print("📊 添加测试股票数据...")
        for stock in test_stocks:
            # 模拟多次数据更新以建立历史
            for i in range(10):
                # 模拟价格波动
                data = stock['data'].copy()
                data['current_price'] *= (1 + (i - 5) * 0.01)  # 模拟价格变化
                data['volume'] *= (1 + (i - 5) * 0.05)  # 模拟成交量变化
                
                predictor.add_stock_data(stock['code'], data)
        
        print(f"✅ 已添加 {len(test_stocks)} 只股票的历史数据")
        
        # 获取预测结果
        print("\n🔮 运行涨停预测...")
        predictions = predictor.get_breakout_predictions(min_score=20)
        
        print(f"✅ 预测完成，发现 {len(predictions)} 只潜力股票")
        
        if predictions:
            print("\n📋 预测结果:")
            for i, pred in enumerate(predictions):
                print(f"  {i+1}. {pred['code']} - 评分: {pred['score']} - "
                      f"价格: {pred['current_price']:.2f}元 ({pred['change_percent']:+.2f}%) - "
                      f"量比: {pred['volume_ratio']:.2f}")
                print(f"     原因: {pred['reason']}")
        else:
            print("📝 当前没有符合条件的预测结果")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

def test_integration():
    """测试集成功能"""
    print("\n" + "=" * 50)
    print("🔗 测试功能集成")
    print("=" * 50)
    
    try:
        provider = HotStocksProvider()
        predictor = StockBreakoutPredictor()
        
        print("📊 获取实时股票数据...")
        df = provider.get_hot_stocks_combined()
        
        if df.empty:
            print("⚠️  无法获取实时数据，使用模拟数据")
            return
        
        print(f"✅ 获取到 {len(df)} 只股票数据")
        
        # 选择前10只股票进行预测
        top_stocks = df.head(10)
        
        print("🔮 对热门股票进行涨停预测...")
        for _, row in top_stocks.iterrows():
            stock_data = {
                'current_price': row['current_price'],
                'high': row['high'],
                'low': row['low'],
                'open': row['open'],
                'volume': row['volume'],
                'amount': row['amount'],
                'change_percent': row['change_percent']
            }
            predictor.add_stock_data(row['code'], stock_data)
        
        # 获取预测结果
        predictions = predictor.get_breakout_predictions(min_score=30)
        
        print(f"✅ 预测完成，发现 {len(predictions)} 只潜力股票")
        
        if predictions:
            print("\n🏆 最有潜力的股票:")
            for pred in predictions[:3]:  # 显示前3只
                stock_info = df[df['code'] == pred['code']].iloc[0]
                print(f"  📈 {pred['code']} - {stock_info['name']}")
                print(f"     评分: {pred['score']} | 价格: {pred['current_price']:.2f}元 | "
                      f"涨跌: {pred['change_percent']:+.2f}% | 量比: {pred['volume_ratio']:.2f}")
                print(f"     原因: {pred['reason']}")
                print()
        
    except Exception as e:
        print(f"❌ 集成测试失败: {e}")

if __name__ == "__main__":
    print("🚀 AI股票交易系统 - 新功能测试")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 运行所有测试
    test_hot_stocks_provider()
    test_breakout_predictor()
    test_integration()
    
    print("\n" + "=" * 50)
    print("✅ 所有测试完成！")
    print("=" * 50) 
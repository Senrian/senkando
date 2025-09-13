#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""
VeighNa AI量化功能简化演示
展示核心AI量化功能，不依赖有问题的alphalens包
"""

import sys
import numpy as np
import pandas as pd
import polars as pl
from datetime import datetime, timedelta

def test_polars():
    """测试Polars数据处理功能"""
    print("=== 测试Polars数据处理 ===")
    
    # 创建示例数据
    dates = pd.date_range('2024-01-01', periods=100, freq='D')
    data = {
        'date': dates,
        'symbol': ['AAPL'] * 100,
        'open': np.random.randn(100).cumsum() + 100,
        'high': np.random.randn(100).cumsum() + 102,
        'low': np.random.randn(100).cumsum() + 98,
        'close': np.random.randn(100).cumsum() + 100,
        'volume': np.random.randint(1000000, 10000000, 100)
    }
    
    # 转换为Polars DataFrame
    df = pl.DataFrame(data)
    print(f"✅ 创建Polars DataFrame: {df.shape}")
    
    # 计算技术指标
    df = df.with_columns([
        # 移动平均
        pl.col('close').rolling_mean(window_size=5).alias('ma5'),
        pl.col('close').rolling_mean(window_size=20).alias('ma20'),
        # 收益率
        pl.col('close').pct_change().alias('returns'),
        # 波动率
        pl.col('close').pct_change().rolling_std(window_size=20).alias('volatility')
    ])
    
    print("✅ 计算技术指标完成")
    print(f"✅ 数据列: {df.columns}")
    
    return df

def test_machine_learning():
    """测试机器学习功能"""
    print("\n=== 测试机器学习模型 ===")
    
    try:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import mean_squared_error, r2_score
        
        # 生成示例特征数据
        np.random.seed(42)
        n_samples = 1000
        n_features = 10
        
        X = np.random.randn(n_samples, n_features)
        # 创建一个简单的目标变量（未来收益率）
        y = np.sum(X[:, :3], axis=1) + 0.1 * np.random.randn(n_samples)
        
        # 分割数据
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # 训练模型
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        # 预测
        y_pred = model.predict(X_test)
        
        # 评估
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        print(f"✅ 随机森林模型训练完成")
        print(f"✅ 均方误差 (MSE): {mse:.4f}")
        print(f"✅ R²分数: {r2:.4f}")
        
        # 特征重要性
        feature_importance = model.feature_importances_
        print(f"✅ 特征重要性: {feature_importance[:5]}")  # 显示前5个特征
        
        return True
        
    except ImportError as e:
        print(f"❌ 机器学习库导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 机器学习测试失败: {e}")
        return False

def test_deep_learning():
    """测试深度学习功能"""
    print("\n=== 测试深度学习模型 ===")
    
    try:
        import torch
        import torch.nn as nn
        import torch.optim as optim
        
        # 定义简单的神经网络
        class SimpleNet(nn.Module):
            def __init__(self, input_size=10, hidden_size=64, output_size=1):
                super(SimpleNet, self).__init__()
                self.fc1 = nn.Linear(input_size, hidden_size)
                self.fc2 = nn.Linear(hidden_size, hidden_size)
                self.fc3 = nn.Linear(hidden_size, output_size)
                self.relu = nn.ReLU()
                self.dropout = nn.Dropout(0.2)
                
            def forward(self, x):
                x = self.relu(self.fc1(x))
                x = self.dropout(x)
                x = self.relu(self.fc2(x))
                x = self.dropout(x)
                x = self.fc3(x)
                return x
        
        # 创建模型
        model = SimpleNet()
        criterion = nn.MSELoss()
        optimizer = optim.Adam(model.parameters(), lr=0.001)
        
        # 生成示例数据
        X = torch.randn(1000, 10)
        y = torch.sum(X[:, :3], dim=1, keepdim=True) + 0.1 * torch.randn(1000, 1)
        
        # 简单训练
        model.train()
        for epoch in range(10):
            optimizer.zero_grad()
            outputs = model(X)
            loss = criterion(outputs, y)
            loss.backward()
            optimizer.step()
        
        print(f"✅ PyTorch神经网络训练完成")
        print(f"✅ 最终损失: {loss.item():.4f}")
        print(f"✅ 模型参数数量: {sum(p.numel() for p in model.parameters())}")
        
        return True
        
    except ImportError as e:
        print(f"❌ PyTorch导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 深度学习测试失败: {e}")
        return False

def test_data_processing():
    """测试数据处理功能"""
    print("\n=== 测试数据处理功能 ===")
    
    # 创建多标的数据
    symbols = ['AAPL', 'GOOGL', 'MSFT', 'TSLA']
    dates = pd.date_range('2024-01-01', periods=50, freq='D')
    
    all_data = []
    for symbol in symbols:
        for date in dates:
            all_data.append({
                'date': date,
                'symbol': symbol,
                'close': 100 + np.random.randn() * 10,
                'volume': np.random.randint(1000000, 10000000),
                'returns': np.random.randn() * 0.02
            })
    
    # 转换为Polars DataFrame
    df = pl.DataFrame(all_data)
    
    # 数据处理操作
    result = df.group_by('symbol').agg([
        pl.col('close').mean().alias('avg_close'),
        pl.col('volume').sum().alias('total_volume'),
        pl.col('returns').std().alias('volatility'),
        pl.col('date').count().alias('trading_days')
    ])
    
    print(f"✅ 处理了 {len(symbols)} 个标的，{len(dates)} 个交易日")
    print("✅ 聚合统计结果:")
    print(result)
    
    return result

def show_ai_capabilities():
    """展示AI量化能力"""
    print("\n=== VeighNa AI量化能力展示 ===")
    
    capabilities = [
        ("📊 数据处理", "Polars高性能DataFrame，支持大规模数据处理"),
        ("🤖 机器学习", "集成scikit-learn，支持多种ML算法"),
        ("🧠 深度学习", "PyTorch支持，可构建复杂神经网络"),
        ("📈 特征工程", "丰富的技术指标和因子计算"),
        ("🔍 因子挖掘", "Alpha158等经典因子库"),
        ("📋 策略回测", "完整的回测分析框架"),
        ("⚡ 高性能计算", "向量化计算和并行处理"),
        ("🎯 信号生成", "ML模型驱动的交易信号")
    ]
    
    for title, desc in capabilities:
        print(f"{title}: {desc}")

def main():
    """主函数"""
    print("VeighNa AI量化功能简化演示")
    print("=" * 50)
    
    try:
        # 测试数据处理
        df = test_polars()
        
        # 测试机器学习
        ml_success = test_machine_learning()
        
        # 测试深度学习
        dl_success = test_deep_learning()
        
        # 测试数据处理
        test_data_processing()
        
        # 展示能力
        show_ai_capabilities()
        
        print("\n" + "=" * 50)
        print("🎉 AI量化功能演示完成！")
        
        success_count = sum([True, ml_success, dl_success])  # Polars总是成功
        print(f"✅ 成功测试: {success_count}/3 个模块")
        
        if success_count == 3:
            print("🚀 所有AI量化功能正常！")
        else:
            print("⚠️ 部分功能可能需要额外配置")
        
        print("\n💡 接下来可以:")
        print("1. 开发自己的量化策略")
        print("2. 使用真实市场数据进行回测")
        print("3. 部署到实盘交易环境")
        
    except Exception as e:
        print(f"\n❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 
#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""
AI驱动股票预测与量化交易系统
基于VeighNa框架构建的智能量化交易平台
支持上证股票的实时分析、预测和交易
"""

import sys
import os
import json
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import polars as pl
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
import pyqtgraph as pg
from pyqtgraph import PlotWidget
import requests

# 机器学习和深度学习库
try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import mean_squared_error, r2_score
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    DL_AVAILABLE = True
except ImportError:
    DL_AVAILABLE = False

# VeighNa相关导入
try:
    from vnpy.event import EventEngine
    from vnpy.trader.engine import MainEngine
    from vnpy.trader.ui import create_qapp
    VNPY_AVAILABLE = True
except ImportError:
    VNPY_AVAILABLE = False


class StockDataProvider:
    """股票数据提供器"""
    
    def __init__(self):
        self.cache = {}
        self.db_path = "stock_data.db"
        self.init_database()
    
    def init_database(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建股票数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stock_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                date TEXT NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume INTEGER,
                amount REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(symbol, date)
            )
        ''')
        
        # 创建预测结果表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                date TEXT NOT NULL,
                model_type TEXT NOT NULL,
                predicted_price REAL,
                confidence REAL,
                actual_price REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_stock_list(self) -> List[Dict]:
        """获取上证股票列表"""
        # 模拟上证股票数据
        stocks = [
            {"symbol": "000001.SH", "name": "上证指数", "industry": "指数"},
            {"symbol": "600036.SH", "name": "招商银行", "industry": "银行"},
            {"symbol": "600519.SH", "name": "贵州茅台", "industry": "白酒"},
            {"symbol": "600276.SH", "name": "恒瑞医药", "industry": "医药"},
            {"symbol": "600887.SH", "name": "伊利股份", "industry": "食品"},
            {"symbol": "601318.SH", "name": "中国平安", "industry": "保险"},
            {"symbol": "601166.SH", "name": "兴业银行", "industry": "银行"},
            {"symbol": "600000.SH", "name": "浦发银行", "industry": "银行"},
            {"symbol": "601398.SH", "name": "工商银行", "industry": "银行"},
            {"symbol": "000002.SZ", "name": "万科A", "industry": "房地产"},
        ]
        return stocks
    
    def get_historical_data(self, symbol: str, days: int = 252) -> pd.DataFrame:
        """获取历史数据"""
        try:
            # 首先尝试从数据库获取
            conn = sqlite3.connect(self.db_path)
            query = '''
                SELECT date, open, high, low, close, volume, amount
                FROM stock_data 
                WHERE symbol = ? 
                ORDER BY date DESC 
                LIMIT ?
            '''
            df = pd.read_sql_query(query, conn, params=(symbol, days))
            conn.close()
            
            if df is None or df.empty or len(df) < days:
                # 如果数据不足，生成模拟数据
                df = self._generate_mock_data(symbol, days)
                self._save_to_database(symbol, df)
            
            # 确保返回的DataFrame不为空
            if df is None or df.empty:
                df = self._generate_mock_data(symbol, days)
            
            return df.sort_values('date').reset_index(drop=True)
        except Exception as e:
            print(f"获取历史数据出错: {e}")
            # 返回模拟数据作为备选
            return self._generate_mock_data(symbol, days)
    
    def _generate_mock_data(self, symbol: str, days: int) -> pd.DataFrame:
        """生成模拟股票数据"""
        np.random.seed(hash(symbol) % 2**32)
        
        # 基础价格设置
        base_prices = {
            "600519.SH": 1800,  # 贵州茅台
            "600036.SH": 45,    # 招商银行
            "601318.SH": 55,    # 中国平安
            "600276.SH": 85,    # 恒瑞医药
            "600887.SH": 35,    # 伊利股份
        }
        
        base_price = base_prices.get(symbol, 50)
        
        # 生成日期序列
        end_date = datetime.now()
        dates = [end_date - timedelta(days=i) for i in range(days)]
        dates.reverse()
        
        # 生成价格数据（随机游走 + 趋势）
        prices = []
        current_price = base_price
        
        for i, date in enumerate(dates):
            # 添加长期趋势
            trend = 0.0002 * i  # 轻微上涨趋势
            
            # 添加随机波动
            daily_return = np.random.normal(trend, 0.02)
            current_price *= (1 + daily_return)
            
            # 生成OHLC数据
            open_price = current_price * (1 + np.random.normal(0, 0.005))
            high_price = max(open_price, current_price) * (1 + abs(np.random.normal(0, 0.01)))
            low_price = min(open_price, current_price) * (1 - abs(np.random.normal(0, 0.01)))
            close_price = current_price
            
            volume = int(np.random.lognormal(13, 0.5))  # 成交量
            amount = volume * close_price  # 成交额
            
            prices.append({
                'date': date.strftime('%Y-%m-%d'),
                'open': round(open_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(close_price, 2),
                'volume': volume,
                'amount': round(amount, 2)
            })
        
        return pd.DataFrame(prices)
    
    def _save_to_database(self, symbol: str, df: pd.DataFrame):
        """保存数据到数据库"""
        conn = sqlite3.connect(self.db_path)
        
        for _, row in df.iterrows():
            conn.execute('''
                INSERT OR REPLACE INTO stock_data 
                (symbol, date, open, high, low, close, volume, amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (symbol, row['date'], row['open'], row['high'], 
                  row['low'], row['close'], row['volume'], row['amount']))
        
        conn.commit()
        conn.close()


class TechnicalIndicators:
    """技术指标计算器"""
    
    @staticmethod
    def calculate_ma(data: pd.Series, window: int) -> pd.Series:
        """计算移动平均线"""
        return data.rolling(window=window).mean()
    
    @staticmethod
    def calculate_ema(data: pd.Series, window: int) -> pd.Series:
        """计算指数移动平均线"""
        return data.ewm(span=window).mean()
    
    @staticmethod
    def calculate_rsi(data: pd.Series, window: int = 14) -> pd.Series:
        """计算RSI指标"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    @staticmethod
    def calculate_macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict:
        """计算MACD指标"""
        ema_fast = data.ewm(span=fast).mean()
        ema_slow = data.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line
        
        return {
            'macd': macd,
            'signal': signal_line,
            'histogram': histogram
        }
    
    @staticmethod
    def calculate_bollinger_bands(data: pd.Series, window: int = 20, std_dev: int = 2) -> Dict:
        """计算布林带"""
        ma = data.rolling(window=window).mean()
        std = data.rolling(window=window).std()
        
        return {
            'middle': ma,
            'upper': ma + (std * std_dev),
            'lower': ma - (std * std_dev)
        }


class AIPredictor:
    """AI预测模型"""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_columns = [
            'close', 'volume', 'ma5', 'ma10', 'ma20', 'rsi', 'macd', 'bb_position'
        ]
    
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """准备特征数据"""
        # 计算技术指标
        df['ma5'] = TechnicalIndicators.calculate_ma(df['close'], 5)
        df['ma10'] = TechnicalIndicators.calculate_ma(df['close'], 10)
        df['ma20'] = TechnicalIndicators.calculate_ma(df['close'], 20)
        df['rsi'] = TechnicalIndicators.calculate_rsi(df['close'])
        
        macd_data = TechnicalIndicators.calculate_macd(df['close'])
        df['macd'] = macd_data['macd']
        
        bb_data = TechnicalIndicators.calculate_bollinger_bands(df['close'])
        df['bb_position'] = (df['close'] - bb_data['lower']) / (bb_data['upper'] - bb_data['lower'])
        
        # 添加收益率特征
        df['returns'] = df['close'].pct_change()
        df['volatility'] = df['returns'].rolling(20).std()
        
        # 添加价格相对位置
        df['price_position'] = (df['close'] - df['close'].rolling(20).min()) / (
            df['close'].rolling(20).max() - df['close'].rolling(20).min()
        )
        
        return df
    
    def train_random_forest(self, symbol: str, df: pd.DataFrame) -> Dict:
        """训练随机森林模型"""
        if not ML_AVAILABLE:
            return {"error": "机器学习库不可用"}
        
        # 准备特征
        df = self.prepare_features(df)
        df = df.dropna()
        
        if len(df) < 50:
            return {"error": "数据不足，无法训练模型"}
        
        # 准备特征和标签
        features = df[self.feature_columns].values
        # 预测未来1天的收益率
        labels = df['close'].shift(-1).pct_change().values[:-1]
        features = features[:-1]
        
        # 分割数据
        X_train, X_test, y_train, y_test = train_test_split(
            features, labels, test_size=0.2, random_state=42
        )
        
        # 标准化
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # 训练模型
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X_train_scaled, y_train)
        
        # 预测和评估
        y_pred = model.predict(X_test_scaled)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # 保存模型
        self.models[f"{symbol}_rf"] = model
        self.scalers[f"{symbol}_rf"] = scaler
        
        return {
            "model_type": "随机森林",
            "mse": mse,
            "r2": r2,
            "feature_importance": dict(zip(self.feature_columns, model.feature_importances_))
        }
    
    def predict_price(self, symbol: str, df: pd.DataFrame, model_type: str = "rf") -> Dict:
        """预测股价"""
        model_key = f"{symbol}_{model_type}"
        
        if model_key not in self.models:
            return {"error": "模型未训练"}
        
        # 准备最新数据
        df = self.prepare_features(df)
        latest_features = df[self.feature_columns].iloc[-1:].values
        
        # 标准化
        scaler = self.scalers[model_key]
        latest_features_scaled = scaler.transform(latest_features)
        
        # 预测
        model = self.models[model_key]
        predicted_return = model.predict(latest_features_scaled)[0]
        
        # 计算预测价格
        current_price = df['close'].iloc[-1]
        predicted_price = current_price * (1 + predicted_return)
        
        # 计算置信度（基于模型的预测方差）
        if hasattr(model, 'predict'):
            # 对于随机森林，计算树的预测方差
            tree_predictions = np.array([tree.predict(latest_features_scaled) for tree in model.estimators_])
            confidence = 1 / (1 + np.std(tree_predictions))
        else:
            confidence = 0.5
        
        return {
            "current_price": current_price,
            "predicted_price": predicted_price,
            "predicted_return": predicted_return,
            "confidence": confidence,
            "direction": "上涨" if predicted_return > 0 else "下跌"
        }


class TradingStrategy:
    """交易策略"""
    
    def __init__(self):
        self.positions = {}
        self.orders = []
        self.balance = 1000000  # 初始资金100万
        self.total_value = self.balance
    
    def generate_signals(self, symbol: str, df: pd.DataFrame, prediction: Dict) -> Dict:
        """生成交易信号"""
        signals = {
            "buy": False,
            "sell": False,
            "hold": True,
            "confidence": 0,
            "reason": ""
        }
        
        if len(df) < 20:
            return signals
        
        current_price = df['close'].iloc[-1]
        ma5 = TechnicalIndicators.calculate_ma(df['close'], 5).iloc[-1]
        ma20 = TechnicalIndicators.calculate_ma(df['close'], 20).iloc[-1]
        rsi = TechnicalIndicators.calculate_rsi(df['close']).iloc[-1]
        
        # 技术指标信号
        tech_score = 0
        reasons = []
        
        # 均线信号
        if ma5 > ma20 and current_price > ma5:
            tech_score += 1
            reasons.append("均线多头排列")
        elif ma5 < ma20 and current_price < ma5:
            tech_score -= 1
            reasons.append("均线空头排列")
        
        # RSI信号
        if rsi < 30:
            tech_score += 1
            reasons.append("RSI超卖")
        elif rsi > 70:
            tech_score -= 1
            reasons.append("RSI超买")
        
        # AI预测信号
        ai_score = 0
        if 'predicted_return' in prediction:
            pred_return = prediction['predicted_return']
            confidence = prediction.get('confidence', 0.5)
            
            if pred_return > 0.02 and confidence > 0.6:
                ai_score += 2
                reasons.append(f"AI预测上涨{pred_return:.2%}")
            elif pred_return < -0.02 and confidence > 0.6:
                ai_score -= 2
                reasons.append(f"AI预测下跌{pred_return:.2%}")
        
        # 综合信号
        total_score = tech_score + ai_score
        
        if total_score >= 2:
            signals["buy"] = True
            signals["hold"] = False
            signals["confidence"] = min(0.8, (total_score / 4) * 0.8)
        elif total_score <= -2:
            signals["sell"] = True
            signals["hold"] = False
            signals["confidence"] = min(0.8, abs(total_score / 4) * 0.8)
        
        signals["reason"] = "; ".join(reasons)
        
        return signals


class StockChartWidget(QWidget):
    """股票图表组件"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 创建图表
        self.plot_widget = PlotWidget()
        self.plot_widget.setBackground('white')
        self.plot_widget.setLabel('left', '价格', units='元')
        self.plot_widget.setLabel('bottom', '时间')
        self.plot_widget.showGrid(x=True, y=True)
        
        layout.addWidget(self.plot_widget)
        self.setLayout(layout)
    
    def update_chart(self, df: pd.DataFrame, predictions: Dict = None):
        """更新图表"""
        self.plot_widget.clear()
        
        if df is None or df.empty:
            return
        
        # 转换日期为数字
        dates = pd.to_datetime(df['date'])
        x_data = np.arange(len(dates))
        
        # 绘制K线图（简化为收盘价线图）
        self.plot_widget.plot(x_data, df['close'].values, 
                             pen=pg.mkPen(color='blue', width=2), 
                             name='收盘价')
        
        # 绘制移动平均线
        if len(df) >= 5:
            ma5 = TechnicalIndicators.calculate_ma(df['close'], 5)
            self.plot_widget.plot(x_data, ma5.values, 
                                 pen=pg.mkPen(color='red', width=1), 
                                 name='MA5')
        
        if len(df) >= 20:
            ma20 = TechnicalIndicators.calculate_ma(df['close'], 20)
            self.plot_widget.plot(x_data, ma20.values, 
                                 pen=pg.mkPen(color='green', width=1), 
                                 name='MA20')
        
        # 如果有预测数据，绘制预测点
        if predictions and 'predicted_price' in predictions:
            pred_price = predictions['predicted_price']
            self.plot_widget.plot([len(x_data)], [pred_price], 
                                 pen=None, symbol='o', symbolBrush='red', 
                                 symbolSize=10, name='预测价格')


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.data_provider = StockDataProvider()
        self.ai_predictor = AIPredictor()
        self.trading_strategy = TradingStrategy()
        self.current_symbol = None
        self.current_data = None
        
        self.init_ui()
        self.load_stock_list()
        
        # 启动定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(5000)  # 5秒更新一次
    
    def init_ui(self):
        self.setWindowTitle("AI驱动股票预测与量化交易系统")
        self.setGeometry(100, 100, 1400, 900)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 左侧面板
        left_panel = self.create_left_panel()
        main_layout.addWidget(left_panel, 1)
        
        # 右侧面板
        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 3)
        
        # 创建状态栏
        self.statusBar().showMessage("系统就绪")
        
        # 创建菜单栏
        self.create_menu_bar()
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        export_action = QAction('导出数据', self)
        export_action.triggered.connect(self.export_data)
        file_menu.addAction(export_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu('工具')
        
        train_action = QAction('训练模型', self)
        train_action.triggered.connect(self.train_models)
        tools_menu.addAction(train_action)
        
        backtest_action = QAction('策略回测', self)
        backtest_action.triggered.connect(self.run_backtest)
        tools_menu.addAction(backtest_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_left_panel(self):
        """创建左侧面板"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # 股票选择
        stock_group = QGroupBox("股票选择")
        stock_layout = QVBoxLayout()
        
        self.stock_combo = QComboBox()
        self.stock_combo.currentTextChanged.connect(self.on_stock_changed)
        stock_layout.addWidget(self.stock_combo)
        
        refresh_btn = QPushButton("刷新数据")
        refresh_btn.clicked.connect(self.refresh_data)
        stock_layout.addWidget(refresh_btn)
        
        stock_group.setLayout(stock_layout)
        layout.addWidget(stock_group)
        
        # 实时信息
        info_group = QGroupBox("实时信息")
        info_layout = QFormLayout()
        
        self.price_label = QLabel("--")
        self.change_label = QLabel("--")
        self.volume_label = QLabel("--")
        self.market_cap_label = QLabel("--")
        
        info_layout.addRow("当前价格:", self.price_label)
        info_layout.addRow("涨跌幅:", self.change_label)
        info_layout.addRow("成交量:", self.volume_label)
        info_layout.addRow("市值:", self.market_cap_label)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # AI预测
        prediction_group = QGroupBox("AI预测")
        prediction_layout = QFormLayout()
        
        self.pred_price_label = QLabel("--")
        self.pred_direction_label = QLabel("--")
        self.pred_confidence_label = QLabel("--")
        
        prediction_layout.addRow("预测价格:", self.pred_price_label)
        prediction_layout.addRow("预测方向:", self.pred_direction_label)
        prediction_layout.addRow("置信度:", self.pred_confidence_label)
        
        prediction_group.setLayout(prediction_layout)
        layout.addWidget(prediction_group)
        
        # 交易信号
        signal_group = QGroupBox("交易信号")
        signal_layout = QVBoxLayout()
        
        self.signal_label = QLabel("持有")
        self.signal_label.setAlignment(Qt.AlignCenter)
        self.signal_label.setStyleSheet("font-size: 16px; font-weight: bold; padding: 10px;")
        signal_layout.addWidget(self.signal_label)
        
        self.signal_reason_label = QLabel("--")
        self.signal_reason_label.setWordWrap(True)
        signal_layout.addWidget(self.signal_reason_label)
        
        signal_group.setLayout(signal_layout)
        layout.addWidget(signal_group)
        
        # 账户信息
        account_group = QGroupBox("账户信息")
        account_layout = QFormLayout()
        
        self.balance_label = QLabel(f"¥{self.trading_strategy.balance:,.2f}")
        self.total_value_label = QLabel(f"¥{self.trading_strategy.total_value:,.2f}")
        self.profit_label = QLabel("¥0.00")
        
        account_layout.addRow("可用资金:", self.balance_label)
        account_layout.addRow("总资产:", self.total_value_label)
        account_layout.addRow("盈亏:", self.profit_label)
        
        account_group.setLayout(account_layout)
        layout.addWidget(account_group)
        
        layout.addStretch()
        panel.setLayout(layout)
        return panel
    
    def create_right_panel(self):
        """创建右侧面板"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # 创建选项卡
        tab_widget = QTabWidget()
        
        # 价格图表选项卡
        chart_tab = QWidget()
        chart_layout = QVBoxLayout()
        
        self.chart_widget = StockChartWidget()
        chart_layout.addWidget(self.chart_widget)
        
        chart_tab.setLayout(chart_layout)
        tab_widget.addTab(chart_tab, "价格图表")
        
        # 技术指标选项卡
        indicators_tab = self.create_indicators_tab()
        tab_widget.addTab(indicators_tab, "技术指标")
        
        # 模型分析选项卡
        model_tab = self.create_model_tab()
        tab_widget.addTab(model_tab, "模型分析")
        
        # 交易记录选项卡
        trading_tab = self.create_trading_tab()
        tab_widget.addTab(trading_tab, "交易记录")
        
        layout.addWidget(tab_widget)
        panel.setLayout(layout)
        return panel
    
    def create_indicators_tab(self):
        """创建技术指标选项卡"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 指标表格
        self.indicators_table = QTableWidget()
        self.indicators_table.setColumnCount(3)
        self.indicators_table.setHorizontalHeaderLabels(["指标", "数值", "信号"])
        
        layout.addWidget(self.indicators_table)
        tab.setLayout(layout)
        return tab
    
    def create_model_tab(self):
        """创建模型分析选项卡"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 模型性能
        performance_group = QGroupBox("模型性能")
        performance_layout = QFormLayout()
        
        self.model_mse_label = QLabel("--")
        self.model_r2_label = QLabel("--")
        self.model_accuracy_label = QLabel("--")
        
        performance_layout.addRow("均方误差:", self.model_mse_label)
        performance_layout.addRow("R²分数:", self.model_r2_label)
        performance_layout.addRow("预测准确率:", self.model_accuracy_label)
        
        performance_group.setLayout(performance_layout)
        layout.addWidget(performance_group)
        
        # 特征重要性
        importance_group = QGroupBox("特征重要性")
        importance_layout = QVBoxLayout()
        
        self.importance_table = QTableWidget()
        self.importance_table.setColumnCount(2)
        self.importance_table.setHorizontalHeaderLabels(["特征", "重要性"])
        
        importance_layout.addWidget(self.importance_table)
        importance_group.setLayout(importance_layout)
        layout.addWidget(importance_group)
        
        tab.setLayout(layout)
        return tab
    
    def create_trading_tab(self):
        """创建交易记录选项卡"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 交易记录表格
        self.trading_table = QTableWidget()
        self.trading_table.setColumnCount(6)
        self.trading_table.setHorizontalHeaderLabels([
            "时间", "股票", "操作", "价格", "数量", "金额"
        ])
        
        layout.addWidget(self.trading_table)
        tab.setLayout(layout)
        return tab
    
    def load_stock_list(self):
        """加载股票列表"""
        stocks = self.data_provider.get_stock_list()
        for stock in stocks:
            self.stock_combo.addItem(f"{stock['symbol']} - {stock['name']}", stock['symbol'])
    
    def on_stock_changed(self, text):
        """股票选择改变"""
        if not text:
            return
        
        symbol = self.stock_combo.currentData()
        if symbol:
            self.current_symbol = symbol
            self.load_stock_data()
    
    def load_stock_data(self):
        """加载股票数据"""
        if not self.current_symbol:
            return
        
        try:
            # 获取历史数据
            df = self.data_provider.get_historical_data(self.current_symbol)
            self.current_data = df
            
            # 更新图表
            self.chart_widget.update_chart(df)
            
            # 更新实时信息
            self.update_real_time_info(df)
            
            # 更新技术指标
            self.update_indicators(df)
            
            # 进行AI预测
            self.make_prediction()
            
            self.statusBar().showMessage(f"已加载 {self.current_symbol} 数据")
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载数据失败: {str(e)}")
    
    def update_real_time_info(self, df: pd.DataFrame):
        """更新实时信息"""
        if df is None or df.empty:
            return
        
        current_price = df['close'].iloc[-1]
        prev_price = df['close'].iloc[-2] if len(df) > 1 else current_price
        change = current_price - prev_price
        change_pct = (change / prev_price) * 100 if prev_price != 0 else 0
        volume = df['volume'].iloc[-1]
        
        self.price_label.setText(f"¥{current_price:.2f}")
        
        change_text = f"{change:+.2f} ({change_pct:+.2f}%)"
        if change > 0:
            self.change_label.setStyleSheet("color: red;")
            self.change_label.setText(f"+{change_text}")
        elif change < 0:
            self.change_label.setStyleSheet("color: green;")
            self.change_label.setText(change_text)
        else:
            self.change_label.setStyleSheet("color: black;")
            self.change_label.setText(change_text)
        
        self.volume_label.setText(f"{volume:,}")
        
        # 估算市值（简化计算）
        market_cap = current_price * 1000000000  # 假设10亿股本
        if market_cap > 1e12:
            market_cap_text = f"{market_cap/1e12:.2f}万亿"
        elif market_cap > 1e8:
            market_cap_text = f"{market_cap/1e8:.2f}亿"
        else:
            market_cap_text = f"{market_cap/1e4:.2f}万"
        
        self.market_cap_label.setText(market_cap_text)
    
    def update_indicators(self, df: pd.DataFrame):
        """更新技术指标"""
        if df is None or df.empty or len(df) < 20:
            return
        
        # 计算指标
        current_price = df['close'].iloc[-1]
        ma5 = TechnicalIndicators.calculate_ma(df['close'], 5).iloc[-1]
        ma20 = TechnicalIndicators.calculate_ma(df['close'], 20).iloc[-1]
        rsi = TechnicalIndicators.calculate_rsi(df['close']).iloc[-1]
        
        macd_data = TechnicalIndicators.calculate_macd(df['close'])
        macd = macd_data['macd'].iloc[-1]
        
        bb_data = TechnicalIndicators.calculate_bollinger_bands(df['close'])
        bb_upper = bb_data['upper'].iloc[-1]
        bb_lower = bb_data['lower'].iloc[-1]
        
        # 更新表格
        indicators = [
            ("MA5", f"{ma5:.2f}", "多头" if current_price > ma5 else "空头"),
            ("MA20", f"{ma20:.2f}", "多头" if current_price > ma20 else "空头"),
            ("RSI", f"{rsi:.2f}", "超买" if rsi > 70 else "超卖" if rsi < 30 else "中性"),
            ("MACD", f"{macd:.4f}", "多头" if macd > 0 else "空头"),
            ("布林上轨", f"{bb_upper:.2f}", "压力"),
            ("布林下轨", f"{bb_lower:.2f}", "支撑"),
        ]
        
        self.indicators_table.setRowCount(len(indicators))
        for i, (name, value, signal) in enumerate(indicators):
            self.indicators_table.setItem(i, 0, QTableWidgetItem(name))
            self.indicators_table.setItem(i, 1, QTableWidgetItem(value))
            self.indicators_table.setItem(i, 2, QTableWidgetItem(signal))
    
    def make_prediction(self):
        """进行AI预测"""
        if self.current_data is None or self.current_data.empty:
            return
        
        try:
            # 训练模型（如果还没有训练）
            model_key = f"{self.current_symbol}_rf"
            if model_key not in self.ai_predictor.models:
                result = self.ai_predictor.train_random_forest(self.current_symbol, self.current_data)
                if "error" in result:
                    self.pred_price_label.setText("训练失败")
                    return
                
                # 更新模型性能显示
                self.model_mse_label.setText(f"{result['mse']:.6f}")
                self.model_r2_label.setText(f"{result['r2']:.4f}")
                
                # 更新特征重要性
                importance = result.get('feature_importance', {})
                self.importance_table.setRowCount(len(importance))
                for i, (feature, imp) in enumerate(importance.items()):
                    self.importance_table.setItem(i, 0, QTableWidgetItem(feature))
                    self.importance_table.setItem(i, 1, QTableWidgetItem(f"{imp:.4f}"))
            
            # 进行预测
            prediction = self.ai_predictor.predict_price(self.current_symbol, self.current_data)
            
            if "error" not in prediction:
                self.pred_price_label.setText(f"¥{prediction['predicted_price']:.2f}")
                self.pred_direction_label.setText(prediction['direction'])
                self.pred_confidence_label.setText(f"{prediction['confidence']:.2%}")
                
                # 生成交易信号
                signals = self.trading_strategy.generate_signals(
                    self.current_symbol, self.current_data, prediction
                )
                
                self.update_trading_signals(signals)
                
                # 更新图表（包含预测）
                self.chart_widget.update_chart(self.current_data, prediction)
            
        except Exception as e:
            print(f"预测错误: {e}")
            self.pred_price_label.setText("预测失败")
    
    def update_trading_signals(self, signals: Dict):
        """更新交易信号"""
        if signals['buy']:
            self.signal_label.setText("买入")
            self.signal_label.setStyleSheet(
                "font-size: 16px; font-weight: bold; padding: 10px; "
                "background-color: #ffcccc; color: red;"
            )
        elif signals['sell']:
            self.signal_label.setText("卖出")
            self.signal_label.setStyleSheet(
                "font-size: 16px; font-weight: bold; padding: 10px; "
                "background-color: #ccffcc; color: green;"
            )
        else:
            self.signal_label.setText("持有")
            self.signal_label.setStyleSheet(
                "font-size: 16px; font-weight: bold; padding: 10px; "
                "background-color: #f0f0f0; color: black;"
            )
        
        self.signal_reason_label.setText(signals.get('reason', '--'))
    
    def update_data(self):
        """定时更新数据"""
        if self.current_symbol:
            # 这里可以添加实时数据更新逻辑
            pass
    
    def refresh_data(self):
        """刷新数据"""
        if self.current_symbol:
            self.load_stock_data()
    
    def train_models(self):
        """训练模型"""
        if not self.current_symbol or self.current_data is None or self.current_data.empty:
            QMessageBox.warning(self, "警告", "请先选择股票")
            return
        
        # 显示进度对话框
        progress = QProgressDialog("正在训练模型...", "取消", 0, 100, self)
        progress.setWindowModality(Qt.WindowModal)
        progress.show()
        
        try:
            progress.setValue(50)
            result = self.ai_predictor.train_random_forest(self.current_symbol, self.current_data)
            progress.setValue(100)
            
            if "error" in result:
                QMessageBox.warning(self, "错误", result["error"])
            else:
                QMessageBox.information(self, "成功", 
                    f"模型训练完成\nR²分数: {result['r2']:.4f}")
                
                # 更新显示
                self.make_prediction()
        
        except Exception as e:
            QMessageBox.critical(self, "错误", f"训练失败: {str(e)}")
        finally:
            progress.close()
    
    def run_backtest(self):
        """运行策略回测"""
        if not self.current_symbol or not self.current_data:
            QMessageBox.warning(self, "警告", "请先选择股票")
            return
        
        QMessageBox.information(self, "回测", "回测功能开发中...")
    
    def export_data(self):
        """导出数据"""
        if self.current_data is None or self.current_data.empty:
            QMessageBox.warning(self, "警告", "没有数据可导出")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "导出数据", f"{self.current_symbol}_data.csv", 
            "CSV files (*.csv)"
        )
        
        if filename:
            self.current_data.to_csv(filename, index=False)
            QMessageBox.information(self, "成功", "数据导出成功")
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于", 
            "AI驱动股票预测与量化交易系统\n\n"
            "基于VeighNa框架开发\n"
            "集成机器学习和深度学习技术\n"
            "支持上证股票分析和预测\n\n"
            "版本: 1.0.0")


def main():
    """主函数"""
    # 创建应用
    if VNPY_AVAILABLE:
        app = create_qapp()
    else:
        app = QApplication(sys.argv)
    
    # 设置应用信息
    app.setApplicationName("AI股票交易系统")
    app.setApplicationVersion("1.0.0")
    
    # 设置样式
    app.setStyle('Fusion')
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用
    sys.exit(app.exec())


if __name__ == "__main__":
    main() 
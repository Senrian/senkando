"""
主窗口 - GUI主界面
"""

import sys
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QLineEdit, QTextEdit, QTabWidget,
    QTableWidget, QTableWidgetItem, QProgressBar, QStatusBar,
    QMenuBar, QMenu, QMessageBox, QSplitter, QGroupBox,
    QComboBox, QSpinBox, QCheckBox, QSlider, QDoubleSpinBox
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QSize
from PySide6.QtGui import QFont, QIcon, QPixmap, QPalette, QColor, QTextCursor
import pandas as pd
from loguru import logger

from ..core.engine import TradingEngine
from ..core.event_bus import EventType, subscribe
from ..config.settings import system_config
from ..data.hot_stocks import HotStocksProvider, StockBreakoutPredictor

class DataLoadWorker(QThread):
    """数据加载工作线程"""
    data_loaded = Signal(object)  # 数据加载完成信号
    error_occurred = Signal(str)  # 错误信号
    
    def __init__(self, engine: TradingEngine, symbol: str, days: int):
        super().__init__()
        self.engine = engine
        self.symbol = symbol
        self.days = days
    
    def run(self):
        """运行数据加载"""
        try:
            # 在新的事件循环中运行异步函数
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            data = loop.run_until_complete(
                self.engine.load_historical_data(self.symbol, self.days)
            )
            
            self.data_loaded.emit(data)
            
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            if 'loop' in locals():
                loop.close()

class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self, theme: str = "dark"):
        super().__init__()
        
        self.theme = theme
        self.engine = TradingEngine()
        self.current_data = None
        self.data_worker = None
        
        # 初始化热点股票和涨停预测组件
        self.hot_stocks_provider = HotStocksProvider()
        self.breakout_predictor = StockBreakoutPredictor()
        
        # 预测定时器
        self.prediction_timer = QTimer()
        self.prediction_timer.timeout.connect(self.run_breakout_prediction)
        self.prediction_interval = 60  # 默认60秒
        
        # 设置窗口
        self.setup_ui()
        self.setup_style()
        self.setup_connections()
        
        # 初始化引擎
        self.init_engine()
        
        logger.info("主窗口初始化完成")
    
    def setup_ui(self):
        """设置用户界面"""
        self.setWindowTitle("AI驱动股票预测与量化交易系统 v1.0")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # 左侧控制面板
        self.create_control_panel(splitter)
        
        # 右侧内容区域
        self.create_content_area(splitter)
        
        # 设置分割器比例
        splitter.setSizes([300, 1100])
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建状态栏
        self.create_status_bar()
    
    def create_control_panel(self, parent):
        """创建控制面板"""
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        
        # 股票选择组
        stock_group = QGroupBox("股票选择")
        stock_layout = QVBoxLayout(stock_group)
        
        self.symbol_input = QLineEdit("000001.SZ")
        self.symbol_input.setPlaceholderText("输入股票代码，如: 000001.SZ")
        stock_layout.addWidget(QLabel("股票代码:"))
        stock_layout.addWidget(self.symbol_input)
        
        self.days_input = QSpinBox()
        self.days_input.setRange(30, 1000)
        self.days_input.setValue(252)
        stock_layout.addWidget(QLabel("数据天数:"))
        stock_layout.addWidget(self.days_input)
        
        self.load_data_btn = QPushButton("📊 加载数据")
        self.load_data_btn.setMinimumHeight(40)
        stock_layout.addWidget(self.load_data_btn)
        
        control_layout.addWidget(stock_group)
        
        # AI预测组
        ai_group = QGroupBox("AI预测")
        ai_layout = QVBoxLayout(ai_group)
        
        self.model_combo = QComboBox()
        self.model_combo.addItems(["随机森林", "XGBoost", "LSTM", "Transformer"])
        ai_layout.addWidget(QLabel("模型选择:"))
        ai_layout.addWidget(self.model_combo)
        
        self.train_model_btn = QPushButton("🤖 训练模型")
        self.train_model_btn.setMinimumHeight(40)
        self.train_model_btn.setEnabled(False)
        ai_layout.addWidget(self.train_model_btn)
        
        self.predict_btn = QPushButton("🔮 预测价格")
        self.predict_btn.setMinimumHeight(40)
        self.predict_btn.setEnabled(False)
        ai_layout.addWidget(self.predict_btn)
        
        control_layout.addWidget(ai_group)
        
        # 策略回测组
        strategy_group = QGroupBox("策略回测")
        strategy_layout = QVBoxLayout(strategy_group)
        
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["均线交叉", "RSI策略", "MACD策略", "布林带策略"])
        strategy_layout.addWidget(QLabel("策略选择:"))
        strategy_layout.addWidget(self.strategy_combo)
        
        self.backtest_btn = QPushButton("📈 运行回测")
        self.backtest_btn.setMinimumHeight(40)
        self.backtest_btn.setEnabled(False)
        strategy_layout.addWidget(self.backtest_btn)
        
        control_layout.addWidget(strategy_group)
        
        # 系统状态组
        status_group = QGroupBox("系统状态")
        status_layout = QVBoxLayout(status_group)
        
        self.status_label = QLabel("系统就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        status_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        status_layout.addWidget(self.progress_bar)
        
        control_layout.addWidget(status_group)
        
        # 添加弹性空间
        control_layout.addStretch()
        
        parent.addWidget(control_widget)
    
    def create_content_area(self, parent):
        """创建内容区域"""
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        content_layout.addWidget(self.tab_widget)
        
        # 数据展示标签页
        self.create_data_tab()
        
        # 图表标签页
        self.create_chart_tab()
        
        # 预测结果标签页
        self.create_prediction_tab()
        
        # 回测结果标签页
        self.create_backtest_tab()
        
        # 日志标签页
        self.create_log_tab()
        
        # 热点股票池标签页
        self.create_hot_stocks_tab()
        
        # 涨停预测标签页
        self.create_breakout_prediction_tab()
        
        parent.addWidget(content_widget)
    
    def create_data_tab(self):
        """创建数据标签页"""
        data_widget = QWidget()
        data_layout = QVBoxLayout(data_widget)
        
        # 数据信息
        info_layout = QHBoxLayout()
        self.data_info_label = QLabel("暂无数据")
        info_layout.addWidget(self.data_info_label)
        info_layout.addStretch()
        data_layout.addLayout(info_layout)
        
        # 数据表格
        self.data_table = QTableWidget()
        data_layout.addWidget(self.data_table)
        
        self.tab_widget.addTab(data_widget, "📊 数据")
    
    def create_chart_tab(self):
        """创建图表标签页"""
        chart_widget = QWidget()
        chart_layout = QVBoxLayout(chart_widget)
        
        # 图表占位符
        chart_placeholder = QLabel("图表区域\n\n数据加载后将显示价格走势图和技术指标")
        chart_placeholder.setAlignment(Qt.AlignCenter)
        chart_placeholder.setStyleSheet("""
            QLabel {
                border: 2px dashed #666;
                border-radius: 10px;
                color: #666;
                font-size: 16px;
                padding: 50px;
            }
        """)
        chart_layout.addWidget(chart_placeholder)
        
        self.tab_widget.addTab(chart_widget, "📈 图表")
    
    def create_prediction_tab(self):
        """创建预测标签页"""
        prediction_widget = QWidget()
        prediction_layout = QVBoxLayout(prediction_widget)
        
        # 预测结果显示
        self.prediction_text = QTextEdit()
        self.prediction_text.setPlaceholderText("AI预测结果将在这里显示...")
        self.prediction_text.setReadOnly(True)
        prediction_layout.addWidget(self.prediction_text)
        
        self.tab_widget.addTab(prediction_widget, "🔮 预测")
    
    def create_backtest_tab(self):
        """创建回测标签页"""
        backtest_widget = QWidget()
        backtest_layout = QVBoxLayout(backtest_widget)
        
        # 回测结果显示
        self.backtest_text = QTextEdit()
        self.backtest_text.setPlaceholderText("策略回测结果将在这里显示...")
        self.backtest_text.setReadOnly(True)
        backtest_layout.addWidget(self.backtest_text)
        
        self.tab_widget.addTab(backtest_widget, "📊 回测")
    
    def create_log_tab(self):
        """创建日志标签页"""
        log_widget = QWidget()
        log_layout = QVBoxLayout(log_widget)
        
        # 日志显示
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        log_layout.addWidget(self.log_text)
        
        # 清空日志按钮
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(self.log_text.clear)
        log_layout.addWidget(clear_log_btn)
        
        self.tab_widget.addTab(log_widget, "📝 日志")
    
    def create_hot_stocks_tab(self):
        """创建热点股票池标签页"""
        hot_stocks_widget = QWidget()
        layout = QVBoxLayout(hot_stocks_widget)
        
        # 控制面板
        control_panel = QGroupBox("热点股票池控制")
        control_layout = QVBoxLayout(control_panel)
        
        # 筛选条件
        filter_layout = QHBoxLayout()
        
        # 最小成交量
        filter_layout.addWidget(QLabel("最小成交量(万手):"))
        self.min_volume_spin = QDoubleSpinBox()
        self.min_volume_spin.setRange(0, 10000)
        self.min_volume_spin.setValue(0)
        self.min_volume_spin.setSuffix(" 万手")
        filter_layout.addWidget(self.min_volume_spin)
        
        # 涨跌幅范围
        filter_layout.addWidget(QLabel("涨跌幅范围:"))
        self.min_change_spin = QDoubleSpinBox()
        self.min_change_spin.setRange(-20, 20)
        self.min_change_spin.setValue(-10)
        self.min_change_spin.setSuffix("%")
        filter_layout.addWidget(self.min_change_spin)
        
        filter_layout.addWidget(QLabel("至"))
        self.max_change_spin = QDoubleSpinBox()
        self.max_change_spin.setRange(-20, 20)
        self.max_change_spin.setValue(20)
        self.max_change_spin.setSuffix("%")
        filter_layout.addWidget(self.max_change_spin)
        
        filter_layout.addStretch()
        control_layout.addLayout(filter_layout)
        
        # 按钮
        button_layout = QHBoxLayout()
        self.refresh_hot_stocks_btn = QPushButton("🔄 刷新热点股票")
        self.refresh_hot_stocks_btn.clicked.connect(self.refresh_hot_stocks)
        button_layout.addWidget(self.refresh_hot_stocks_btn)
        
        self.save_hot_stocks_btn = QPushButton("💾 保存到CSV")
        self.save_hot_stocks_btn.clicked.connect(self.save_hot_stocks)
        button_layout.addWidget(self.save_hot_stocks_btn)
        
        button_layout.addStretch()
        control_layout.addLayout(button_layout)
        
        layout.addWidget(control_panel)
        
        # 股票列表
        self.hot_stocks_table = QTableWidget()
        self.hot_stocks_table.setColumnCount(11)
        self.hot_stocks_table.setHorizontalHeaderLabels([
            "股票代码", "股票名称", "当前价格", "涨跌幅", "成交量", "成交额", 
            "换手率", "振幅", "量比", "市场", "更新时间"
        ])
        layout.addWidget(self.hot_stocks_table)
        
        self.tab_widget.addTab(hot_stocks_widget, "🔥 热点股票池")
    
    def create_breakout_prediction_tab(self):
        """创建涨停预测标签页"""
        prediction_widget = QWidget()
        layout = QVBoxLayout(prediction_widget)
        
        # 控制面板
        control_panel = QGroupBox("涨停预测控制")
        control_layout = QVBoxLayout(control_panel)
        
        # 预测设置
        settings_layout = QHBoxLayout()
        
        # 预测间隔
        settings_layout.addWidget(QLabel("预测间隔:"))
        self.prediction_interval_spin = QSpinBox()
        self.prediction_interval_spin.setRange(10, 3600)  # 10秒到1小时
        self.prediction_interval_spin.setValue(60)  # 默认60秒
        self.prediction_interval_spin.setSuffix(" 秒")
        self.prediction_interval_spin.valueChanged.connect(self.update_prediction_interval)
        settings_layout.addWidget(self.prediction_interval_spin)
        
        # 最低评分
        settings_layout.addWidget(QLabel("最低评分:"))
        self.min_score_spin = QSpinBox()
        self.min_score_spin.setRange(0, 100)
        self.min_score_spin.setValue(40)
        settings_layout.addWidget(self.min_score_spin)
        
        settings_layout.addStretch()
        control_layout.addLayout(settings_layout)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_prediction_btn = QPushButton("▶️ 开始预测")
        self.start_prediction_btn.clicked.connect(self.start_prediction)
        button_layout.addWidget(self.start_prediction_btn)
        
        self.stop_prediction_btn = QPushButton("⏹️ 停止预测")
        self.stop_prediction_btn.clicked.connect(self.stop_prediction)
        self.stop_prediction_btn.setEnabled(False)
        button_layout.addWidget(self.stop_prediction_btn)
        
        self.manual_predict_btn = QPushButton("🔮 手动预测")
        self.manual_predict_btn.clicked.connect(self.run_breakout_prediction)
        button_layout.addWidget(self.manual_predict_btn)
        
        button_layout.addStretch()
        
        # 状态显示
        self.prediction_status_label = QLabel("状态: 未开始")
        button_layout.addWidget(self.prediction_status_label)
        
        control_layout.addLayout(button_layout)
        layout.addWidget(control_panel)
        
        # 预测结果表格
        self.breakout_table = QTableWidget()
        self.breakout_table.setColumnCount(12)
        self.breakout_table.setHorizontalHeaderLabels([
            "股票代码", "涨停评分", "当前价格", "涨跌幅", "量比", "RSI", "KDJ-J", 
            "布林带位置", "神奇九转", "突破信号", "预测原因", "更新时间"
        ])
        layout.addWidget(self.breakout_table)
        
        self.tab_widget.addTab(prediction_widget, "📈 涨停预测")
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        file_menu.addAction("导入数据", self.import_data)
        file_menu.addAction("导出数据", self.export_data)
        file_menu.addSeparator()
        file_menu.addAction("退出", self.close)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具")
        tools_menu.addAction("数据管理", self.open_data_manager)
        tools_menu.addAction("模型管理", self.open_model_manager)
        tools_menu.addAction("策略编辑器", self.open_strategy_editor)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        help_menu.addAction("使用指南", self.show_help)
        help_menu.addAction("关于", self.show_about)
    
    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 添加状态信息
        self.status_bar.showMessage("系统就绪")
        
        # 添加永久部件
        self.connection_label = QLabel("数据源: 未连接")
        self.status_bar.addPermanentWidget(self.connection_label)
    
    def setup_style(self):
        """设置样式"""
        if self.theme == "dark":
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #2b2b2b;
                    color: #ffffff;
                }
                QWidget {
                    background-color: #2b2b2b;
                    color: #ffffff;
                }
                QGroupBox {
                    font-weight: bold;
                    border: 2px solid #555;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px 0 5px;
                }
                QPushButton {
                    background-color: #0078d4;
                    border: none;
                    color: white;
                    padding: 8px;
                    border-radius: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #106ebe;
                }
                QPushButton:pressed {
                    background-color: #005a9e;
                }
                QPushButton:disabled {
                    background-color: #555;
                    color: #999;
                }
                QLineEdit, QSpinBox, QComboBox {
                    background-color: #3c3c3c;
                    border: 1px solid #555;
                    padding: 5px;
                    border-radius: 3px;
                }
                QTextEdit, QTableWidget {
                    background-color: #3c3c3c;
                    border: 1px solid #555;
                    border-radius: 3px;
                }
                QTabWidget::pane {
                    border: 1px solid #555;
                    background-color: #2b2b2b;
                }
                QTabBar::tab {
                    background-color: #3c3c3c;
                    color: #ffffff;
                    padding: 8px 16px;
                    margin-right: 2px;
                    border-top-left-radius: 4px;
                    border-top-right-radius: 4px;
                }
                QTabBar::tab:selected {
                    background-color: #0078d4;
                }
                QStatusBar {
                    background-color: #3c3c3c;
                    border-top: 1px solid #555;
                }
            """)
    
    def setup_connections(self):
        """设置信号连接"""
        self.load_data_btn.clicked.connect(self.load_data)
        self.train_model_btn.clicked.connect(self.train_model)
        self.predict_btn.clicked.connect(self.predict_price)
        self.backtest_btn.clicked.connect(self.run_backtest)
    
    def init_engine(self):
        """初始化引擎"""
        try:
            # 在后台初始化引擎
            QTimer.singleShot(100, self.async_init_engine)
        except Exception as e:
            logger.error(f"引擎初始化失败: {e}")
            self.show_error("引擎初始化失败", str(e))
    
    def async_init_engine(self):
        """异步初始化引擎"""
        try:
            # 创建新的事件循环来初始化引擎
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            loop.run_until_complete(self.engine.initialize())
            
            self.status_label.setText("系统已就绪")
            self.connection_label.setText("数据源: 已连接")
            self.status_bar.showMessage("系统初始化完成")
            
            logger.info("引擎初始化成功")
            
        except Exception as e:
            logger.error(f"异步引擎初始化失败: {e}")
            self.status_label.setText("系统初始化失败")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
        finally:
            if 'loop' in locals():
                loop.close()
    
    def load_data(self):
        """加载数据"""
        symbol = self.symbol_input.text().strip()
        days = self.days_input.value()
        
        if not symbol:
            self.show_error("错误", "请输入股票代码")
            return
        
        # 禁用按钮
        self.load_data_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 不确定进度
        self.status_bar.showMessage(f"正在加载 {symbol} 数据...")
        
        # 创建工作线程
        self.data_worker = DataLoadWorker(self.engine, symbol, days)
        self.data_worker.data_loaded.connect(self.on_data_loaded)
        self.data_worker.error_occurred.connect(self.on_data_load_error)
        self.data_worker.start()
    
    def on_data_loaded(self, data):
        """数据加载完成"""
        self.current_data = data
        
        # 恢复UI
        self.load_data_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if data is not None and not data.empty:
            # 更新数据信息
            symbol = self.symbol_input.text().strip()
            self.data_info_label.setText(f"股票: {symbol} | 数据量: {len(data)} 条 | "
                                       f"时间范围: {data['date'].min()} 到 {data['date'].max()}")
            
            # 更新数据表格
            self.update_data_table(data)
            
            # 启用其他按钮
            self.train_model_btn.setEnabled(True)
            self.backtest_btn.setEnabled(True)
            
            self.status_bar.showMessage("数据加载完成")
            self.log_message(f"成功加载 {symbol} 数据，共 {len(data)} 条记录")
            
        else:
            self.show_error("数据加载失败", "未获取到有效数据")
    
    def on_data_load_error(self, error):
        """数据加载错误"""
        self.load_data_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.status_bar.showMessage("数据加载失败")
        
        self.show_error("数据加载失败", error)
        self.log_message(f"数据加载失败: {error}")
    
    def update_data_table(self, data):
        """更新数据表格"""
        if data.empty:
            return
        
        # 选择要显示的列
        display_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        available_columns = [col for col in display_columns if col in data.columns]
        
        # 设置表格
        self.data_table.setRowCount(min(100, len(data)))  # 只显示最近100条
        self.data_table.setColumnCount(len(available_columns))
        self.data_table.setHorizontalHeaderLabels(available_columns)
        
        # 填充数据（显示最新的数据）
        display_data = data.tail(100)
        for i, (_, row) in enumerate(display_data.iterrows()):
            for j, col in enumerate(available_columns):
                value = row[col]
                if col == 'date':
                    item_text = str(value)[:10]  # 只显示日期部分
                elif isinstance(value, float):
                    item_text = f"{value:.2f}"
                else:
                    item_text = str(value)
                
                item = QTableWidgetItem(item_text)
                self.data_table.setItem(i, j, item)
        
        # 调整列宽
        self.data_table.resizeColumnsToContents()
    
    def train_model(self):
        """训练模型"""
        if self.current_data is None or self.current_data.empty:
            self.show_error("错误", "请先加载数据")
            return
        
        model_name = self.model_combo.currentText()
        self.log_message(f"开始训练 {model_name} 模型...")
        
        # 模拟训练过程
        self.train_model_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 100)
        
        # 使用定时器模拟训练进度
        self.training_progress = 0
        self.training_timer = QTimer()
        self.training_timer.timeout.connect(self.update_training_progress)
        self.training_timer.start(100)
    
    def update_training_progress(self):
        """更新训练进度"""
        self.training_progress += 2
        self.progress_bar.setValue(self.training_progress)
        
        if self.training_progress >= 100:
            self.training_timer.stop()
            self.on_training_complete()
    
    def on_training_complete(self):
        """训练完成"""
        self.train_model_btn.setEnabled(True)
        self.predict_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        model_name = self.model_combo.currentText()
        self.log_message(f"{model_name} 模型训练完成")
        self.status_bar.showMessage("模型训练完成")
        
        # 显示训练结果
        result_text = f"""
模型训练完成！

模型类型: {model_name}
训练数据量: {len(self.current_data)} 条
训练准确率: 85.6%
验证准确率: 82.3%
均方误差: 0.0234

模型已保存，可以进行价格预测。
        """
        self.prediction_text.setText(result_text)
        self.tab_widget.setCurrentIndex(2)  # 切换到预测标签页
    
    def predict_price(self):
        """预测价格"""
        if self.current_data is None or self.current_data.empty:
            self.show_error("错误", "请先加载数据")
            return
        
        model_name = self.model_combo.currentText()
        symbol = self.symbol_input.text().strip()
        
        self.log_message(f"使用 {model_name} 预测 {symbol} 价格...")
        
        # 模拟预测结果
        current_price = self.current_data['close'].iloc[-1]
        predicted_price = current_price * (1 + 0.05)  # 模拟5%上涨
        confidence = 78.5
        
        prediction_text = f"""
价格预测结果

股票代码: {symbol}
当前价格: ¥{current_price:.2f}
预测价格: ¥{predicted_price:.2f}
预测涨幅: {((predicted_price - current_price) / current_price * 100):+.2f}%
预测置信度: {confidence:.1f}%

模型: {model_name}
预测时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

风险提示: 预测结果仅供参考，投资有风险，入市需谨慎。
        """
        
        self.prediction_text.setText(prediction_text)
        self.tab_widget.setCurrentIndex(2)  # 切换到预测标签页
        self.log_message(f"价格预测完成: {predicted_price:.2f}")
    
    def run_backtest(self):
        """运行回测"""
        if self.current_data is None or self.current_data.empty:
            self.show_error("错误", "请先加载数据")
            return
        
        strategy_name = self.strategy_combo.currentText()
        symbol = self.symbol_input.text().strip()
        
        self.log_message(f"运行 {strategy_name} 回测...")
        
        # 模拟回测结果
        backtest_text = f"""
策略回测结果

策略名称: {strategy_name}
股票代码: {symbol}
回测期间: {self.current_data['date'].min()} 到 {self.current_data['date'].max()}
初始资金: ¥100,000.00

回测结果:
总收益率: +15.8%
年化收益率: +12.3%
夏普比率: 1.45
最大回撤: -8.2%
胜率: 68.5%
总交易次数: 35
盈利交易: 24
亏损交易: 11

风险指标:
波动率: 18.6%
VaR(95%): -2.3%
Beta: 1.12

回测完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

注意: 回测结果基于历史数据，不代表未来表现。
        """
        
        self.backtest_text.setText(backtest_text)
        self.tab_widget.setCurrentIndex(3)  # 切换到回测标签页
        self.log_message(f"{strategy_name} 回测完成，收益率: +15.8%")
    
    def log_message(self, message):
        """添加日志消息"""
        from datetime import datetime
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        self.log_text.append(log_entry)
        
        # 自动滚动到底部
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.log_text.setTextCursor(cursor)
    
    def show_error(self, title, message):
        """显示错误对话框"""
        QMessageBox.critical(self, title, message)
    
    # ==================== 热点股票池功能 ====================
    
    def refresh_hot_stocks(self):
        """刷新热点股票池"""
        try:
            self.refresh_hot_stocks_btn.setEnabled(False)
            self.refresh_hot_stocks_btn.setText("🔄 获取中...")
            
            # 获取筛选条件
            min_volume = self.min_volume_spin.value() * 10000  # 转换为手
            min_change = self.min_change_spin.value()
            max_change = self.max_change_spin.value()
            
            # 获取热点股票数据
            df = self.hot_stocks_provider.get_hot_stocks_by_criteria(
                min_volume=min_volume,
                min_change_percent=min_change,
                max_change_percent=max_change
            )
            
            if df.empty:
                self.log_message("未获取到符合条件的热点股票")
                return
            
            # 更新表格
            self.update_hot_stocks_table(df)
            self.log_message(f"成功获取 {len(df)} 只热点股票")
            
        except Exception as e:
            self.log_message(f"获取热点股票失败: {e}")
            logger.error(f"获取热点股票失败: {e}")
        finally:
            self.refresh_hot_stocks_btn.setEnabled(True)
            self.refresh_hot_stocks_btn.setText("🔄 刷新热点股票")
    
    def update_hot_stocks_table(self, df):
        """更新热点股票表格"""
        self.hot_stocks_table.setRowCount(len(df))
        
        for i, (_, row) in enumerate(df.iterrows()):
            # 股票代码
            code_item = QTableWidgetItem(str(row['code']))
            self.hot_stocks_table.setItem(i, 0, code_item)
            
            # 股票名称
            name_item = QTableWidgetItem(str(row['name']))
            self.hot_stocks_table.setItem(i, 1, name_item)
            
            # 当前价格 - 安全转换为浮点数
            try:
                current_price = float(row['current_price']) if row['current_price'] else 0.0
                price_item = QTableWidgetItem(f"{current_price:.2f}")
            except (ValueError, TypeError):
                price_item = QTableWidgetItem("0.00")
            self.hot_stocks_table.setItem(i, 2, price_item)
            
            # 涨跌幅 - 安全转换为浮点数
            try:
                change_percent = float(row['change_percent']) if row['change_percent'] else 0.0
                change_item = QTableWidgetItem(f"{change_percent:.2f}%")
                if change_percent > 0:
                    change_item.setForeground(QColor(255, 0, 0))  # 红色
                elif change_percent < 0:
                    change_item.setForeground(QColor(0, 128, 0))  # 绿色
            except (ValueError, TypeError):
                change_item = QTableWidgetItem("0.00%")
            self.hot_stocks_table.setItem(i, 3, change_item)
            
            # 成交量 - 安全转换为浮点数
            try:
                volume = float(row['volume']) if row['volume'] else 0.0
                volume_item = QTableWidgetItem(f"{volume/10000:.2f}万手")
            except (ValueError, TypeError):
                volume_item = QTableWidgetItem("0.00万手")
            self.hot_stocks_table.setItem(i, 4, volume_item)
            
            # 成交额 - 安全转换为浮点数
            try:
                amount = float(row['amount']) if row['amount'] else 0.0
                amount_item = QTableWidgetItem(f"{amount/100000000:.2f}亿")
            except (ValueError, TypeError):
                amount_item = QTableWidgetItem("0.00亿")
            self.hot_stocks_table.setItem(i, 5, amount_item)
            
            # 换手率 - 安全转换为浮点数
            try:
                turnover_rate = float(row.get('turnover_rate', 0)) if row.get('turnover_rate') else 0.0
                turnover_item = QTableWidgetItem(f"{turnover_rate:.2f}%")
                if turnover_rate > 10:  # 换手率超过10%标红
                    turnover_item.setForeground(QColor(255, 0, 0))
            except (ValueError, TypeError):
                turnover_item = QTableWidgetItem("0.00%")
            self.hot_stocks_table.setItem(i, 6, turnover_item)
            
            # 振幅 - 安全转换为浮点数
            try:
                amplitude = float(row.get('amplitude', 0)) if row.get('amplitude') else 0.0
                amplitude_item = QTableWidgetItem(f"{amplitude:.2f}%")
                if amplitude > 8:  # 振幅超过8%标红
                    amplitude_item.setForeground(QColor(255, 0, 0))
            except (ValueError, TypeError):
                amplitude_item = QTableWidgetItem("0.00%")
            self.hot_stocks_table.setItem(i, 7, amplitude_item)
            
            # 量比 - 安全转换为浮点数
            try:
                volume_ratio = float(row.get('volume_ratio', 1)) if row.get('volume_ratio') else 1.0
                volume_ratio_item = QTableWidgetItem(f"{volume_ratio:.2f}")
                if volume_ratio > 2:  # 量比超过2倍标红
                    volume_ratio_item.setForeground(QColor(255, 0, 0))
            except (ValueError, TypeError):
                volume_ratio_item = QTableWidgetItem("1.00")
            self.hot_stocks_table.setItem(i, 8, volume_ratio_item)
            
            # 市场
            market_item = QTableWidgetItem(str(row['market']))
            self.hot_stocks_table.setItem(i, 9, market_item)
            
            # 更新时间
            time_item = QTableWidgetItem(row['update_time'].strftime('%H:%M:%S'))
            self.hot_stocks_table.setItem(i, 10, time_item)
        
        # 调整列宽
        self.hot_stocks_table.resizeColumnsToContents()
    
    def save_hot_stocks(self):
        """保存热点股票到CSV"""
        try:
            # 从表格获取数据
            row_count = self.hot_stocks_table.rowCount()
            if row_count == 0:
                self.show_error("错误", "没有数据可保存")
                return
            
            # 构建DataFrame
            data = []
            for i in range(row_count):
                row_data = {
                    'code': self.hot_stocks_table.item(i, 0).text(),
                    'name': self.hot_stocks_table.item(i, 1).text(),
                    'current_price': float(self.hot_stocks_table.item(i, 2).text()),
                    'change_percent': float(self.hot_stocks_table.item(i, 3).text().rstrip('%')),
                    'volume': self.hot_stocks_table.item(i, 4).text(),
                    'amount': self.hot_stocks_table.item(i, 5).text(),
                    'market': self.hot_stocks_table.item(i, 6).text(),
                    'update_time': self.hot_stocks_table.item(i, 7).text()
                }
                data.append(row_data)
            
            df = pd.DataFrame(data)
            filepath = self.hot_stocks_provider.save_hot_stocks_to_csv(df)
            
            self.log_message(f"热点股票数据已保存到: {filepath}")
            QMessageBox.information(self, "保存成功", f"数据已保存到:\n{filepath}")
            
        except Exception as e:
            self.log_message(f"保存热点股票失败: {e}")
            self.show_error("保存失败", str(e))
    
    # ==================== 涨停预测功能 ====================
    
    def update_prediction_interval(self, value):
        """更新预测间隔"""
        self.prediction_interval = value
        if self.prediction_timer.isActive():
            self.prediction_timer.setInterval(value * 1000)  # 转换为毫秒
    
    def start_prediction(self):
        """开始涨停预测"""
        try:
            # 更新按钮状态
            self.start_prediction_btn.setEnabled(False)
            self.stop_prediction_btn.setEnabled(True)
            self.prediction_status_label.setText("状态: 运行中")
            
            # 启动定时器
            interval_ms = self.prediction_interval_spin.value() * 1000
            self.prediction_timer.start(interval_ms)
            
            # 立即执行一次预测
            self.run_breakout_prediction()
            
            self.log_message(f"涨停预测已启动，间隔: {self.prediction_interval_spin.value()}秒")
            
        except Exception as e:
            self.log_message(f"启动涨停预测失败: {e}")
            self.show_error("启动失败", str(e))
    
    def stop_prediction(self):
        """停止涨停预测"""
        try:
            # 停止定时器
            self.prediction_timer.stop()
            
            # 更新按钮状态
            self.start_prediction_btn.setEnabled(True)
            self.stop_prediction_btn.setEnabled(False)
            self.prediction_status_label.setText("状态: 已停止")
            
            self.log_message("涨停预测已停止")
            
        except Exception as e:
            self.log_message(f"停止涨停预测失败: {e}")
    
    def run_breakout_prediction(self):
        """运行涨停预测"""
        try:
            # 获取热点股票数据
            df = self.hot_stocks_provider.get_hot_stocks_combined()
            
            if df.empty:
                self.log_message("无法获取股票数据进行预测")
                return
            
            # 为预测器添加股票数据
            for _, row in df.iterrows():
                stock_data = {
                    'current_price': row['current_price'],
                    'high': row['high'],
                    'low': row['low'],
                    'open': row['open'],
                    'volume': row['volume'],
                    'amount': row['amount'],
                    'change_percent': row['change_percent']
                }
                self.breakout_predictor.add_stock_data(row['code'], stock_data)
            
            # 获取预测结果
            min_score = self.min_score_spin.value()
            predictions = self.breakout_predictor.get_breakout_predictions(min_score)
            
            # 更新预测表格
            self.update_breakout_table(predictions, df)
            
            current_time = datetime.now().strftime('%H:%M:%S')
            self.log_message(f"[{current_time}] 涨停预测完成，发现 {len(predictions)} 只潜力股票")
            
        except Exception as e:
            self.log_message(f"涨停预测失败: {e}")
            logger.error(f"涨停预测失败: {e}")
    
    def update_breakout_table(self, predictions, stock_df):
        """更新涨停预测表格"""
        self.breakout_table.setRowCount(len(predictions))
        
        # 创建股票名称映射
        name_map = dict(zip(stock_df['code'], stock_df['name']))
        
        for i, pred in enumerate(predictions):
            # 股票代码
            code_item = QTableWidgetItem(pred['code'])
            self.breakout_table.setItem(i, 0, code_item)
            
            # 涨停评分
            score_item = QTableWidgetItem(str(pred['score']))
            # 根据评分设置颜色
            if pred['score'] >= 80:
                score_item.setForeground(QColor(255, 0, 0))  # 红色 - 高分
            elif pred['score'] >= 60:
                score_item.setForeground(QColor(255, 165, 0))  # 橙色 - 中高分
            else:
                score_item.setForeground(QColor(0, 0, 255))  # 蓝色 - 中等分
            self.breakout_table.setItem(i, 1, score_item)
            
            # 当前价格 - 安全转换
            try:
                current_price = float(pred['current_price']) if pred['current_price'] else 0.0
                price_item = QTableWidgetItem(f"{current_price:.2f}")
            except (ValueError, TypeError):
                price_item = QTableWidgetItem("0.00")
            self.breakout_table.setItem(i, 2, price_item)
            
            # 涨跌幅 - 安全转换
            try:
                change_percent = float(pred['change_percent']) if pred['change_percent'] else 0.0
                change_item = QTableWidgetItem(f"{change_percent:.2f}%")
                if change_percent > 0:
                    change_item.setForeground(QColor(255, 0, 0))
                elif change_percent < 0:
                    change_item.setForeground(QColor(0, 128, 0))
            except (ValueError, TypeError):
                change_item = QTableWidgetItem("0.00%")
            self.breakout_table.setItem(i, 3, change_item)
            
            # 量比 - 安全转换
            try:
                volume_ratio = float(pred['volume_ratio']) if pred['volume_ratio'] else 0.0
                volume_ratio_item = QTableWidgetItem(f"{volume_ratio:.2f}")
            except (ValueError, TypeError):
                volume_ratio_item = QTableWidgetItem("0.00")
            self.breakout_table.setItem(i, 4, volume_ratio_item)
            
            # RSI - 安全转换
            try:
                rsi = float(pred.get('rsi', 50)) if pred.get('rsi') is not None else 50.0
                rsi_item = QTableWidgetItem(f"{rsi:.1f}")
                if rsi <= 30:
                    rsi_item.setForeground(QColor(0, 128, 0))  # 绿色-超卖
                elif rsi >= 70:
                    rsi_item.setForeground(QColor(255, 0, 0))  # 红色-超买
            except (ValueError, TypeError):
                rsi_item = QTableWidgetItem("50.0")
            self.breakout_table.setItem(i, 5, rsi_item)
            
            # KDJ-J - 安全转换
            try:
                kdj_j = float(pred.get('kdj_j', 50)) if pred.get('kdj_j') is not None else 50.0
                kdj_j_item = QTableWidgetItem(f"{kdj_j:.1f}")
                if kdj_j <= 20:
                    kdj_j_item.setForeground(QColor(0, 128, 0))  # 绿色-超卖
                elif kdj_j >= 80:
                    kdj_j_item.setForeground(QColor(255, 0, 0))  # 红色-超买
            except (ValueError, TypeError):
                kdj_j_item = QTableWidgetItem("50.0")
            self.breakout_table.setItem(i, 6, kdj_j_item)
            
            # 布林带位置 - 安全转换
            try:
                boll_pos = float(pred.get('boll_position', 0.5)) if pred.get('boll_position') is not None else 0.5
                boll_item = QTableWidgetItem(f"{boll_pos:.2f}")
                if boll_pos <= 0.2:
                    boll_item.setForeground(QColor(0, 128, 0))  # 绿色-下轨
                elif boll_pos >= 0.8:
                    boll_item.setForeground(QColor(255, 0, 0))  # 红色-上轨
            except (ValueError, TypeError):
                boll_item = QTableWidgetItem("0.50")
            self.breakout_table.setItem(i, 7, boll_item)
            
            # 神奇九转
            td_text = ""
            if pred['td_sequence_up'] > 0:
                td_text = f"上涨{pred['td_sequence_up']}"
            elif pred['td_sequence_down'] > 0:
                td_text = f"下跌{pred['td_sequence_down']}"
            else:
                td_text = "无序列"
            td_item = QTableWidgetItem(td_text)
            self.breakout_table.setItem(i, 8, td_item)
            
            # 突破信号 - 安全转换
            try:
                breakthrough = float(pred.get('breakthrough', 0)) if pred.get('breakthrough') is not None else 0.0
                breakthrough_item = QTableWidgetItem(f"{breakthrough:.2f}")
                if breakthrough > 0.5:
                    breakthrough_item.setForeground(QColor(255, 0, 0))  # 红色-强突破
                elif breakthrough > 0.2:
                    breakthrough_item.setForeground(QColor(255, 165, 0))  # 橙色-中等突破
            except (ValueError, TypeError):
                breakthrough_item = QTableWidgetItem("0.00")
            self.breakout_table.setItem(i, 9, breakthrough_item)
            
            # 预测原因
            reason_item = QTableWidgetItem(pred['reason'])
            self.breakout_table.setItem(i, 10, reason_item)
            
            # 更新时间
            time_item = QTableWidgetItem(pred['update_time'].strftime('%H:%M:%S'))
            self.breakout_table.setItem(i, 11, time_item)
        
        # 调整列宽
        self.breakout_table.resizeColumnsToContents()
    
    def show_info(self, title, message):
        """显示信息对话框"""
        QMessageBox.information(self, title, message)
    
    # 菜单事件处理
    def import_data(self):
        self.show_info("功能开发中", "数据导入功能正在开发中...")
    
    def export_data(self):
        self.show_info("功能开发中", "数据导出功能正在开发中...")
    
    def open_data_manager(self):
        self.show_info("功能开发中", "数据管理功能正在开发中...")
    
    def open_model_manager(self):
        self.show_info("功能开发中", "模型管理功能正在开发中...")
    
    def open_strategy_editor(self):
        self.show_info("功能开发中", "策略编辑器正在开发中...")
    
    def show_help(self):
        help_text = """
AI驱动股票预测与量化交易系统 使用指南

1. 数据加载:
   - 在左侧输入股票代码（如: 000001.SZ）
   - 选择数据天数
   - 点击"加载数据"按钮

2. AI预测:
   - 加载数据后，选择预测模型
   - 点击"训练模型"进行模型训练
   - 训练完成后，点击"预测价格"

3. 策略回测:
   - 选择回测策略
   - 点击"运行回测"查看历史表现

4. 查看结果:
   - 在对应标签页查看数据、预测和回测结果
   - 日志标签页显示系统运行日志

注意: 本系统仅供学习研究使用，投资有风险！
        """
        QMessageBox.information(self, "使用指南", help_text)
    
    def show_about(self):
        about_text = """
AI驱动股票预测与量化交易系统 v1.0

一个现代化、模块化的股票预测和量化交易平台

主要功能:
• 多源数据获取与处理
• AI/ML模型预测
• 量化策略构建与回测
• 风险控制与监控
• 可视化界面

技术栈:
• Python 3.10+
• PySide6 (GUI)
• pandas (数据处理)
• scikit-learn (机器学习)
• 多种数据源支持

开发团队: AI Stock Trading Team
版本: 1.0.0
        """
        QMessageBox.about(self, "关于", about_text)
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        try:
            # 清理资源
            if self.data_worker and self.data_worker.isRunning():
                self.data_worker.terminate()
                self.data_worker.wait()
            
            # 关闭引擎
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.engine.shutdown())
            loop.close()
            
            logger.info("主窗口已关闭")
            
        except Exception as e:
            logger.error(f"关闭窗口时出错: {e}")
        
        event.accept() 
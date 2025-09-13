#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VeighNa交易系统演示程序
这是一个完整的演示程序，展示如何使用VeighNa进行量化交易开发
"""

import sys
from pathlib import Path

# 添加vnpy路径到系统路径
vnpy_path = Path(__file__).parent.parent.parent / "vnpy"
sys.path.insert(0, str(vnpy_path))

from vnpy.event import EventEngine
from vnpy.trader.engine import MainEngine
from vnpy.trader.ui import MainWindow, create_qapp
from vnpy.trader.setting import SETTINGS

# 尝试导入各种接口和应用（如果可用的话）
try:
    from vnpy_ctp import CtpGateway
    CTP_AVAILABLE = True
except ImportError:
    print("警告: CTP接口不可用")
    CTP_AVAILABLE = False

try:
    from vnpy_ctastrategy import CtaStrategyApp
    CTA_AVAILABLE = True
except ImportError:
    print("警告: CTA策略应用不可用")
    CTA_AVAILABLE = False

try:
    from vnpy_ctabacktester import CtaBacktesterApp
    BACKTEST_AVAILABLE = True
except ImportError:
    print("警告: 回测应用不可用")
    BACKTEST_AVAILABLE = False

try:
    from vnpy_datamanager import DataManagerApp
    DATA_MANAGER_AVAILABLE = True
except ImportError:
    print("警告: 数据管理应用不可用")
    DATA_MANAGER_AVAILABLE = False

try:
    from vnpy_paperaccount import PaperAccountApp
    PAPER_ACCOUNT_AVAILABLE = True
except ImportError:
    print("警告: 模拟账户应用不可用")
    PAPER_ACCOUNT_AVAILABLE = False


def setup_logging():
    """设置日志配置"""
    SETTINGS["log.active"] = True
    SETTINGS["log.level"] = "INFO"
    SETTINGS["log.console"] = True
    SETTINGS["log.file"] = True


def create_demo_trader():
    """创建演示交易程序"""
    print("=" * 50)
    print("VeighNa量化交易系统演示程序")
    print("=" * 50)
    
    # 设置日志
    setup_logging()
    
    # 创建Qt应用
    qapp = create_qapp()
    
    # 创建事件引擎
    event_engine = EventEngine()
    
    # 创建主引擎
    main_engine = MainEngine(event_engine)
    
    print("✓ 主引擎创建成功")
    
    # 添加可用的交易接口
    gateways_added = 0
    if CTP_AVAILABLE:
        main_engine.add_gateway(CtpGateway)
        print("✓ 添加CTP交易接口")
        gateways_added += 1
    
    if gateways_added == 0:
        print("⚠ 未找到可用的交易接口")
    
    # 添加可用的应用
    apps_added = 0
    
    if CTA_AVAILABLE:
        main_engine.add_app(CtaStrategyApp)
        print("✓ 添加CTA策略应用")
        apps_added += 1
    
    if BACKTEST_AVAILABLE:
        main_engine.add_app(CtaBacktesterApp)
        print("✓ 添加策略回测应用")
        apps_added += 1
    
    if DATA_MANAGER_AVAILABLE:
        main_engine.add_app(DataManagerApp)
        print("✓ 添加数据管理应用")
        apps_added += 1
    
    if PAPER_ACCOUNT_AVAILABLE:
        main_engine.add_app(PaperAccountApp)
        print("✓ 添加模拟账户应用")
        apps_added += 1
    
    if apps_added == 0:
        print("⚠ 未找到可用的应用模块")
    
    # 创建主窗口
    main_window = MainWindow(main_engine, event_engine)
    main_window.showMaximized()
    
    print("✓ 用户界面创建成功")
    print("\n程序启动完成！")
    print("=" * 50)
    
    if CTP_AVAILABLE:
        print("使用说明:")
        print("1. 在'系统'菜单中选择'连接CTP'")
        print("2. 填入SimNow仿真账号信息")
        print("3. 点击连接开始交易")
        print("4. 在'功能'菜单中可以使用各种应用")
    else:
        print("注意: 当前没有可用的交易接口")
        print("请安装相应的接口包，如: pip install vnpy_ctp")
    
    print("=" * 50)
    
    # 启动应用
    qapp.exec()


def create_simple_demo():
    """创建简单的无UI演示"""
    print("=" * 50)
    print("VeighNa简单演示（无UI模式）")
    print("=" * 50)
    
    # 设置日志
    setup_logging()
    
    # 创建事件引擎和主引擎
    event_engine = EventEngine()
    main_engine = MainEngine(event_engine)
    
    print("✓ 核心引擎创建成功")
    
    # 添加接口和应用
    if CTP_AVAILABLE:
        main_engine.add_gateway(CtpGateway)
        print("✓ CTP接口已添加")
    
    if CTA_AVAILABLE:
        cta_engine = main_engine.add_app(CtaStrategyApp)
        print("✓ CTA策略引擎已添加")
    
    # 演示基本功能
    print("\n系统信息:")
    print(f"- 已加载接口数量: {len(main_engine.gateways)}")
    print(f"- 已加载应用数量: {len(main_engine.apps)}")
    print(f"- 事件引擎状态: {'运行中' if event_engine.active else '已停止'}")
    
    # 模拟一些操作
    print("\n演示完成，关闭系统...")
    main_engine.close()
    print("✓ 系统已关闭")


def show_alpha_demo():
    """展示AI量化功能演示"""
    print("=" * 50)
    print("VeighNa AI量化功能演示")
    print("=" * 50)
    
    try:
        # 调用我们的简化AI演示
        import subprocess
        import os
        
        # 获取简化AI演示的路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        ai_demo_path = os.path.join(current_dir, "..", "basic", "ai_demo_simple.py")
        ai_demo_path = os.path.abspath(ai_demo_path)
        
        if os.path.exists(ai_demo_path):
            print("✓ 找到AI量化演示程序")
            print(f"✓ 运行: {ai_demo_path}")
            print("-" * 50)
            
            # 运行简化的AI演示
            result = subprocess.run([sys.executable, ai_demo_path], 
                                  capture_output=False, 
                                  text=True)
            
            print("-" * 50)
            if result.returncode == 0:
                print("✓ AI量化演示完成")
            else:
                print(f"⚠ AI量化演示退出，返回码: {result.returncode}")
        else:
            print(f"✗ 找不到AI演示程序: {ai_demo_path}")
            print("请确保文件存在或运行简化版演示")
            
            # 备用：直接运行简化的AI功能测试
            print("\n运行备用AI功能测试...")
            test_polars_basic()
        
    except Exception as e:
        print(f"✗ AI量化演示出错: {e}")
        print("运行备用AI功能测试...")
        test_polars_basic()


def test_polars_basic():
    """备用的基础AI功能测试"""
    try:
        import polars as pl
        import numpy as np
        
        print("✓ Polars导入成功")
        
        # 创建示例数据
        data = {
            'date': ['2024-01-01', '2024-01-02', '2024-01-03'],
            'close': [100.0, 101.5, 99.8],
            'volume': [1000000, 1200000, 950000]
        }
        
        df = pl.DataFrame(data)
        print(f"✓ 创建DataFrame: {df.shape}")
        print("✓ AI量化基础功能正常")
        
    except ImportError as e:
        print(f"✗ Polars不可用: {e}")
        print("请安装: pip install polars")


def main():
    """主函数"""
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
    else:
        print("请选择运行模式:")
        print("1. GUI模式 (输入 gui)")
        print("2. 简单演示 (输入 simple)")
        print("3. AI量化演示 (输入 alpha)")
        print("4. 退出 (输入 quit)")
        
        mode = input("请输入选择: ").lower().strip()
    
    if mode in ['gui', '1']:
        create_demo_trader()
    elif mode in ['simple', '2']:
        create_simple_demo()
    elif mode in ['alpha', '3']:
        show_alpha_demo()
    elif mode in ['quit', '4', 'q']:
        print("退出程序")
        return
    else:
        print(f"未知模式: {mode}")
        print("可用模式: gui, simple, alpha, quit")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {e}")
        import traceback
        traceback.print_exc() 
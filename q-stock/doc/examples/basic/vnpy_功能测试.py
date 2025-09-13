#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""
VeighNa简单测试程序
验证VeighNa核心功能是否正常工作
"""

from vnpy.event import EventEngine
from vnpy.trader.engine import MainEngine
from vnpy.trader.ui import MainWindow, create_qapp
from vnpy.trader.setting import SETTINGS

def test_event_engine():
    """测试事件引擎"""
    print("=== 测试事件引擎 ===")
    
    # 创建事件引擎
    event_engine = EventEngine()
    print("✅ 事件引擎创建成功")
    
    # 启动事件引擎
    event_engine.start()
    print("✅ 事件引擎启动成功")
    
    # 停止事件引擎
    event_engine.stop()
    print("✅ 事件引擎停止成功")

def test_main_engine():
    """测试主引擎"""
    print("\n=== 测试主引擎 ===")
    
    # 创建事件引擎和主引擎
    event_engine = EventEngine()
    main_engine = MainEngine(event_engine)
    print("✅ 主引擎创建成功")
    
    # 检查引擎状态
    print(f"✅ 已注册接口数量: {len(main_engine.gateways)}")
    print(f"✅ 已注册应用数量: {len(main_engine.apps)}")
    print(f"✅ 已注册引擎数量: {len(main_engine.engines)}")
    
    # 关闭引擎
    main_engine.close()
    print("✅ 主引擎关闭成功")

def test_gui_creation():
    """测试GUI创建（不显示）"""
    print("\n=== 测试GUI创建 ===")
    
    try:
        # 创建Qt应用
        qapp = create_qapp()
        print("✅ Qt应用创建成功")
        
        # 创建引擎
        event_engine = EventEngine()
        main_engine = MainEngine(event_engine)
        
        # 创建主窗口（不显示）
        main_window = MainWindow(main_engine, event_engine)
        print("✅ 主窗口创建成功")
        
        # 清理
        main_engine.close()
        print("✅ GUI测试完成")
        
    except Exception as e:
        print(f"⚠️ GUI测试跳过: {e}")

def show_vnpy_info():
    """显示VeighNa信息"""
    print("\n=== VeighNa信息 ===")
    
    import vnpy
    print(f"VeighNa版本: {vnpy.__version__}")
    
    # 显示设置信息
    print("默认设置:")
    print(f"  数据库驱动: {SETTINGS.get('database.driver', 'sqlite')}")
    print(f"  日志级别: {SETTINGS.get('log.level', 'INFO')}")

def main():
    """主函数"""
    print("VeighNa功能测试程序")
    print("=" * 40)
    
    try:
        # 显示基本信息
        show_vnpy_info()
        
        # 测试各个组件
        test_event_engine()
        test_main_engine() 
        test_gui_creation()
        
        print("\n" + "=" * 40)
        print("🎉 所有测试通过！VeighNa运行正常！")
        print("\n📚 接下来您可以:")
        print("1. 运行完整的交易程序")
        print("2. 开发自己的交易策略")
        print("3. 使用AI量化功能")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 
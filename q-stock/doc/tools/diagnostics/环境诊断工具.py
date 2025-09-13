#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VeighNa导入问题修复演示程序
解决Python版本兼容性和导入路径问题
"""

import sys
import os
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    version = sys.version_info
    print(f"当前Python版本: {version.major}.{version.minor}.{version.micro}")
    
    if version.major == 3 and version.minor >= 10:
        print("✅ Python版本符合VeighNa要求 (3.10+)")
        return True
    else:
        print("⚠️ Python版本过低，VeighNa需要Python 3.10+")
        return False

def check_vnpy_installation():
    """检查VeighNa安装情况"""
    try:
        import vnpy
        print(f"✅ VeighNa已安装，版本: {vnpy.__version__}")
        return True
    except ImportError:
        print("❌ VeighNa未安装")
        return False

def try_import_vnpy():
    """尝试导入VeighNa核心模块"""
    print("\n=== 尝试导入VeighNa核心模块 ===")
    
    modules_to_test = [
        ("vnpy", "VeighNa核心包"),
        ("vnpy.event", "事件引擎"),
        ("vnpy.trader.engine", "交易引擎"),
        ("vnpy.trader.constant", "交易常量"),
        ("vnpy.trader.object", "交易对象"),
    ]
    
    success_count = 0
    
    for module_name, description in modules_to_test:
        try:
            __import__(module_name)
            print(f"✅ {module_name:<25} - {description}")
            success_count += 1
        except ImportError as e:
            print(f"❌ {module_name:<25} - {description} (错误: {e})")
        except Exception as e:
            print(f"⚠️ {module_name:<25} - {description} (其他错误: {e})")
    
    print(f"\n导入成功率: {success_count}/{len(modules_to_test)}")
    return success_count == len(modules_to_test)

def create_simple_example():
    """创建简单的VeighNa示例"""
    print("\n=== 创建简单VeighNa示例 ===")
    
    try:
        # 尝试创建事件引擎
        from vnpy.event import EventEngine, Event
        
        print("创建事件引擎...")
        event_engine = EventEngine()
        
        # 定义事件处理函数
        def on_test_event(event: Event):
            print(f"收到事件: {event.type}, 数据: {event.data}")
        
        # 注册事件监听
        event_engine.register("test", on_test_event)
        
        # 启动事件引擎
        event_engine.start()
        
        # 发送测试事件
        test_event = Event("test", {"message": "Hello VeighNa!"})
        event_engine.put(test_event)
        
        import time
        time.sleep(0.1)  # 等待事件处理
        
        # 停止事件引擎
        event_engine.stop()
        
        print("✅ 事件引擎测试成功！")
        return True
        
    except Exception as e:
        print(f"❌ 事件引擎测试失败: {e}")
        return False

def show_installation_guide():
    """显示安装指南"""
    print("\n" + "="*60)
    print("VeighNa安装指南")
    print("="*60)
    
    print("\n🔧 解决方案:")
    
    print("\n1. 升级Python版本 (推荐)")
    print("   - 安装Python 3.10+")
    print("   - 使用pyenv或conda管理Python版本")
    print("   - 命令: brew install python@3.11")
    
    print("\n2. 使用conda环境")
    print("   conda create -n vnpy python=3.11")
    print("   conda activate vnpy")
    print("   pip install vnpy")
    
    print("\n3. 使用pyenv")
    print("   pyenv install 3.11.0")
    print("   pyenv virtualenv 3.11.0 vnpy")
    print("   pyenv activate vnpy")
    print("   pip install vnpy")
    
    print("\n4. 直接安装VeighNa")
    print("   pip install vnpy")
    print("   pip install vnpy[alpha]  # 包含AI功能")

def show_alternative_solutions():
    """显示替代解决方案"""
    print("\n" + "="*60)
    print("替代解决方案")
    print("="*60)
    
    print("\n💡 如果无法升级Python版本，可以考虑:")
    
    print("\n1. 使用Docker")
    print("   docker run -it python:3.11")
    print("   pip install vnpy")
    
    print("\n2. 使用在线环境")
    print("   - Google Colab")
    print("   - Jupyter Notebook在线版")
    print("   - Repl.it")
    
    print("\n3. 使用其他量化框架")
    print("   - backtrader (支持Python 3.6+)")
    print("   - zipline (支持Python 3.6+)")
    print("   - pyalgotrade")

def main():
    """主函数"""
    print("VeighNa导入问题诊断和修复工具")
    print("="*50)
    
    # 检查Python版本
    python_ok = check_python_version()
    
    # 检查VeighNa安装
    vnpy_installed = check_vnpy_installation()
    
    if vnpy_installed:
        # 尝试导入模块
        import_ok = try_import_vnpy()
        
        if import_ok:
            # 创建简单示例
            example_ok = create_simple_example()
            
            if example_ok:
                print("\n🎉 恭喜！VeighNa运行正常！")
                print("\n📚 接下来可以:")
                print("   1. 阅读VeighNa项目介绍.md")
                print("   2. 运行快速开始指南中的示例")
                print("   3. 探索examples目录中的示例代码")
            else:
                print("\n⚠️ VeighNa导入成功，但运行时出现问题")
        else:
            print("\n❌ VeighNa导入失败")
    
    if not python_ok or not vnpy_installed or not import_ok:
        show_installation_guide()
        show_alternative_solutions()
    
    print("\n" + "="*50)
    print("诊断完成")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"\n程序运行出错: {e}")
        import traceback
        traceback.print_exc() 
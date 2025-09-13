#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""
VeighNa项目快速启动脚本
提供友好的菜单界面，帮助用户快速选择要运行的程序
"""

import os
import sys
import subprocess
from pathlib import Path

def show_banner():
    """显示欢迎横幅"""
    print("=" * 60)
    print("🚀 VeighNa量化交易系统 - 快速启动")
    print("=" * 60)
    print("欢迎使用VeighNa项目文档和示例集合！")
    print("本工具将帮助您快速选择和运行相应的程序。")
    print()

def show_menu():
    """显示主菜单"""
    menu_items = [
        ("🩺 环境诊断", "检查Python环境和VeighNa安装状态", "tools/diagnostics/环境诊断工具.py"),
        ("🔰 功能测试", "测试VeighNa核心功能是否正常", "examples/basic/vnpy_功能测试.py"),
        ("🤖 AI量化演示", "演示AI量化功能（Polars、ML、DL）", "examples/basic/ai_demo_simple.py"),
        ("📊 项目分析", "分析VeighNa项目结构和特性", "examples/basic/项目结构分析.py"),
        ("🚀 交易演示", "运行完整的交易系统演示", "examples/advanced/完整交易演示.py"),
        ("📈 AI股票系统", "启动AI驱动股票预测与量化交易系统", "run_ai_trading_system.py"),
        ("📚 查看文档", "浏览项目文档和说明", None),
        ("❓ 帮助信息", "显示使用帮助和常见问题", None),
        ("🚪 退出程序", "退出快速启动工具", None),
    ]
    
    print("请选择要执行的操作：")
    print()
    
    for i, (title, desc, _) in enumerate(menu_items, 1):
        print(f"{i}. {title}")
        print(f"   {desc}")
        print()
    
    return menu_items

def run_script(script_path):
    """运行指定的脚本"""
    if not os.path.exists(script_path):
        print(f"❌ 文件不存在: {script_path}")
        return False
    
    print(f"🚀 正在运行: {script_path}")
    print("-" * 40)
    
    try:
        # 使用python3.11运行脚本
        result = subprocess.run([
            sys.executable if sys.executable.endswith('python3.11') else 'python3.11',
            script_path
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
        
        print("-" * 40)
        if result.returncode == 0:
            print("✅ 程序运行完成")
        else:
            print(f"⚠️ 程序退出，返回码: {result.returncode}")
        
        return True
        
    except FileNotFoundError:
        print("❌ 找不到python3.11，请确保已正确安装")
        print("💡 解决方案: brew install python@3.11")
        return False
    except Exception as e:
        print(f"❌ 运行出错: {e}")
        return False

def show_docs_menu():
    """显示文档菜单"""
    print("\n📚 项目文档")
    print("-" * 30)
    
    docs = [
        ("快速开始指南", "docs/guides/01-快速开始指南.md"),
        ("运行效果展示", "docs/guides/02-运行效果展示.md"),
        ("项目介绍", "docs/references/01-项目介绍.md"),
        ("项目分析报告", "docs/analysis/项目分析报告.md"),
        ("文档索引", "docs/文档索引.md"),
    ]
    
    for i, (title, path) in enumerate(docs, 1):
        status = "✅" if os.path.exists(path) else "❌"
        print(f"{i}. {status} {title}")
        print(f"   路径: {path}")
    
    print("\n💡 提示: 使用文本编辑器或Markdown查看器打开这些文件")

def show_help():
    """显示帮助信息"""
    print("\n❓ 使用帮助")
    print("-" * 30)
    
    help_info = [
        ("🔧 环境要求", [
            "Python 3.11+ (推荐)",
            "VeighNa 4.1.0+",
            "macOS/Linux/Windows 64位系统"
        ]),
        ("📋 使用流程", [
            "1. 首先运行环境诊断检查环境",
            "2. 运行功能测试验证安装",
            "3. 查看项目分析了解架构",
            "4. 运行交易演示体验功能"
        ]),
        ("🆘 常见问题", [
            "导入错误: 使用python3.11而不是python3",
            "模块缺失: pip install vnpy",
            "版本问题: 升级到Python 3.11+",
            "GUI问题: 安装PySide6依赖"
        ]),
        ("🔗 相关资源", [
            "VeighNa官网: https://www.vnpy.com",
            "官方文档: https://www.vnpy.com/docs",
            "GitHub: https://github.com/vnpy/vnpy",
            "社区论坛: https://www.vnpy.com/forum"
        ])
    ]
    
    for title, items in help_info:
        print(f"\n{title}:")
        for item in items:
            print(f"  • {item}")

def check_environment():
    """检查基本环境"""
    print("🔍 检查运行环境...")
    
    # 检查Python版本
    version = sys.version_info
    if version.major == 3 and version.minor >= 11:
        print(f"✅ Python版本: {version.major}.{version.minor}.{version.micro}")
    else:
        print(f"⚠️ Python版本: {version.major}.{version.minor}.{version.micro} (建议3.11+)")
    
    # 检查关键文件
    key_files = [
        "tools/diagnostics/环境诊断工具.py",
        "examples/basic/vnpy_功能测试.py",
        "examples/basic/ai_demo_simple.py",
        "examples/advanced/完整交易演示.py",
        "run_ai_trading_system.py"
    ]
    
    missing_files = []
    for file in key_files:
        if os.path.exists(file):
            print(f"✅ {file}")
        else:
            print(f"❌ {file}")
            missing_files.append(file)
    
    if missing_files:
        print(f"\n⚠️ 发现 {len(missing_files)} 个文件缺失")
        print("请确保在正确的目录中运行此脚本")
        return False
    
    print("✅ 环境检查通过")
    return True

def main():
    """主函数"""
    show_banner()
    
    # 检查环境
    if not check_environment():
        print("\n❌ 环境检查失败，程序退出")
        return
    
    while True:
        print("\n" + "=" * 60)
        menu_items = show_menu()
        
        try:
            choice = input("请输入选项编号 (1-9): ").strip()
            
            if not choice.isdigit():
                print("❌ 请输入有效的数字")
                continue
            
            choice_num = int(choice)
            
            if choice_num < 1 or choice_num > len(menu_items):
                print("❌ 选项超出范围")
                continue
            
            title, desc, script_path = menu_items[choice_num - 1]
            
            print(f"\n您选择了: {title}")
            print(f"描述: {desc}")
            
            if choice_num == 1:  # 环境诊断
                run_script(script_path)
            elif choice_num == 2:  # 功能测试
                run_script(script_path)
            elif choice_num == 3:  # AI量化演示
                run_script(script_path)
            elif choice_num == 4:  # 项目分析
                run_script(script_path)
            elif choice_num == 5:  # 交易演示
                print("\n🚀 交易演示支持多种模式:")
                print("1. GUI模式 - 图形界面")
                print("2. 简单演示 - 核心功能")
                print("3. AI量化演示 - AI功能")
                print("4. 交互选择 - 程序内选择")
                
                mode_choice = input("\n请选择运行模式 (1-4): ").strip()
                
                if mode_choice == "1":
                    subprocess.run([sys.executable, script_path, "gui"])
                elif mode_choice == "2":
                    subprocess.run([sys.executable, script_path, "simple"])
                elif mode_choice == "3":
                    subprocess.run([sys.executable, script_path, "alpha"])
                else:
                    run_script(script_path)
                    
            elif choice_num == 6:  # AI股票系统
                run_script(script_path)
            elif choice_num == 7:  # 查看文档
                show_docs_menu()
            elif choice_num == 8:  # 帮助信息
                show_help()
            elif choice_num == 9:  # 退出程序
                print("👋 感谢使用VeighNa快速启动工具！")
                break
            
            if choice_num in [1, 2, 3, 4, 5, 6]:
                input("\n按回车键继续...")
                
        except KeyboardInterrupt:
            print("\n\n👋 程序被用户中断，退出")
            break
        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            input("按回车键继续...")

if __name__ == "__main__":
    main() 
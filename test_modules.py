"""
快速测试脚本 - 验证各模块基本功能（不弹GUI）
"""
import sys
import os
import pandas as pd
import numpy as np

# 确保项目目录在sys.path
sys.path.insert(0, r"C:\Users\gxcha\Desktop\excel分析器")

from excel_parser import ExcelParser
from data_quality import DataQualityChecker
from stats_analyzer import StatsAnalyzer
from llm_client import LLMClient

def test_excel_parser():
    """测试Excel解析模块"""
    print("=== 测试 ExcelParser ===")
    # 创建一个临时测试文件
    test_data = pd.DataFrame({
        "日期": pd.date_range("2026-01-01", periods=20),
        "销售额": np.random.randint(100, 1000, 20),
        "客户年龄": np.random.randint(20, 60, 20),
        "地区": np.random.choice(["华东", "华南", "华北"], 20),
        "备注": [""] * 5 + ["正常"] * 15  # 制造几个缺失值
    })
    test_file = r"C:\Users\gxcha\Desktop\excel分析器\test_data.xlsx"
    test_data.to_excel(test_file, index=False)
    print(f"测试文件已创建：{test_file}")

    parser = ExcelParser()
    success, msg = parser.read_file(test_file)
    print(f"读取结果：{success}，{msg}")

    cols = parser.get_columns()
    print(f"字段列表：{cols}")

    sample = parser.get_sample_data(3)
    print(f"样本数据：\n{sample}")

    col_types = parser.get_column_types()
    print(f"字段类型：{col_types}")

    overview = parser.get_data_overview()
    print(f"数据概览：{overview}")
    print()
    return test_file

def test_data_quality(test_file):
    """测试数据质量检查模块"""
    print("=== 测试 DataQualityChecker ===")
    df = pd.read_excel(test_file)
    checker = DataQualityChecker(df)
    overview, issues = checker.run_all_checks()
    print(f"数据概览：{overview}")
    print(f"发现问题数：{len(issues)}")
    for issue in issues:
        print(f"  - {issue['类型']}：{issue['字段']} - {issue['详情']}")
    print(f"质量评分：{checker.quality_score}/100")

    suggestions = checker.get_quality_summary()
    print(f"质量摘要：\n{suggestions}")
    print()

def test_stats_analyzer(test_file):
    """测试统计分析模块"""
    print("=== 测试 StatsAnalyzer ===")
    df = pd.read_excel(test_file)
    analyzer = StatsAnalyzer(df)
    results = analyzer.run_all_analysis(date_col="日期")
    print("分析结果：")
    for section, data in results.items():
        print(f"  【{section}】")
        if isinstance(data, dict):
            for k, v in data.items():
                print(f"    {k}：{v}")
        elif isinstance(data, list):
            for item in data:
                print(f"    {item}")
    print()

def test_llm_client():
    """测试LLM客户端（需要LM Studio运行中）"""
    print("=== 测试 LLMClient ===")
    client = LLMClient()
    client.model_name = "qwen2.5-7b-instruct"  # 用户需根据实际模型名修改
    success, msg = client.test_connection()
    print(f"连接测试：{success}，{msg}")
    if success:
        print("尝试发送一条测试消息...")
        ok, resp = client.chat("你是一个数据分析助手。", "你好，请自我介绍。")
        print(f"对话测试：{ok}")
        if ok:
            print(f"LLM回复：{resp[:200]}...")
    print()

if __name__ == "__main__":
    print("开始测试各模块...\n")
    test_file = None
    try:
        test_file = test_excel_parser()
        test_data_quality(test_file)
        test_stats_analyzer(test_file)
        print("✅ 所有模块测试通过！")
    except Exception as e:
        print(f"❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        # 清理测试文件
        if test_file and os.path.exists(test_file):
            try:
                os.remove(test_file)
                print(f"已清理测试文件：{test_file}")
            except PermissionError:
                print(f"⚠️ 无法删除测试文件（被占用）：{test_file}")

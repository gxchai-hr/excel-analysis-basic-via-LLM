"""
数据质量检查模块 - 检测缺失值、异常值、重复记录等
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Tuple
from scipy import stats


class DataQualityChecker:
    """数据质量检查器"""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.issues: List[Dict[str, Any]] = []
        self.quality_score = 100  # 质量评分（0-100）

    def run_all_checks(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        运行所有质量检查
        :return: (概览信息, 问题列表)
        """
        self.issues = []
        self.quality_score = 100

        overview = self._get_overview()
        self._check_missing()
        self._check_duplicates()
        self._check_outliers()
        self._check_type_mismatches()
        self._calc_quality_score()

        return overview, self.issues

    def _get_overview(self) -> Dict[str, Any]:
        """获取数据概览"""
        rows, cols = self.df.shape
        return {
            "总行数": rows,
            "总列数": cols,
            "字段列表": list(self.df.columns)
        }

    def _check_missing(self):
        """检查缺失值"""
        for col in self.df.columns:
            missing_count = self.df[col].isna().sum()
            if missing_count > 0:
                missing_pct = missing_count / len(self.df) * 100
                severity = "高" if missing_pct > 30 else "中" if missing_pct > 10 else "低"
                self.issues.append({
                    "类型": "缺失值",
                    "字段": col,
                    "详情": f"缺失{missing_count}条（{missing_pct:.1f}%）",
                    "严重程度": severity,
                    "建议": "填充（均值/中位数/众数）" if missing_pct < 10 else "核实数据源",
                    "_missing_pct": missing_pct  # 存储数值供评分用
                })

    def _check_duplicates(self):
        """检查重复记录"""
        # 完全重复的行
        dup_count = self.df.duplicated().sum()
        if dup_count > 0:
            self.issues.append({
                "类型": "完全重复",
                "字段": "全部字段",
                "详情": f"发现{dup_count}条完全重复的记录",
                "严重程度": "中",
                "建议": "删除重复行",
                "_dup_count": dup_count
            })

        # 关键字段重复（假设前2列是主键相关）
        if len(self.df.columns) >= 2:
            subset = list(self.df.columns[:2])
            key_dup = self.df.duplicated(subset=subset).sum()
            if key_dup > 0:
                self.issues.append({
                    "类型": "关键字段重复",
                    "字段": "、".join(subset),
                    "详情": f"关键字段组合重复{key_dup}条",
                    "严重程度": "高",
                    "建议": "核实业务逻辑，可能需要保留最新记录",
                    "_key_dup_count": key_dup
                })

    def _check_outliers(self):
        """检查异常值（仅数值字段）"""
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            series = self.df[col].dropna()
            if len(series) < 5:
                continue

            # 3σ原则检测异常值
            mean = series.mean()
            std = series.std()
            if std == 0:
                continue
            outliers_3sigma = series[np.abs(series - mean) > 3 * std]

            # IQR方法检测异常值
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            outliers_iqr = series[(series < Q1 - 1.5 * IQR) | (series > Q3 + 1.5 * IQR)]

            # 取两者中较小的异常值数量（更保守）
            outlier_count = min(len(outliers_3sigma), len(outliers_iqr))
            if outlier_count > 0:
                outlier_pct = outlier_count / len(series) * 100
                if outlier_pct > 5:  # 异常值超过5%才报告
                    self.issues.append({
                        "类型": "异常值",
                        "字段": col,
                        "详情": f"疑似异常值{outlier_count}条（{outlier_pct:.1f}%）"
                                 f"，范围：[{series.min():.2f}, {series.max():.2f}]",
                        "严重程度": "中" if outlier_pct < 15 else "高",
                        "建议": "核实是否为真实业务数据，必要时剔除",
                        "_outlier_pct": outlier_pct  # 存储数值供评分用
                    })

    def _check_type_mismatches(self):
        """检查数据类型不匹配（如数值字段里有文本）"""
        for col in self.df.columns:
            series = self.df[col].dropna()
            if len(series) == 0:
                continue

            # 如果字段是object类型，检查是否混入了数值
            if self.df[col].dtype == 'object':
                # 抽样检查是否看起来是数值但存成了文本
                sample = series.head(100)
                numeric_count = 0
                for val in sample:
                    try:
                        float(str(val))
                        numeric_count += 1
                    except (ValueError, TypeError):
                        pass

                if numeric_count > len(sample) * 0.8:
                    self.issues.append({
                        "类型": "类型不匹配",
                        "字段": col,
                        "详情": f"字段是文本类型，但约{numeric_count}%的值看起来是数值",
                        "严重程度": "低",
                        "建议": "如需数值计算，建议转换为数值类型"
                    })

    def _calc_quality_score(self):
        """计算数据质量评分"""
        for issue in self.issues:
            issue_type = issue["类型"]
            if issue_type == "缺失值":
                pct = issue.get("_missing_pct", 0)
                self.quality_score -= min(20, pct * 0.5)
            elif issue_type == "完全重复":
                cnt = issue.get("_dup_count", 0)
                self.quality_score -= min(15, cnt * 2)
            elif issue_type == "关键字段重复":
                cnt = issue.get("_key_dup_count", 0)
                self.quality_score -= min(25, cnt * 3)
            elif issue_type == "异常值":
                pct = issue.get("_outlier_pct", 0)
                self.quality_score -= min(15, pct * 0.3)
            elif issue_type == "类型不匹配":
                self.quality_score -= 5

        self.quality_score = max(0, int(self.quality_score))

    def get_quality_summary(self) -> str:
        """获取质量检查的文字摘要（供LLM分析）"""
        if not self.issues:
            return "未发现明显数据质量问题。"

        lines = [f"共发现{len(self.issues)}个质量问题：\n"]
        for i, issue in enumerate(self.issues, 1):
            lines.append(
                f"{i}. 【{issue['类型']}】字段「{issue['字段']}」"
                f"{issue['详情']}"
                f"严重程度：{issue['严重程度']}"
                f"建议：{issue['建议']}"
            )
        return "\n".join(lines)

    def get_cleaning_suggestions(self) -> List[Dict[str, Any]]:
        """获取数据清洗建议列表（供GUI展示勾选）"""
        suggestions = []
        for issue in self.issues:
            if issue["类型"] == "缺失值":
                suggestions.append({
                    "操作": "填充缺失值",
                    "字段": issue["字段"],
                    "方法": "数值用中位数，文本用'未知'",
                    "默认选中": issue["严重程度"] == "低",
                    "issue": issue
                })
            elif issue["类型"] in ("完全重复", "关键字段重复"):
                suggestions.append({
                    "操作": "删除重复行",
                    "字段": issue["字段"],
                    "方法": "保留第一条，删除其余",
                    "默认选中": True,
                    "issue": issue
                })
            elif issue["类型"] == "异常值":
                suggestions.append({
                    "操作": "标记异常值",
                    "字段": issue["字段"],
                    "方法": "添加「是否异常」标记列，不删除",
                    "默认选中": False,
                    "issue": issue
                })
        return suggestions

    def execute_cleaning(self, df: pd.DataFrame,
                         selected_actions: List[Dict]) -> pd.DataFrame:
        """
        执行用户选中的清洗操作
        :param df: 原始数据
        :param selected_actions: 用户选中的操作列表
        :return: 清洗后的数据
        """
        df_clean = df.copy()

        for action in selected_actions:
            op = action["操作"]
            field = action["字段"]

            if op == "删除重复行":
                before = len(df_clean)
                if field == "全部字段":
                    df_clean = df_clean.drop_duplicates()
                else:
                    subset = [f.strip() for f in field.split("、")]
                    df_clean = df_clean.drop_duplicates(subset=subset)
                print(f"删除重复行：{before} → {len(df_clean)}")

            elif op == "填充缺失值":
                if pd.api.types.is_numeric_dtype(df_clean[field]):
                    fill_val = df_clean[field].median()
                else:
                    fill_val = "未知"
                df_clean[field] = df_clean[field].fillna(fill_val)

            elif op == "标记异常值":
                # 添加异常标记列
                series = df_clean[field].dropna()
                Q1 = series.quantile(0.25)
                Q3 = series.quantile(0.75)
                IQR = Q3 - Q1
                df_clean[f"{field}_是否异常"] = (
                    (df_clean[field] < Q1 - 1.5 * IQR) |
                    (df_clean[field] > Q3 + 1.5 * IQR)
                )

        return df_clean

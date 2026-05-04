"""
统计分析模块 - 描述性统计、相关性分析、趋势分析、关键因素提取
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
from scipy import stats as scipy_stats
from itertools import combinations


class StatsAnalyzer:
    """统计分析器"""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.results: Dict[str, Any] = {}
        self.key_factors: List[Dict[str, Any]] = []

    def run_all_analysis(self,
                         date_col: str = "",
                         target_col: str = "") -> Dict[str, Any]:
        """
        运行所有统计分析
        :param date_col: 日期字段名（用于趋势分析）
        :param target_col: 目标字段名（用于关键因素分析）
        :return: 所有分析结果
        """
        self.results = {}
        self.key_factors = []

        self.results["描述性统计"] = self._descriptive_stats()
        self.results["相关性分析"] = self._correlation_analysis()
        self.results["分布分析"] = self._distribution_analysis()

        if date_col and date_col in self.df.columns:
            self.results["趋势分析"] = self._trend_analysis(date_col)

        # 关键因素：如果有目标字段，分析其影响因素
        if target_col and target_col in self.df.columns:
            self.results["关键因素"] = self._key_factors(target_col)
        else:
            # 否则取第一个数值字段作为目标
            numeric_cols = self.df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                self.results["关键因素"] = self._key_factors(numeric_cols[0])

        # 分组排名分析：按分类字段分组，对数值字段汇总排名
        self.results["分组排名"] = self._ranking_analysis()

        return self.results

    def _descriptive_stats(self) -> Dict[str, Any]:
        """描述性统计"""
        result = {}
        numeric_df = self.df.select_dtypes(include=[np.number])

        for col in numeric_df.columns:
            series = numeric_df[col].dropna()
            if len(series) == 0:
                continue
            result[col] = {
                "均值": round(series.mean(), 4),
                "中位数": round(series.median(), 4),
                "标准差": round(series.std(), 4),
                "最小值": round(series.min(), 4),
                "25%分位数": round(series.quantile(0.25), 4),
                "50%分位数": round(series.quantile(0.50), 4),
                "75%分位数": round(series.quantile(0.75), 4),
                "最大值": round(series.max(), 4),
                "偏度": round(series.skew(), 4),
                "样本量": len(series)
            }

        # 文本字段统计
        text_df = self.df.select_dtypes(include=['object'])
        for col in text_df.columns:
            series = text_df[col].dropna()
            if len(series) == 0:
                continue
            top_values = series.value_counts().head(5)
            result[col] = {
                "唯一值数量": series.nunique(),
                "最多出现的值": str(top_values.index[0]) if len(top_values) > 0 else "N/A",
                "出现次数": int(top_values.iloc[0]) if len(top_values) > 0 else 0,
                "样本量": len(series)
            }

        return result

    def _correlation_analysis(self) -> Dict[str, Any]:
        """相关性分析（Pearson相关系数）"""
        numeric_df = self.df.select_dtypes(include=[np.number])
        if len(numeric_df.columns) < 2:
            return {"说明": "数值字段不足2个，无法进行相关性分析"}

        corr_matrix = numeric_df.corr()

        # 找出强相关（|r| > 0.5）
        strong_corrs = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                col1, col2 = corr_matrix.columns[i], corr_matrix.columns[j]
                r = corr_matrix.loc[col1, col2]
                if abs(r) > 0.5:
                    strong_corrs.append({
                        "字段1": col1,
                        "字段2": col2,
                        "相关系数": round(r, 4),
                        "强度": "强" if abs(r) > 0.7 else "中等"
                    })

        return {
            "相关矩阵": corr_matrix.to_dict(),
            "强相关对": strong_corrs
        }

    def _distribution_analysis(self) -> Dict[str, Any]:
        """分布形态分析"""
        result = {}
        numeric_df = self.df.select_dtypes(include=[np.number])

        for col in numeric_df.columns:
            series = numeric_df[col].dropna()
            if len(series) < 10:
                continue

            skewness = series.skew()
            kurtosis = series.kurtosis()

            # 判断分布形态
            if abs(skewness) < 0.5:
                shape = "接近正态分布"
            elif skewness > 0.5:
                shape = "右偏（正偏）"
            else:
                shape = "左偏（负偏）"

            result[col] = {
                "偏度": round(skewness, 4),
                "峰度": round(kurtosis, 4),
                "分布形态": shape
            }

        return result

    def _trend_analysis(self, date_col: str) -> Dict[str, Any]:
        """趋势分析（线性回归）"""
        df = self.df.copy()

        try:
            # 尝试转换为日期
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            if len(df) < 5:
                return {"说明": "日期字段有效数据不足5条，无法进行趋势分析"}

            # 按日期排序，取第一个数值字段做趋势
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) == 0:
                return {"说明": "没有数值字段，无法进行趋势分析"}

            target = numeric_cols[0]
            df = df.sort_values(date_col)

            # 将日期转换为数值（天数）
            date_numeric = (df[date_col] - df[date_col].min()).dt.days
            y = df[target].values

            # 线性回归
            slope, intercept, r_value, p_value, std_err = scipy_stats.linregress(
                date_numeric, y
            )

            # 判断趋势
            if abs(slope) < 0.01:
                trend = "平稳"
            elif slope > 0:
                trend = "上升"
            else:
                trend = "下降"

            return {
                "分析字段": target,
                "日期范围": f"{df[date_col].min().strftime('%Y-%m-%d')} 至 {df[date_col].max().strftime('%Y-%m-%d')}",
                "趋势方向": trend,
                "变化斜率": round(slope, 4),
                "R²": round(r_value ** 2, 4),
                "显著性(p值)": round(p_value, 4),
                "结论": "趋势显著" if p_value < 0.05 else "趋势不显著"
            }

        except Exception as e:
            return {"说明": f"趋势分析失败：{str(e)}"}

    def _key_factors(self, target_col: str) -> List[Dict[str, Any]]:
        """关键因素提取：分析哪些字段对目标字段影响最大"""
        factors = []
        target_series = self.df[target_col].dropna()

        if not pd.api.types.is_numeric_dtype(target_series):
            return [{"说明": f"目标字段「{target_col}」不是数值类型，无法分析关键因素"}]

        # 数值字段：用相关系数
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col == target_col:
                continue
            series = self.df[col].dropna()
            if len(series) < 5:
                continue

            # Pearson相关系数
            valid_idx = self.df[[col, target_col]].dropna().index
            if len(valid_idx) < 5:
                continue
            r = self.df.loc[valid_idx, col].corr(self.df.loc[valid_idx, target_col])

            factors.append({
                "字段": col,
                "影响度(|r|)": round(abs(r), 4),
                "相关系数": round(r, 4),
                "关系方向": "正相关" if r > 0 else "负相关" if r < 0 else "无明显关系"
            })

        # 分类字段：用方差分析（ANOVA）
        cat_cols = self.df.select_dtypes(include=['object']).columns
        for col in cat_cols:
            groups = []
            for val in self.df[col].dropna().unique():
                group_data = self.df[self.df[col] == val][target_col].dropna()
                if len(group_data) >= 5:
                    groups.append(group_data.values)

            if len(groups) >= 2:
                try:
                    f_stat, p_val = scipy_stats.f_oneway(*groups)
                    # 用1-p作为"影响度"的近似
                    impact = round(1 - p_val, 4) if p_val < 1 else 0
                    factors.append({
                        "字段": col,
                        "影响度(1-p)": impact,
                        "F值": round(f_stat, 4),
                        "p值": round(p_val, 4),
                        "关系方向": "有显著影响" if p_val < 0.05 else "影响不显著"
                    })
                except Exception:
                    pass

        # 按影响度排序
        factors.sort(key=lambda x: list(x.values())[1], reverse=True)
        return factors[:5]  # 返回Top5

    def _group_comparison(self, cat_col: str,
                          num_col: str) -> Dict[str, Any]:
        """分组对比分析"""
        result = {}
        grouped = self.df.groupby(cat_col)[num_col]

        for name, group in grouped:
            result[str(name)] = {
                "样本量": len(group),
                "均值": round(group.mean(), 4),
                "中位数": round(group.median(), 4),
                "标准差": round(group.std(), 4)
            }

        # 找出最大/最小组
        means = {k: v["均值"] for k, v in result.items()}
        if means:
            max_group = max(means, key=means.get)
            min_group = min(means, key=means.get)
            return {
                "分组字段": cat_col,
                "数值字段": num_col,
                "各组统计": result,
                "最大均值组": f"{max_group}（{means[max_group]:.4f}）",
                "最小均值组": f"{min_group}（{means[min_group]:.4f}）",
                "差异倍数": round(means[max_group] / (means[min_group] + 1e-10), 2)
            }

        return result

    def _ranking_analysis(self) -> Dict[str, Any]:
        """
        分组排名分析：按分类字段分组，对数值字段汇总后排名
        输出完整排名表格数据，供LLM生成结论+佐证表格
        """
        result = {}

        # 分类字段：字符串类型，或低基数（唯一值<50）的整数列
        cat_cols = []
        for col in self.df.columns:
            if self.df[col].dtype == 'object' or str(self.df[col].dtype) in ('category',):
                cat_cols.append(col)
            elif self.df[col].dtype in ['int64', 'int32'] and self.df[col].nunique() < 50:
                cat_cols.append(col)

        # 数值字段：只取真正的数值列（排除看起来像ID的整数列）
        numeric_cols = []
        for col in self.df.select_dtypes(include=[np.number]).columns:
            if self.df[col].dtype in ['int64', 'int32'] and self.df[col].nunique() > 50:
                continue
            numeric_cols.append(col)

        if not cat_cols or not numeric_cols:
            return {"说明": "没有足够的分类字段或数值字段，无法做分组排名分析"}

        for cat_col in cat_cols:
            for num_col in numeric_cols:
                group_key = f"按{cat_col}分组（{num_col}汇总）"
                try:
                    grouped = self.df.groupby(cat_col)[num_col].agg(
                        总和='sum',
                        均值='mean',
                        样本量='count'
                    ).reset_index().sort_values('总和', ascending=False)

                    if len(grouped) < 2:
                        continue

                    overall_mean = grouped['总和'].mean()
                    above_avg = grouped[grouped['总和'] > overall_mean]
                    below_avg = grouped[grouped['总和'] < overall_mean]

                    top10 = grouped.head(10)
                    bottom10 = grouped.tail(10)

                    result[group_key] = {
                        "排名依据": f"{num_col} 总和（越大越好）",
                        "第一名": f"{top10.iloc[0][cat_col]}（{float(top10.iloc[0]['总和']):.2f}）",
                        "第二名": f"{top10.iloc[1][cat_col]}（{float(top10.iloc[1]['总和']):.2f}）" if len(top10) > 1 else "N/A",
                        "倒数第一名": f"{bottom10.iloc[-1][cat_col]}（{float(bottom10.iloc[-1]['总和']):.2f}）" if len(bottom10) > 0 else "N/A",
                        "第一名领先倍数": round(float(top10.iloc[0]['总和']) / (float(top10.iloc[1]['总和']) + 1e-10), 2) if len(top10) > 1 else "-",
                        "总体均值": round(overall_mean, 2),
                        "高于平均的组数": len(above_avg),
                        "低于平均的组数": len(below_avg),
                        "完整排名Top10": [
                            {"组别": str(row[cat_col]), "总和": round(float(row['总和']), 2), "均值": round(float(row['均值']), 2), "样本量": int(row['样本量'])}
                            for _, row in top10.iterrows()
                        ],
                        "完整排名Bottom10": [
                            {"组别": str(row[cat_col]), "总和": round(float(row['总和']), 2), "均值": round(float(row['均值']), 2), "样本量": int(row['样本量'])}
                            for _, row in bottom10.iterrows()
                        ]
                    }
                except Exception as e:
                    continue

        if not result:
            return {"说明": "未找到有意义的分类×数值组合，无法生成排名"}

        return result

    def to_markdown(self) -> str:
        """将分析结果转为Markdown格式字符串（供LLM处理）"""
        lines = []

        for section, data in self.results.items():
            lines.append(f"## {section}")
            lines.append("")

            if isinstance(data, dict):
                for key, val in data.items():
                    if isinstance(val, dict):
                        lines.append(f"### {key}")
                        for k, v in val.items():
                            lines.append(f"- {k}：{v}")
                        lines.append("")
                    elif isinstance(val, list):
                        lines.append(f"### {key}")
                        for item in val:
                            lines.append(f"- {item}")
                        lines.append("")
                    else:
                        lines.append(f"- {key}：{val}")
                lines.append("")
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        line = " | ".join([f"{k}：{v}" for k, v in item.items()])
                        lines.append(f"- {line}")
                lines.append("")

        return "\n".join(lines)

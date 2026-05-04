"""
Excel解析模块 - 负责读取和解析Excel/CSV文件
支持.xlsx/.xls/.csv格式，自动检测编码
"""

import pandas as pd
import chardet
from typing import Optional, Tuple, List, Dict, Any
import os


class ExcelParser:
    """Excel/CSV文件解析器"""

    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.file_path: str = ""
        self.sheet_name: str = ""
        self.file_type: str = ""
        self.encoding: str = "utf-8"
        self.parse_errors: List[str] = []

    def read_file(self, file_path: str,
                  sheet_name: str = None) -> Tuple[bool, str]:
        """
        读取Excel或CSV文件
        :param file_path: 文件路径
        :param sheet_name: Sheet名称（Excel专用，None表示第一个Sheet）
        :return: (是否成功, 消息)
        """
        self.file_path = file_path
        self.sheet_name = sheet_name or ""
        self.parse_errors = []

        try:
            ext = os.path.splitext(file_path)[1].lower()

            if ext == ".csv":
                return self._read_csv(file_path)
            elif ext in (".xlsx", ".xls"):
                return self._read_excel(file_path, sheet_name)
            else:
                return False, f"不支持的文件格式：{ext}，仅支持.xlsx/.xls/.csv"

        except Exception as e:
            return False, f"文件读取失败：{str(e)}"

    def _read_csv(self, file_path: str) -> Tuple[bool, str]:
        """读取CSV文件，自动检测编码"""
        # 检测文件编码
        with open(file_path, 'rb') as f:
            raw_data = f.read(10000)
            result = chardet.detect(raw_data)
            self.encoding = result['encoding'] or 'utf-8'
            confidence = result['confidence']

        # 尝试用检测到的编码读取
        try:
            self.df = pd.read_csv(file_path, encoding=self.encoding)
        except UnicodeDecodeError:
            # 如果失败，尝试常见编码
            for enc in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
                try:
                    self.df = pd.read_csv(file_path, encoding=enc)
                    self.encoding = enc
                    break
                except UnicodeDecodeError:
                    continue
            else:
                return False, "CSV文件编码无法识别，请另存为UTF-8格式"

        self.file_type = "csv"
        rows, cols = self.df.shape
        return True, f"CSV文件读取成功（编码：{self.encoding}）\n共{rows}行 × {cols}列"

    def _read_excel(self, file_path: str,
                    sheet_name: str = None) -> Tuple[bool, str]:
        """读取Excel文件"""
        try:
            if sheet_name:
                self.df = pd.read_excel(file_path, sheet_name=sheet_name)
                self.sheet_name = sheet_name
            else:
                # 默认读取第一个Sheet
                xl = pd.ExcelFile(file_path)
                first_sheet = xl.sheet_names[0]
                self.df = pd.read_excel(file_path, sheet_name=first_sheet)
                self.sheet_name = first_sheet
                if len(xl.sheet_names) > 1:
                    self.parse_errors.append(
                        f"检测到{len(xl.sheet_names)}个Sheet，"
                        f"当前仅分析「{first_sheet}」，"
                        f"其他Sheet：{', '.join(xl.sheet_names[1:])}"
                    )

            self.file_type = "excel"
            rows, cols = self.df.shape
            return True, f"Excel读取成功（Sheet：{self.sheet_name}）\n共{rows}行 × {cols}列"

        except Exception as e:
            return False, f"Excel读取失败：{str(e)}"

    def get_sheet_names(self, file_path: str) -> Tuple[bool, List[str]]:
        """获取Excel文件的所有Sheet名称"""
        try:
            ext = os.path.splitext(file_path)[1].lower()
            if ext not in ('.xlsx', '.xls'):
                return False, []
            xl = pd.ExcelFile(file_path)
            return True, xl.sheet_names
        except Exception:
            return False, []

    def get_columns(self) -> List[str]:
        """获取所有字段名"""
        if self.df is None:
            return []
        return list(self.df.columns)

    def get_sample_data(self, n: int = 5) -> str:
        """
        获取前n行样本数据（转为字符串表格）
        """
        if self.df is None:
            return ""
        sample = self.df.head(n).to_string()
        return sample

    def get_column_types(self) -> Dict[str, str]:
        """
        推断每个字段的数据类型
        :return: {字段名: 类型描述}
        """
        if self.df is None:
            return {}

        type_map = {}
        for col in self.df.columns:
            series = self.df[col]
            dtype = str(series.dtype)

            if 'int' in dtype or 'float' in dtype:
                # 进一步检查是否是日期（有些Excel日期存成了数字）
                if series.dropna().shape[0] > 0:
                    sample_val = series.dropna().iloc[0]
                    if isinstance(sample_val, (int, float)) and 30000 < sample_val < 60000:
                        type_map[col] = "可能是日期（Excel数字格式）"
                        continue
                type_map[col] = f"数值型（{dtype}）"
            elif 'datetime' in dtype:
                type_map[col] = "日期时间"
            elif 'bool' in dtype:
                type_map[col] = "布尔型"
            elif 'object' in dtype:
                # 检查是否是日期字符串
                non_null = series.dropna()
                if non_null.shape[0] > 0:
                    sample = str(non_null.iloc[0])
                    if self._looks_like_date(sample):
                        type_map[col] = "日期（文本格式）"
                        continue
                type_map[col] = "文本型"
            else:
                type_map[col] = dtype

        return type_map

    def _looks_like_date(self, s: str) -> bool:
        """简单判断字符串是否像日期"""
        import re
        patterns = [
            r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}',  # 2026-01-01 或 2026年01月01日
            r'\d{1,2}[-/]\d{1,2}[-/]\d{4}',        # 01-01-2026
        ]
        for p in patterns:
            if re.search(p, s):
                return True
        return False

    def get_data_overview(self) -> Dict[str, Any]:
        """获取数据概览信息"""
        if self.df is None:
            return {}

        rows, cols = self.df.shape
        return {
            "文件名": os.path.basename(self.file_path),
            "文件路径": self.file_path,
            "文件类型": self.file_type,
            "Sheet": self.sheet_name,
            "行数": rows,
            "列数": cols,
            "字段列表": list(self.df.columns),
            "编码": self.encoding if self.file_type == "csv" else "N/A",
            "解析提示": self.parse_errors
        }

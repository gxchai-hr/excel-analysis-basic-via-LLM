"""
主GUI模块 - 使用customtkinter构建图形界面
集成所有功能模块，提供用户交互入口
新流程：选文件 → LLM语义分析 → 用户勾选/输入需求 → LLM理解需求 → 按需分析 → 生成针对性报告
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading
import pandas as pd
import numpy as np
import os
import json
from typing import Optional, Dict, List, Any
import tkinterweb
import markdown

from excel_parser import ExcelParser
from data_quality import DataQualityChecker
from stats_analyzer import StatsAnalyzer
from llm_client import LLMClient


def _convert_for_json(obj):
    """
    递归将pandas/numpy类型转换为原生Python类型，使其可被json.dumps序列化
    """
    if isinstance(obj, dict):
        return {k: _convert_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_convert_for_json(v) for v in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, pd.Timestamp):
        return str(obj)
    elif isinstance(obj, float) and np.isnan(obj):
        return None
    elif pd.isna(obj):
        return None
    else:
        return obj


class SettingsDialog(ctk.CTkToplevel):
    """LLM设置对话框"""

    def __init__(self, parent, llm_client: LLMClient):
        super().__init__(parent)
        self.llm = llm_client
        self.result = False

        self.title("LLM设置")
        self.geometry("700x680")
        self.resizable(True, True)  # 允许调整窗口大小
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._load_current_settings()

    def _build_ui(self):
        pad_x = 20
        pad_y = (12, 6)

        # API地址
        ctk.CTkLabel(self, text="API地址：").pack(anchor="w", padx=pad_x, pady=pad_y)
        self.api_url_var = ctk.StringVar()
        ctk.CTkEntry(self, textvariable=self.api_url_var, width=480).pack(padx=pad_x)

        # 模型名称
        ctk.CTkLabel(self, text="模型名称：").pack(anchor="w", padx=pad_x, pady=pad_y)
        self.model_var = ctk.StringVar()
        ctk.CTkEntry(self, textvariable=self.model_var, width=480).pack(padx=pad_x)

        # API Key（用于在线模型）
        ctk.CTkLabel(self, text="API Key（在线模型必填）：").pack(anchor="w", padx=pad_x, pady=pad_y)
        self.api_key_var = ctk.StringVar()
        api_key_entry = ctk.CTkEntry(self, textvariable=self.api_key_var, width=480, show="*")
        api_key_entry.pack(padx=pad_x)

        # 温度
        ctk.CTkLabel(self, text="温度(Temperature)：").pack(anchor="w", padx=pad_x, pady=pad_y)
        self.temp_slider = ctk.CTkSlider(self, from_=0.0, to=2.0, number_of_steps=40)
        self.temp_slider.pack(fill="x", padx=pad_x)
        self.temp_label = ctk.CTkLabel(self, text="0.30")
        self.temp_label.pack(anchor="w", padx=pad_x)
        self.temp_slider.configure(command=self._on_temp_change)

        # 最大Token
        ctk.CTkLabel(self, text="最大Token：").pack(anchor="w", padx=pad_x, pady=pad_y)
        self.max_tokens_var = ctk.StringVar(value="2048")
        ctk.CTkEntry(self, textvariable=self.max_tokens_var, width=200).pack(anchor="w", padx=pad_x)

        # 超时时间
        ctk.CTkLabel(self, text="超时时间（秒）：").pack(anchor="w", padx=pad_x, pady=pad_y)
        self.timeout_var = ctk.StringVar(value="60")
        ctk.CTkEntry(self, textvariable=self.timeout_var, width=200).pack(anchor="w", padx=pad_x)

        # 按钮区
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)

        ctk.CTkButton(btn_frame, text="测试连接", width=100, command=self._test_connection).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="保存", width=100, command=self._save).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="取消", width=100, command=self.destroy).pack(side="left", padx=10)

        # 状态显示区（多行标签，用于显示测试结果）
        self.status_label = ctk.CTkLabel(
            self,
            text="这里是测试结果和状态信息...",
            text_color="gray",
            wraplength=660,  # 自动换行
            height=60,  # 足够显示多行
            anchor="w",  # 左对齐
            justify="left"  # 多行左对齐
        )
        self.status_label.pack(padx=20, pady=10, fill="x")

    def _on_temp_change(self, value):
        self.temp_label.configure(text=f"{value:.2f}")

    def _load_current_settings(self):
        self.api_url_var.set(self.llm.api_url)
        self.model_var.set(self.llm.model_name)
        self.api_key_var.set(self.llm.api_key if self.llm.api_key != "lm-studio" else "")
        self.temp_slider.set(self.llm.temperature)
        self.temp_label.configure(text=f"{self.llm.temperature:.2f}")
        self.max_tokens_var.set(str(self.llm.max_tokens))
        self.timeout_var.set(str(self.llm.timeout))

    def _test_connection(self):
        # 在状态标签中显示测试信息
        self.status_label.configure(text="正在测试连接...", text_color="orange")
        self.update()

        self.llm.update_config(
            api_url=self.api_url_var.get(),
            model_name=self.model_var.get(),
            api_key=self.api_key_var.get().strip() or "lm-studio",
            temperature=self.temp_slider.get(),
            max_tokens=int(self.max_tokens_var.get()),
            timeout=10  # 测试用短超时
        )

        success, msg = self.llm.test_connection()
        
        # 更新状态标签显示测试结果
        self.status_label.configure(text=msg)
        if success:
            self.status_label.configure(text_color="green")
        else:
            self.status_label.configure(text_color="red")

    def _save(self):
        try:
            temp = self.temp_slider.get()
            max_tokens = int(self.max_tokens_var.get())
            timeout = int(self.timeout_var.get())

            if max_tokens < 1 or timeout < 1:
                raise ValueError("参数必须为正整数")

            # 获取API Key（如果为空，使用默认值）
            api_key = self.api_key_var.get().strip()
            if not api_key:
                api_key = "lm-studio"  # 本地LM Studio默认

            self.llm.update_config(
                api_url=self.api_url_var.get(),
                model_name=self.model_var.get(),
                api_key=api_key,
                temperature=temp,
                max_tokens=max_tokens,
                timeout=timeout
            )
            # 持久化配置到文件
            self.llm.save_config()
            self.result = True
            messagebox.showinfo("保存成功", "LLM配置已保存，可正常使用。")
            self.destroy()
        except ValueError as e:
            messagebox.showerror("参数错误", f"请输入有效的数值参数：{e}")


class ExcelAnalyzerGUI:
    """Excel数据分析工具主界面（新流程）"""

    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Excel数据分析工具 - 本地LLM驱动")
        self.root.geometry("1000x800")
        
        # 最大化窗口
        self.root.state('zoomed')  # Windows下最大化

        # 主滚动容器（所有内容放在这个可滚动区域里）
        self.scroll = ctk.CTkScrollableFrame(self.root, width=980)
        self.scroll.pack(fill="both", expand=True, padx=0, pady=0)

        self.llm = LLMClient()
        self.parser = ExcelParser()
        self.df_clean: Optional[pd.DataFrame] = None
        self.report_path: str = ""
        self.semantic_result: Dict = {}
        self.cleaning_suggestions: List[Dict] = []
        self.analysis_plan: Dict = {}  # LLM理解需求后返回的分析方案
        
        # 预览区内容缓存（用于追加LLM对话内容）
        self.preview_html_content: str = ""

        self._build_ui()

    def _build_ui(self):
        # ===== 顶部工具栏（放在滚动容器内，跟随内容一起滚动）=====
        top_frame = ctk.CTkFrame(self.scroll, height=50, fg_color="transparent")
        top_frame.pack(fill="x", padx=10, pady=(10, 0))
        top_frame.pack_propagate(False)

        ctk.CTkButton(
            top_frame, text="⚙️ LLM设置", width=120,
            command=self._open_settings
        ).pack(side="right", padx=5)

        # LLM状态显示
        self.llm_status_label = ctk.CTkLabel(
            top_frame, text="", font=ctk.CTkFont(size=11), text_color="gray"
        )
        self.llm_status_label.pack(side="right", padx=10)
        self._update_llm_status()

        ctk.CTkLabel(
            top_frame, text="Excel数据分析工具",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left", padx=5)

        # ===== 文件选择区 =====
        file_frame = ctk.CTkFrame(self.scroll)
        file_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(file_frame, text="📂 选择文件：").pack(side="left", padx=(10, 5))
        self.file_path_var = ctk.StringVar(value="未选择文件")
        ctk.CTkEntry(file_frame, textvariable=self.file_path_var, width=500, state="readonly").pack(
            side="left", padx=5, fill="x", expand=True
        )
        ctk.CTkButton(file_frame, text="浏览...", width=80, command=self._browse_file).pack(
            side="left", padx=5
        )

        # Sheet选择
        self.sheet_frame = ctk.CTkFrame(self.scroll)
        self.sheet_frame.pack(fill="x", padx=10)
        ctk.CTkLabel(self.sheet_frame, text="Sheet：").pack(side="left", padx=(10, 5))
        self.sheet_var = ctk.StringVar(value="第一个Sheet")
        self.sheet_menu = ctk.CTkOptionMenu(
            self.sheet_frame, variable=self.sheet_var, values=["第一个Sheet"]
        )
        self.sheet_menu.pack(side="left", padx=5)

        # ===== 语义分析区域（横向排列3个部分）=====
        self.sem_frame = ctk.CTkFrame(self.scroll)
        self.sem_frame.pack(fill="x", padx=10, pady=(5, 0))
        # 默认显示，不隐藏

        # 创建3列的容器（横向排列）
        columns_frame = ctk.CTkFrame(self.sem_frame, fg_color="transparent")
        columns_frame.pack(fill="x", padx=10, pady=8)
        
        # 第1列：LLM语义分析结果
        col1 = ctk.CTkFrame(columns_frame, fg_color="transparent")
        col1.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        ctk.CTkLabel(col1, text="🔍 LLM语义分析结果：",
            font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        
        self.sem_text = scrolledtext.ScrolledText(
            col1, height=8, wrap="word", font=("Microsoft YaHei", 9)
        )
        self.sem_text.pack(fill="both", expand=True)
        # 插入默认提示文字
        self.sem_text.insert("1.0", "请先选择Excel/CSV文件，LLM将自动分析字段含义和分析方向...")

        # 第2列：LLM建议分析方向
        col2 = ctk.CTkFrame(columns_frame, fg_color="transparent")
        col2.pack(side="left", fill="both", expand=True, padx=5)
        
        ctk.CTkLabel(col2, text="LLM建议分析方向\n（可多选）：",
            font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        
        self.direction_container = ctk.CTkFrame(col2, fg_color="transparent")
        self.direction_container.pack(fill="both", expand=True)
        self.direction_vars: Dict[str, tk.BooleanVar] = {}  # 分析方向 → BooleanVar

        # 第3列：补充说明
        col3 = ctk.CTkFrame(columns_frame, fg_color="transparent")
        col3.pack(side="left", fill="both", expand=True, padx=(5, 0))
        
        ctk.CTkLabel(col3, text="补充说明\n（可选）：",
            font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        
        self.req_text = scrolledtext.ScrolledText(
            col3, height=5, wrap="word", font=("Microsoft YaHei", 9)
        )
        self.req_text.pack(fill="both", expand=True)
        self.req_text.insert("1.0", "例如：帮我分析哪个地区销量最好，哪个销售员最强")

        # ===== 数据清洗选项区 =====
        self.clean_frame = ctk.CTkFrame(self.scroll)
        self.clean_frame.pack(fill="x", padx=10, pady=(5, 0))
        self.clean_frame.pack_forget()  # 初始隐藏

        ctk.CTkLabel(
            self.clean_frame, text="🧹 数据清洗选项：",
            font=ctk.CTkFont(weight="bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        self.clean_container = ctk.CTkFrame(self.clean_frame, fg_color="transparent")
        self.clean_container.pack(fill="x", padx=10, pady=(0, 8))

        self.clean_vars: Dict[int, tk.BooleanVar] = {}

        ctk.CTkButton(
            self.clean_frame, text="执行清洗", width=100,
            command=self._execute_cleaning
        ).pack(anchor="w", padx=10, pady=(0, 8))

        # ===== 进度条区 =====
        progress_frame = ctk.CTkFrame(self.scroll)
        progress_frame.pack(fill="x", padx=10, pady=5)

        self.progress_bar = ctk.CTkProgressBar(progress_frame, height=16)
        self.progress_bar.pack(fill="x", padx=10, pady=(8, 4))
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(progress_frame, text="就绪", text_color="gray")
        self.status_label.pack(anchor="w", padx=10, pady=(0, 8))

        # ===== 操作按钮区 =====
        btn_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        btn_frame.pack(pady=5)

        self.analyze_btn = ctk.CTkButton(
            btn_frame, text="开始分析", width=140, height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._start_analysis
        )
        self.analyze_btn.pack(side="left", padx=10)

        self.open_report_btn = ctk.CTkButton(
            btn_frame, text="打开报告", width=120, height=40,
            state="disabled", command=self._open_report
        )
        self.open_report_btn.pack(side="left", padx=10)

        # ===== 报告预览区（放在最下方）=====
        preview_frame = ctk.CTkFrame(self.scroll)
        preview_frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        ctk.CTkLabel(
            preview_frame, text="📄 报告预览：",
            font=ctk.CTkFont(weight="bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        self.preview_html = tkinterweb.HtmlFrame(preview_frame)
        self.preview_html.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    # -------- 各种方法 --------
    def _update_llm_status(self):
        """更新主界面LLM状态显示"""
        model = self.llm.model_name.strip()
        if model:
            self.llm_status_label.configure(
                text=f"当前模型：{model}",
                text_color="green"
            )
        else:
            self.llm_status_label.configure(
                text="未配置模型（LLM功能不可用）",
                text_color="red"
            )

    def _open_settings(self):
        dialog = SettingsDialog(self.root, self.llm)
        self.root.wait_window(dialog)
        self._update_llm_status()

    def _browse_file(self):
        file_path = filedialog.askopenfilename(
            title="选择Excel/CSV文件",
            filetypes=[
                ("所有支持格式", "*.xlsx;*.xls;*.csv"),
                ("Excel文件", "*.xlsx;*.xls"),
                ("CSV文件", "*.csv"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            # 清除之前的预览和状态
            self._clear_all_displays()
            self._log("正在加载数据，请稍等...")
            self.root.update_idletasks()
            
            self.file_path_var.set(file_path)
            self._load_file_info(file_path)
            # 自动开始语义分析
            self._run_semantic_analysis()

    def _load_file_info(self, file_path: str):
        """加载文件信息并更新Sheet选择器"""
        ext = os.path.splitext(file_path)[1].lower()
        if ext in ('.xlsx', '.xls'):
            success, sheets = self.parser.get_sheet_names(file_path)
            if success and len(sheets) > 1:
                self.sheet_menu.configure(values=sheets)
                self.sheet_var.set(sheets[0])
            else:
                self.sheet_menu.configure(values=["第一个Sheet"])
                self.sheet_var.set("第一个Sheet")
        else:
            self.sheet_menu.configure(values=["（CSV无Sheet）"])
            self.sheet_var.set("（CSV无Sheet）")

    def _clear_all_displays(self):
        """清除所有显示内容和状态（选择新文件时调用）"""
        # 1. 清除预览区域（重置为初始状态）
        self._reset_preview()
        
        # 2. 重置数据状态
        self.df_clean = None
        self.parser.df = None
        self.report_path = ""
        self.semantic_result = {}
        self.analysis_plan = {}
        self.cleaning_suggestions = []
        
        # 3. 隐藏语义分析区域和清洗区域
        self.sem_frame.pack_forget()
        self.clean_frame.pack_forget()
        
        # 4. 清除语义分析文本
        self.sem_text.delete("1.0", "end")
        self.sem_text.insert("1.0", "请先选择Excel/CSV文件，LLM将自动分析字段含义和分析方向...")
        
        # 5. 清除补充说明文本
        self.req_text.delete("1.0", "end")
        self.req_text.insert("1.0", "例如：帮我分析哪个地区销量最好，哪个销售员最强")
        
        # 6. 清除分析方向勾选框
        for widget in self.direction_container.winfo_children():
            widget.destroy()
        self.direction_vars.clear()
        
        # 7. 清除清洗选项
        for widget in self.clean_container.winfo_children():
            widget.destroy()
        self.clean_vars.clear()
        
        # 8. 禁用打开报告按钮
        self.open_report_btn.configure(state="disabled")
        
        # 9. 重置进度条和状态
        self.progress_bar.set(0)
        self.status_label.configure(text="就绪")
        
        print("[GUI] 已清除所有显示内容和状态")

    def _run_semantic_analysis(self):
        """后台运行LLM语义分析"""
        file_path = self.file_path_var.get()
        sheet = self.sheet_var.get() if self.sheet_var.get() != "第一个Sheet" else None
        
        self._log("正在加载数据，请稍等...")
        self.root.update_idletasks()
        
        success, msg = self.parser.read_file(file_path, sheet)
        if not success:
            messagebox.showerror("解析失败", msg)
            return
        
        self.df_clean = self.parser.df.copy()
        self._log("数据加载完成，正在调用LLM进行语义分析...")
        self.root.update_idletasks()

        columns = self.parser.get_columns()
        sample = self.parser.get_sample_data(5)
        success, llm_msg = self.llm.semantic_analyze(columns, sample)

        if success:
            try:
                clean_msg = llm_msg.strip()
                if clean_msg.startswith("```"):
                    parts = clean_msg.split("```")
                    clean_msg = parts[1]
                    if clean_msg.startswith("json"):
                        clean_msg = clean_msg[4:]
                self.semantic_result = json.loads(clean_msg.strip())
            except json.JSONDecodeError:
                self.semantic_result = {"原始分析": llm_msg, "建议分析方向": []}

            self._update_semantic_display()

            # 将LLM生成的分析场景描述填入补充说明输入框
            scenario = self.semantic_result.get("分析场景描述", "")
            if scenario:
                self.req_text.delete("1.0", "end")
                self.req_text.insert("1.0", scenario)
            
            self._log("语义分析完成！请勾选分析方向或输入补充说明，然后点击开始分析")
            
            # 在预览区显示语义分析结果摘要
            self._append_to_preview("✅ <b>LLM语义分析完成</b>")
            if "分析目标" in self.semantic_result:
                self._append_to_preview(f"分析目标：{self.semantic_result['分析目标']}")
            if "建议分析方向" in self.semantic_result:
                directions = "、".join(self.semantic_result["建议分析方向"])
                self._append_to_preview(f"建议分析方向：{directions}")
        else:
            messagebox.showwarning("LLM语义分析失败", f"将使用基础分析模式。\n{llm_msg}")
            self.semantic_result = {"建议分析方向": ["描述性统计", "分组排名", "数据质量评估"]}
            self._update_semantic_display()
            self._log("语义分析失败，将使用基础分析模式")
            self._append_to_preview(f"⚠️ LLM语义分析失败：{llm_msg}", is_html=True)

    def _update_semantic_display(self):
        """在GUI中显示语义分析结果，并生成分析方向勾选项"""
        self.sem_text.delete("1.0", "end")

        if "字段含义" in self.semantic_result:
            self.sem_text.insert("end", "【字段含义】\n")
            for k, v in self.semantic_result["字段含义"].items():
                self.sem_text.insert("end", f"  {k}：{v}\n")

        if "分析目标" in self.semantic_result:
            self.sem_text.insert("end", f"\n【分析目标】\n  {self.semantic_result['分析目标']}\n")

        if "重点字段" in self.semantic_result:
            fields = "、".join(self.semantic_result["重点字段"])
            self.sem_text.insert("end", f"\n【重点字段】\n  {fields}\n")

        if "可能的分析维度" in self.semantic_result:
            dims = "、".join(self.semantic_result["可能的分析维度"])
            self.sem_text.insert("end", f"\n【可能的分析维度】\n  {dims}\n")

        if "影响结论的关键要素" in self.semantic_result:
            keys = "、".join(self.semantic_result["影响结论的关键要素"])
            self.sem_text.insert("end", f"\n【影响结论的关键要素】\n  {keys}\n")

        if "分析建议" in self.semantic_result:
            self.sem_text.insert("end", f"\n【分析建议】\n  {self.semantic_result['分析建议']}\n")

        # 显示语义分析区域
        self.sem_frame.pack(fill="x", padx=10, pady=(5, 0))

        # 生成分析方向勾选框（合并建议分析方向 + 可能的分析维度）
        for widget in self.direction_container.winfo_children():
            widget.destroy()
        self.direction_vars.clear()

        directions = list(self.semantic_result.get("建议分析方向", []))
        # 把"可能的分析维度"也作为可勾选的分析方向加入
        dim_map = {
            "地区维度": "分组排名",
            "时间维度": "趋势分析",
            "人员维度": "分组排名",
            "产品维度": "分组排名",
            "渠道维度": "分组排名",
            "客户类型维度": "分组排名",
        }
        for dim in self.semantic_result.get("可能的分析维度", []):
            matched = False
            for key, analysis_type in dim_map.items():
                if key in dim or dim in key:
                    if analysis_type not in directions:
                        directions.append(analysis_type)
                    matched = True
                    break
            if not matched and dim not in directions:
                directions.append(dim)

        if not directions:
            directions = ["描述性统计", "分组排名", "数据质量评估"]

        for d in directions:
            var = tk.BooleanVar(value=True)
            self.direction_vars[d] = var
            cb = ctk.CTkCheckBox(self.direction_container, text=d, variable=var)
            cb.pack(side="left", padx=5, pady=2)

    def _log(self, msg: str):
        """更新状态文字"""
        self.status_label.configure(text=msg)
        self.root.update_idletasks()

    def _set_progress(self, val: float):
        """更新进度条（0-1）"""
        self.progress_bar.set(val)
        self.root.update_idletasks()

    def _start_analysis(self):
        """开始分析（后台线程）"""
        file_path = self.file_path_var.get()
        if not file_path or file_path == "未选择文件":
            messagebox.showwarning("未选择文件", "请先选择一个Excel或CSV文件")
            return

        self.analyze_btn.configure(state="disabled")
        thread = threading.Thread(target=self._analysis_worker, daemon=True)
        thread.start()

    def _analysis_worker(self):
        """分析工作线程（新流程：LLM理解需求 → 按需执行 → 针对性报告）"""
        try:
            self._log("正在分析，请稍等...")
            self._append_to_preview("🔄 <b>开始分析...</b>")
            self.root.update_idletasks()
            
            file_path = self.file_path_var.get()
            sheet = self.sheet_var.get() if self.sheet_var.get() != "第一个Sheet" else None

            # Step1: 解析文件（如果还没解析）
            if self.parser.df is None:
                self._log("正在解析文件...")
                self._append_to_preview("📂 正在解析文件...")
                self._set_progress(0.05)
                success, msg = self.parser.read_file(file_path, sheet)
                if not success:
                    self._log(f"文件解析失败：{msg}")
                    messagebox.showerror("解析失败", msg)
                    return
                self.df_clean = self.parser.df.copy()
            self._set_progress(0.1)

            # Step2: LLM理解用户需求，输出分析方案
            self._log("正在让LLM理解您的分析需求...")
            self._set_progress(0.15)

            # 收集用户勾选的分析方向
            checked_directions = [d for d, var in self.direction_vars.items() if var.get()]
            # 收集自由文本需求
            user_requirement = self.req_text.get("1.0", "end").strip()
            # 如果还是默认提示文字，则视为空
            if "例如" in user_requirement and "哪个地区" in user_requirement:
                user_requirement = ""

            columns = self.parser.get_columns()
            sample = self.parser.get_sample_data(5)
            success, plan_json_str = self.llm.interpret_requirements(
                columns, sample, checked_directions, user_requirement
            )

            # 解析分析方案
            if success:
                try:
                    clean_str = plan_json_str.strip()
                    if clean_str.startswith("```"):
                        parts = clean_str.split("```")
                        clean_str = parts[1]
                        if clean_str.startswith("json"):
                            clean_str = clean_str[4:]
                    self.analysis_plan = json.loads(clean_str.strip())
                except json.JSONDecodeError:
                    self.analysis_plan = {"analyses_to_run": ["描述性统计", "数据质量评估"]}
            else:
                self._log(f"LLM理解需求失败，使用默认方案：{plan_json_str}")
                self.analysis_plan = {"analyses_to_run": ["描述性统计", "数据质量评估"]}

            self._set_progress(0.25)

            # Step3: 按分析方案执行对应分析
            analyses_to_run = self.analysis_plan.get("analyses_to_run", ["描述性统计", "数据质量评估"])
            groupby_cols = self.analysis_plan.get("groupby_cols", [])
            value_col = self.analysis_plan.get("value_col", "")
            date_col = self.analysis_plan.get("date_col", "")
            key_questions = self.analysis_plan.get("key_questions", [])

            self._log(f"分析方案：将执行 {', '.join(analyses_to_run)}...")
            self._set_progress(0.3)

            # 数据质量评估（如需要）
            quality_score = 100
            issues = []
            overview = {}
            if "数据质量评估" in analyses_to_run:
                self._log("正在进行数据质量检查...")
                checker = DataQualityChecker(self.parser.df)
                overview, issues = checker.run_all_checks()
                quality_score = checker.quality_score
                self.cleaning_suggestions = checker.get_quality_summary()
                self.root.after(0, lambda: self._update_cleaning_display(checker.get_cleaning_suggestions()))
                self._set_progress(0.45)

            # 统计分析（按需）
            stats_results = {}
            if any(a in analyses_to_run for a in ["分组排名", "趋势分析", "关键因素", "描述性统计"]):
                self._log("正在进行统计分析...")
                analyzer = StatsAnalyzer(self.df_clean)

                # 如果分析方案指定了分组字段，确保分组排名能正确运行
                # 直接调用 all analysis，让 stats_analyzer 内部自己判断
                # 同时把用户关心的 value_col 传进去（如果有的话）
                date_col_to_use = date_col if date_col and date_col in self.parser.df.columns else ""
                target_col = value_col if value_col and value_col in self.parser.df.columns else ""
                stats_results = analyzer.run_all_analysis(
                    date_col=date_col_to_use,
                    target_col=target_col
                )
                self._set_progress(0.7)

            # Step4: LLM生成针对性报告
            self._log("正在调用LLM生成针对性报告...")
            # 构造传入LLM的统计数据（压缩版，只传关键信息避免超长）
            compressed_stats = self._compress_stats_for_llm(stats_results)
            stats_payload = _convert_for_json({
                "数据概览": overview,
                "质量评分": f"{quality_score}/100",
                "质量问题": issues[:10] if issues else [],  # 只传前10个问题
                "统计分析": compressed_stats,
                "用户问题": key_questions,
                "分析方案": self.analysis_plan
            })
            stats_json = json.dumps(stats_payload, ensure_ascii=False, indent=2)
            print(f"[GUI] 传递给LLM的stats_json长度：{len(stats_json)}字符")
            
            success, report_md = self.llm.generate_report(stats_json, key_questions=key_questions)
            self._set_progress(0.9)

            if not success:
                self._log(f"LLM报告生成失败，使用基础报告")
                print(f"[GUI] LLM报告生成失败，原因：{report_md}")
                print(f"[GUI] 建议检查：1) LM Studio是否运行 2) 模型是否加载 3) max_tokens是否足够")
                report_md = self._generate_basic_report(overview, issues, quality_score, stats_results)

            # Step5: 保存报告
            report_path = self._save_report(file_path, report_md)
            self.report_path = report_path
            self._set_progress(1.0)
            self._log(f"分析完成！报告已保存：{report_path}")

            self.root.after(0, lambda: self._preview_report(report_md))
            self.root.after(0, lambda: self.open_report_btn.configure(state="normal"))

        except Exception as e:
            self._log(f"分析出错：{str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            self.root.after(0, lambda: self.analyze_btn.configure(state="normal"))

    def _update_cleaning_display(self, suggestions: List[Dict]):
        """显示数据清洗选项"""
        for widget in self.clean_container.winfo_children():
            widget.destroy()
        self.clean_vars.clear()

        if not suggestions:
            self.clean_container.pack_forget()
            return

        for i, sug in enumerate(suggestions):
            var = tk.BooleanVar(value=sug.get("默认选中", True))
            self.clean_vars[i] = var
            text = f"{sug['操作']}（{sug['字段']}）- {sug['方法']}"
            cb = ctk.CTkCheckBox(self.clean_container, text=text, variable=var)
            cb.pack(anchor="w", pady=2)

        self.clean_frame.pack(fill="x", padx=10, pady=(5, 0))

    def _execute_cleaning(self):
        """执行数据清洗"""
        selected = []
        for i, var in self.clean_vars.items():
            if var.get():
                selected.append(self.cleaning_suggestions[i])

        if not selected:
            messagebox.showinfo("提示", "请先勾选要执行的清洗操作")
            return

        checker = DataQualityChecker(self.parser.df)
        self.df_clean = checker.execute_cleaning(self.parser.df, selected)
        messagebox.showinfo("清洗完成", f"数据清洗完成！清洗后行数：{len(self.df_clean)}")
        self._log(f"数据清洗完成，当前行数：{len(self.df_clean)}")

    def _compress_stats_for_llm(self, stats_results: Dict) -> Dict:
        """
        压缩统计数据，只保留关键信息，避免传递给LLM的数据过长
        """
        compressed = {}
        
        for section, data in stats_results.items():
            if section == "分组排名":
                # 只保留Top5/Bottom5，而不是Top10/Bottom10
                compressed[section] = {}
                
                # 检查data是否为dict
                if not isinstance(data, dict):
                    compressed[section] = data  # 如果不是dict，直接复制
                    continue
                
                for key, val in data.items():
                    # 检查val是否为dict（有些可能是错误说明字符串）
                    if isinstance(val, dict):
                        compressed_val = val.copy()
                        if "完整排名Top10" in val:
                            compressed_val["完整排名Top5"] = val["完整排名Top10"][:5]
                            del compressed_val["完整排名Top10"]
                        if "完整排名Bottom10" in val:
                            compressed_val["完整排名Bottom5"] = val["完整排名Bottom10"][:5]
                            del compressed_val["完整排名Bottom10"]
                        compressed[section][key] = compressed_val
                    else:
                        # val是字符串或其他非dict类型，直接复制
                        compressed[section][key] = val
            elif section == "相关性分析":
                # 只保留强相关对，删除完整相关矩阵
                if isinstance(data, dict):
                    compressed[section] = {
                        "强相关对": data.get("强相关对", []),
                        "说明": "已省略完整相关矩阵以节省空间"
                    }
                else:
                    compressed[section] = data
            else:
                # 其他部分保持原样
                compressed[section] = data
        
        return compressed

    def _generate_basic_report(self, overview, issues, quality_score, stats_results) -> str:
        """LLM不可用时的基础报告"""
        lines = ["# 数据分析报告\n"]
        lines.append(f"**数据文件**：{overview.get('文件名', 'N/A')}  ")
        lines.append(f"**分析时间**：{pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}  ")
        lines.append(f"**数据规模**：{overview.get('行数', 0)}行 × {overview.get('列数', 0)}列\n")

        lines.append("## 一、数据质量评估\n")
        lines.append(f"质量评分：**{quality_score}/100**\n")
        if issues:
            for issue in issues:
                lines.append(f"- 【{issue['类型']}】{issue['字段']}：{issue['详情']}")
                lines.append(f"  建议：{issue['建议']}")
        else:
            lines.append("- 未发现明显数据质量问题\n")

        if "分组排名" in stats_results:
            lines.append("\n## 二、核心业务结论\n")
            for key, val in stats_results["分组排名"].items():
                lines.append(f"### {key}")
                lines.append(f"- 第一名：{val.get('第一名', 'N/A')}")
                lines.append(f"- 倒数第一名：{val.get('倒数第一名', 'N/A')}")
                lines.append("")

        lines.append("\n---\n*本报告由基础分析引擎生成（LLM报告生成失败）*")
        return "\n".join(lines)

    def _save_report(self, excel_path: str, content: str) -> str:
        """保存报告到Excel同目录"""
        dir_name = os.path.dirname(excel_path)
        base_name = os.path.splitext(os.path.basename(excel_path))[0]
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d")
        report_name = f"{base_name}_分析报告_{timestamp}.md"
        report_path = os.path.join(dir_name, report_name)

        with open(report_path, "w", encoding="utf-8") as f:
            f.write(content)

        return report_path

    def _preview_report(self, content: str):
        """在预览区渲染Markdown报告"""
        self._render_markdown(content)

    def _render_markdown(self, md_text: str):
        """将Markdown文本转换为HTML并用HtmlFrame渲染"""
        try:
            html_body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
        except Exception:
            html_body = f"<pre>{md_text}</pre>"

        styled_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
       margin: 16px; line-height: 1.6; color: #333; }}
h1 {{ color: #1a1a1a; border-bottom: 2px solid #4CAF50;
     padding-bottom: 8px; margin-top: 24px; }}
h2 {{ color: #2E7D32; border-bottom: 1px solid #ccc;
     padding-bottom: 4px; margin-top: 20px; }}
h3 {{ color: #555; margin-top: 16px; }}
table {{ border-collapse: collapse; width: 100%;
        margin: 12px 0; }}
th, td {{ border: 1px solid #ddd; padding: 8px 12px;
            text-align: left; }}
th {{ background-color: #f2f2f2; font-weight: bold; }}
tr:nth-child(even) {{ background-color: #f9f9f9; }}
pre {{ background-color: #f5f5f5; padding: 12px;
      border-radius: 4px; overflow-x: auto; }}
code {{ background-color: #f0f0f0; padding: 2px 5px;
       border-radius: 3px; font-size: 0.9em; }}
blockquote {{ border-left: 4px solid #4CAF50;
              padding-left: 15px; color: #555;
              margin: 10px 0; }}
ul, ol {{ padding-left: 25px; }}
li {{ margin: 4px 0; }}
</style>
</head>
<body>{html_body}</body>
</html>"""
        self.preview_html.load_html(styled_html)
        
        # 同时更新缓存的HTML内容
        self.preview_html_content = styled_html

    def _append_to_preview(self, text: str, is_html: bool = False):
        """
        向预览区追加内容（用于显示LLM对话过程）
        :param text: 要追加的文本
        :param is_html: text是否为HTML格式（True=HTML，False=纯文本会自动转HTML）
        """
        if is_html:
            html_fragment = text
        else:
            # 纯文本转为HTML段落
            html_fragment = f"<p style='margin:8px 0;'>{text}</p>"
        
        # 在</body>前插入新内容
        if "</body>" in self.preview_html_content:
            self.preview_html_content = self.preview_html_content.replace(
                "</body>", f"{html_fragment}</body>"
            )
        else:
            # 如果没有</body>，直接追加
            self.preview_html_content += html_fragment
        
        # 重新加载更新后的HTML
        self.preview_html.load_html(self.preview_html_content)
        self.preview_html.update_idletasks()

    def _reset_preview(self):
        """重置预览区为初始状态"""
        self.preview_html_content = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
       margin: 16px; line-height: 1.6; color: #666; }
</style>
</head>
<body>
<p>请先选择文件并进行分析...</p>
<p style='color:#999; font-size:12px;'>选择文件后，此处将显示LLM分析过程...</p>
</body>
</html>"""
        self.preview_html.load_html(self.preview_html_content)

    def _open_report(self):
        """打开报告文件"""
        if self.report_path and os.path.exists(self.report_path):
            os.startfile(self.report_path)
        else:
            messagebox.showwarning("文件不存在", "报告文件不存在，请重新分析")

    def run(self):
        """启动GUI主循环"""
        self.root.mainloop()


if __name__ == "__main__":
    app = ExcelAnalyzerGUI()
    app.run()

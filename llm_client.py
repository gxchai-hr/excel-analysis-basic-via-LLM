"""
LLM客户端模块 - 负责与LM Studio API通信
支持手动配置API地址、模型名称、温度、Token限制等参数
配置会持久化保存到用户目录
"""

import requests
import json
from typing import Optional, Dict, Any
import os


class LLMClient:
    """LM Studio API客户端（OpenAI兼容格式）"""

    CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".excel_analyzer")
    CONFIG_FILE = os.path.join(CONFIG_DIR, "llm_config.json")

    def __init__(self):
        # 先设默认值
        self.api_url = "http://localhost:1234/v1/chat/completions"
        self.model_name = ""
        self.temperature = 0.3
        self.max_tokens = 4096  # 增加默认值，生成长报告需要更多token
        self.timeout = 120  # 增加默认超时时间
        self.api_key = "lm-studio"  # LM Studio默认不需要真实key

        # 尝试加载已保存的配置
        self.load_config()

    def load_config(self):
        """从配置文件加载LLM配置"""
        if not os.path.exists(self.CONFIG_FILE):
            return

        try:
            with open(self.CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                self.api_url = config.get("api_url", self.api_url)
                self.model_name = config.get("model_name", self.model_name)
                self.api_key = config.get("api_key", self.api_key)
                self.temperature = config.get("temperature", self.temperature)
                self.max_tokens = config.get("max_tokens", self.max_tokens)
                self.timeout = config.get("timeout", self.timeout)
        except Exception:
            # 配置文件损坏，使用默认值
            pass

    def save_config(self):
        """将当前配置保存到配置文件"""
        os.makedirs(self.CONFIG_DIR, exist_ok=True)

        config = {
            "api_url": self.api_url,
            "model_name": self.model_name,
            "api_key": self.api_key,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout
        }

        with open(self.CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    def update_config(self, api_url: str, model_name: str, api_key: str = "",
                     temperature: float = 0.3, max_tokens: int = 4096, timeout: int = 120):
        """更新LLM配置（内存）"""
        self.api_url = api_url
        self.model_name = model_name
        if api_key:
            self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    def test_connection(self) -> tuple[bool, str]:
        """
        测试API连接
        :return: (是否成功, 消息)
        """
        try:
            payload = {
                "model": self.model_name if self.model_name else "test",
                "messages": [{"role": "user", "content": "你好"}],
                "temperature": self.temperature,
                "max_tokens": 50
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            resp = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=10
            )
            if resp.status_code == 200:
                return True, "连接成功！"
            else:
                return False, f"API返回错误：{resp.status_code} - {resp.text[:200]}"
        except requests.exceptions.ConnectionError:
            return False, "无法连接到LM Studio，请确认LM Studio已启动且API服务已开启"
        except Exception as e:
            return False, f"连接失败：{str(e)}"

    def chat(self, system_prompt: str, user_message: str) -> tuple[bool, str]:
        """
        发送对话请求到LLM
        :param system_prompt: 系统提示词
        :param user_message: 用户消息
        :return: (是否成功, 响应内容或错误信息)
        """
        try:
            payload = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "temperature": self.temperature,
                "max_tokens": self.max_tokens
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            print(f"[LLM] 正在调用generate_report，timeout={self.timeout}秒，max_tokens={self.max_tokens}")
            print(f"[LLM] user_message长度：{len(user_message)}字符")
            resp = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                print(f"[LLM] generate_report成功，返回内容长度：{len(content)}字符")
                return True, content
            else:
                error_msg = f"API错误 {resp.status_code}：{resp.text[:500]}"
                print(f"[LLM] generate_report失败：{error_msg}")
                return False, error_msg
        except requests.exceptions.Timeout:
            error_msg = f"请求超时（{self.timeout}秒），请尝试增大超时时间或换用更快的模型"
            print(f"[LLM] generate_report超时：{error_msg}")
            return False, error_msg
        except Exception as e:
            error_msg = f"请求失败：{str(e)}"
            print(f"[LLM] generate_report异常：{error_msg}")
            import traceback
            traceback.print_exc()
            return False, error_msg

    def semantic_analyze(self, columns: list, sample_data: str) -> tuple[bool, str]:
        """
        语义分析：让LLM理解字段含义、分析目标，并建议分析方向
        增强版：让LLM主动设想分析维度和关键要素
        """
        system_prompt = """你是一个资深数据分析专家。用户会提供Excel数据的字段名和样本数据，
请你从业务角度深度理解这份数据，并输出以下内容：

1. 「字段含义」：解释每个字段的业务含义
2. 「分析目标」：推断这份数据最可能的分析目标（如销售分析、用户分析、运营分析等）
3. 「重点字段」：建议重点分析哪些字段，并说明理由
4. 「可能的分析维度」：***重点*** 设想可以从哪些维度分析这份数据。
   例如：地区维度、时间维度、人员维度、产品维度、渠道维度、客户类型维度等。
   要结合字段特征思考，不要照搬选项。输出字符串数组。
5. 「影响结论的关键要素」：***重点*** 识别哪些字段的数值变化可能对业务结论产生重大影响。
   例如：销售额、利润率、增长率等。输出字符串数组。
6. 「分析场景描述」：***重点*** 用自然语言写一段分析建议，直接可作为"补充说明"的内容。
   要具体、可操作，覆盖分布、趋势、对比等维度。
   例如：
   "请帮我从以下维度分析：
   1. 分布特征：各维度的数值分布是否均匀？是否存在极端值？
   2. 地区维度：哪个地区销量最好？哪个最差？地区间差距有多大？
   3. 销售员维度：哪位销售员业绩最强？是否存在明显梯队？
   4. 时间趋势：销量是否有季节性波动？哪个月份/季度表现最好？
   5. 异常识别：是否存在异常订单或异常客户？"
   这段描述会被直接填入用户的补充说明输入框，用户可在此基础修改。
7. 「分析建议」：整体分析建议（结合分析维度和关键要素，给出有针对性的建议）
8. 「建议分析方向」：从以下选项中选（可多选）：分组排名，趋势分析，关键因素，异常识别，数据质量评估

请用如下JSON格式返回（不要输出```json标记）：
{
  "字段含义": {"字段名": "含义说明"},
  "分析目标": "推断的分析目标",
  "重点字段": ["字段1", "字段2"],
  "可能的分析维度": ["地区维度", "时间维度", "销售员维度"],
  "影响结论的关键要素": ["销售额", "增长率"],
  "分析场景描述": "请帮我从以下维度分析：\n1. 分布特征：...\n2. 地区维度：...",
  "分析建议": "整体分析建议（要结合分析维度和关键要素）",
  "建议分析方向": ["分组排名", "趋势分析"]
}"""
        user_message = f"字段列表：{columns}\n\n样本数据（前5行）：\n{sample_data}"
        return self.chat(system_prompt, user_message)

    def interpret_requirements(self, columns: list, sample_data: str,
                               checked_directions: list, free_text: str) -> tuple[bool, str]:
        """
        LLM理解用户分析需求，输出分析方案（JSON）
        返回的分析方案会告诉程序需要运行哪些分析、用哪些字段
        """
        system_prompt = """你是一个数据分析专家。用户会提供：
1. 数据的字段列表和样本数据
2. LLM建议的分析方向（用户已勾选）
3. 用户的自由文本需求

请你理解用户需求，输出一个JSON格式的分析方案，包括：
- analyses_to_run: 需要运行的分析类型列表（从以下选：描述性统计，分组排名，趋势分析，关键因素，异常识别，数据质量评估）
- groupby_cols: 需要分组的字段列表（从分类字段中选择，用于回答"哪个XX最好"）
- value_col: 需要汇总的数值字段（从数值字段中选择，如销售额）
- date_col: 日期字段名（如果有，用于趋势分析；没有则填空字符串）
- key_questions: 用户最关心的业务问题列表（用自然语言描述，将在报告中重点回答）

请根据用户需求，只选择必要的分析类型，不要贪多。
如果用户的自由文本需求为空，则根据勾选的分析方向来决定。

请用如下JSON格式返回（不要输出```json标记）：
{
  "analyses_to_run": ["分组排名", "趋势分析", "数据质量评估"],
  "groupby_cols": ["Sales_Rep_Name", "Postcode"],
  "value_col": "Value",
  "date_col": "Year",
  "key_questions": ["哪个销售员最强", "哪个地区销量最好"]
}"""
        checked_str = "，".join(checked_directions) if checked_directions else "（无）"
        user_message = f"""字段列表：{columns}
样本数据：
{sample_data}

LLM建议的分析方向（用户已勾选）：{checked_str}
用户的自由文本需求：{free_text if free_text.strip() else "（无）"}

请根据以上信息，理解用户需求，输出分析方案JSON。"""
        return self.chat(system_prompt, user_message)

    def suggest_cleaning(self, quality_issues: str) -> tuple[bool, str]:
        """
        数据清洗建议：让LLM根据质量问题给出清洗建议
        """
        system_prompt = """你是一个数据清洗专家。用户会提供数据质量检查结果，
请你针对每个问题给出清洗建议，包括：
1. 是否需要处理
2. 推荐的处理方式（删除/填充/修正/保留）
3. 注意事项

请用如下JSON格式返回（不要输出```json标记）：
{
  "清洗建议": [
    {"问题": "xxx", "建议操作": "删除/填充/修正/保留", "理由": "xxx"}
  ],
  "执行优先级": "高/中/低"
}"""
        user_message = f"数据质量问题：\n{quality_issues}"
        return self.chat(system_prompt, user_message)

    def generate_report(self, stats_json: str, key_questions: list = None) -> tuple[bool, str]:
        """
        报告润色：让LLM将统计结果整理为Markdown报告
        :param key_questions: 用户关心的业务问题列表，报告中重点回答
        """
        key_q_part = ""
        if key_questions:
            q_str = "、".join(key_questions)
            key_q_part = f"\n\n【重点】用户最关心的问题：{q_str}\n请在报告中重点回答这些问题，给出明确结论。"

        system_prompt = f"""你是一个商业数据分析师。用户会提供数据分析的统计结果，
请你将其整理为一份专业、可操作的Markdown分析报告。

【核心要求】***** 每个分析维度都必须包含两部分 ***
  第一部分：文字结论（2-5句，用自然语言描述发现、对比、差距）
  第二部分：佐证表格（用Markdown表格展示关键数据，不要只列第一名/最后一名）

【各维度具体要求】
1. 「分组排名」维度：
   - 文字结论：描述分布特征（是否均匀？有无明显头部/长尾？差距倍数？梯队情况？），
     并结合"完整排名Top10"和"完整排名Bottom10"数据写结论
   - 佐证表格：必须输出Markdown表格，包含：组别、总和、均值、样本量
     （用"完整排名Top10"和"完整排名Bottom10"的数据渲染表格）

2. 「趋势分析」维度：
   - 文字结论：描述趋势方向、变化幅度、是否显著、转折点
   - 佐证表格：输出各时间点的数值表格

3. 「分布分析」维度：
   - 文字结论：描述各数值字段的分布形态（正态/偏态？极端值情况？）
   - 佐证表格：输出各字段的偏度、峰度、分布形态表格

4. 「关键因素」维度：
   - 文字结论：描述哪些因素对目标字段影响最大，关系方向如何，影响程度
   - 佐证表格：输出影响因素表格（字段、影响度、关系方向）

5. 「数据质量评估」维度：
   - 文字结论：描述整体数据质量、主要问题、风险等级、评分
   - 佐证表格：输出质量问题清单表格（类型、字段、详情、建议）

【重要指令】
- 用户最关心的问题必须在报告中重点回答，每个问题都要有结论+佐证表格{key_q_part}
- 不要只写"第一名是X，最后一名是Y"，要写分布特征、差距分析、业务含义
- 每个Markdown表格前必须有文字结论，表格后可有简要解读
- 表格用标准Markdown格式：| 列1 | 列2 |... |
  |---|---|... |

报告结构：
# 数据分析报告

## 一、执行摘要
（3-5句，概括最核心的发现，必须提及关键差距和分布特征）

## 二、数据概览
（数据规模、时间范围等）

## 三、数据质量评估
（文字结论 + 质量问题表格）

## 四、分布特征分析
（文字结论 + 分布形态表格）

## 五、核心业务结论（最重要！）
### 5.1 排名与对比分析
（文字结论：描述各维度的分布特征、头部/尾部差距、梯队情况）
（佐证表格：每个排名维度都输出Top10/Bottom10表格）
### 5.2 趋势分析（如有）
（文字结论 + 趋势数据表格）

## 六、关键影响因素
（文字结论 + 影响因素表格）

## 七、异常识别（如有）
（文字结论 + 异常清单表格）

## 八、深入洞察
（结合业务场景，解释"为什么"某些组表现好/差）

## 九、建议行动
1. 立即行动（针对最差组）
2. 短期优化（巩固最强组优势）
3. 长期规划

要求：
- 语言简洁专业，避免技术术语
- 每个发现都要有数据支撑（文字+表格）
- 建议要具体可操作
- 总篇幅控制在1500-2500字"""
        user_message = f"统计分析结果：\n{stats_json}"
        return self.chat(system_prompt, user_message)

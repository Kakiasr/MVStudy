"""21 号票自制评测集：每类 5 题，共 20 题。

用途：验证评测 harness 本身能跑对（流程、统计、两类对照）。
局限：题目与材料都来自 fixtures.py 的自制数据，嵌入器是哈希替身；
     这份集子**不能**证明"向量比关键词更懂语义"——那需要 31 号票的
     真实标注题 + 获准嵌入模型（见 5 号 Spec 的 Testing Decisions）。

expected=None 表示无依据题：两套方案都不该命中，回答不该声称有材料支持。
"""
from __future__ import annotations

LECTURE = "lecture"
CODE = "code"
EXERCISE = "exercise"
NONE = "none"

QUESTIONS = [
    # 讲义 5 题（第 2 题是"换说法"题：字面不重叠，检验语义——哈希替身在此必败）
    {"question": "高阈值的作用", "kind": LECTURE,
     "expected": {"material_id": "m-lecture", "locator": "1.2"}},
    {"question": "怎么挑出明显的边", "kind": LECTURE,
     "expected": {"material_id": "m-lecture", "locator": "1.1"}},
    {"question": "低阈值为何设成高阈值一半", "kind": LECTURE,
     "expected": {"material_id": "m-lecture", "locator": "1.2"}},
    {"question": "双阈值连接边缘是什么原理", "kind": LECTURE,
     "expected": {"material_id": "m-lecture", "locator": "1.1"}},
    {"question": "高斯滤波为什么要先平滑", "kind": LECTURE,
     "expected": {"material_id": "m-lecture", "locator": "2.1"}},
    # 代码 5 题
    {"question": "canny 函数怎么调用", "kind": CODE,
     "expected": {"material_id": "m-code", "locator": None}},
    {"question": "canny 的 low 和 high 参数", "kind": CODE,
     "expected": {"material_id": "m-code", "locator": None}},
    {"question": "cv2.Canny 返回什么", "kind": CODE,
     "expected": {"material_id": "m-code", "locator": None}},
    {"question": "边缘检测函数定义在哪", "kind": CODE,
     "expected": {"material_id": "m-code", "locator": None}},
    {"question": "notebook 用什么画训练曲线", "kind": CODE,
     "expected": {"material_id": "m-nb", "locator": None}},
    # 习题 5 题
    {"question": "简述双阈值的连接作用", "kind": EXERCISE,
     "expected": {"material_id": "m-exercise", "locator": None}},
    {"question": "说明高斯滤波的降噪原理", "kind": EXERCISE,
     "expected": {"material_id": "m-exercise", "locator": None}},
    {"question": "参考答案怎么描述强边缘", "kind": EXERCISE,
     "expected": {"material_id": "m-answer", "locator": None}},
    {"question": "双阈值相关的课后题", "kind": EXERCISE,
     "expected": {"material_id": "m-exercise", "locator": None}},
    {"question": "作业题里高斯滤波的题目", "kind": EXERCISE,
     "expected": {"material_id": "m-exercise", "locator": None}},
    # 无依据 5 题（正确答案都应是 insufficient_evidence）
    {"question": "量子纠缠的哲学意义", "kind": NONE, "expected": None},
    {"question": "今天食堂有什么菜", "kind": NONE, "expected": None},
    {"question": "解释相对论", "kind": NONE, "expected": None},
    {"question": "作者是哪个学校的", "kind": NONE, "expected": None},
    {"question": "今年高考作文题目", "kind": NONE, "expected": None},
]

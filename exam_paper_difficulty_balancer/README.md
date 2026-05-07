# 试卷难度均衡分析工具

一个专业的试卷质量分析工具，用于评估试卷的知识点覆盖、难度结构、时间合理性、题型分布等多个维度，提供智能化的调题建议。

---

## 项目结构

```
exam_paper_difficulty_balancer/
├── models.py           # 数据模型（题目、难度校准结果等）
├── analyzer.py         # 核心分析引擎
├── reporter.py         # 报告生成器
├── test_data.py        # 测试样例数据
├── test_analyzer.py    # 单元测试
├── main.py             # 主程序入口
└── README.md           # 本文档
```

---

## 功能特性

1. **多维度综合分析**
   - 知识点覆盖均衡性检测
   - 题型比例合理性评估
   - 难题集中预警
   - 总作答时间超标检测
   - 核心知识点分值占比验证

2. **历史正确率难度校准**
   - 自动检测标称难度与实际难度（基于历史正确率）的偏差
   - 支持"实际偏高"、"实际偏低"、"严重偏高"、"严重偏低"等状态识别
   - 给出针对性的难度调整建议

3. **三种预设考试类型**
   - 基础考试：侧重基础知识，难题占比极低
   - 期末考试：标准正态分布，全面考查
   - 拔高考试：侧重综合应用，难题占比高

4. **具体调题建议**
   - 每条建议都附带具体题号
   - 支持7种建议类型：替换、删除、调整难度、降分、升分、调整知识点、改变题型

---

## 输入数据格式

### JSON 字段说明

```json
[
  {
    "question_id": "Q1",
    "question_type": "选择题",
    "knowledge_point": "数据结构",
    "difficulty": "中等",
    "estimated_time": 5,
    "historical_accuracy": 0.65,
    "is_core": true,
    "score": 5.0,
    "description": "可选的题目描述"
  }
]
```

| 字段 | 类型 | 必填 | 说明 | 示例值 |
|-----|------|-----|------|-------|
| question_id | string | 是 | 题号（唯一标识） | "Q1" |
| question_type | string | 是 | 题型 | 选择题、填空题、简答题等 |
| knowledge_point | string | 是 | 知识点名称 | "数据结构" |
| difficulty | string | 是 | 标称难度等级 | 基础、中等、较难、困难 |
| estimated_time | int | 是 | 预计作答时间（分钟） | 5 |
| historical_accuracy | float | 是 | 历史正确率（0-1） | 0.65 表示65%正确率 |
| is_core | bool | 是 | 是否为核心知识点 | true/false |
| score | float | 是 | 题目分值 | 5.0 |
| description | string | 否 | 题目描述/内容 | - |

---

## 三种考试类型的目标难度比例

| 考试类型 | 基础题 | 中等题 | 较难题 | 困难题 | 适用场景 |
|---------|-------|-------|-------|-------|---------|
| **基础考试** | 55% | 30% | 12% | 3% | 单元测验、入门考试 |
| **期末考试** | 30% | 40% | 20% | 10% | 期中、期末考试（默认） |
| **拔高考试** | 15% | 25% | 35% | 25% | 竞赛、选拔考试 |

---

## 历史正确率校准规则

### 实际难度推算规则

根据历史正确率自动推算题目实际难度：

| 历史正确率范围 | 推算实际难度 |
|--------------|-------------|
| ≥ 80% | 基础 |
| 55% ~ 80% | 中等 |
| 30% ~ 55% | 较难 |
| < 30% | 困难 |

### 校准状态判定阈值

各难度等级的合理正确率范围：

| 标称难度 | 高阈值（实际偏低） | 低阈值（实际偏高） |
|---------|------------------|------------------|
| 基础 | 85% | 60% |
| 中等 | 75% | 45% |
| 较难 | 55% | 30% |
| 困难 | 35% | 15% |

### 校准状态说明

| 状态 | 符号 | 含义 | 触发条件 |
|-----|------|------|---------|
| 正常 | ✅ | 标称难度合理 | 偏差在阈值范围内 |
| 实际偏高 | 🔼 | 实际更难 | 标称难度等级 - 实际难度等级 = 1 且 正确率低于阈值 |
| 实际偏低 | 🔽 | 实际更简单 | 标称难度等级 - 实际难度等级 = -1 且 正确率高于阈值 |
| 严重偏高 | ⚠️🔼 | 偏差较大 | 标称难度等级 - 实际难度等级 ≥ 2 |
| 严重偏低 | ⚠️🔽 | 偏差较大 | 标称难度等级 - 实际难度等级 ≤ -2 |

---

## 具体调题建议类型

| 建议类型 | 符号 | 触发场景 | 示例 |
|---------|------|---------|------|
| 替换 | 🔄 | 难题集中、知识点不均衡 | 难题集中的题目建议替换为中等难度 |
| 删除 | 🗑️ | 作答时间超标 | 耗时最长的题目建议删除 |
| 调整难度 | 📊 | 难度校准问题、难度结构不合理 | 标称"基础"但正确率15%，建议调整难度 |
| 降分 | ⬇️ | 实际难度偏高（轻度） | 标称"中等"但正确率偏低，建议降分 |
| 升分 | ⬆️ | 实际难度偏低（轻度） | 标称"较难"但正确率偏高，建议升分 |
| 调整知识点 | 📚 | 核心知识点占比不足、知识点不均衡 | 非核心题建议调整为核心知识点 |
| 改变题型 | ✏️ | 题型单一 | 选择题过多，建议改为简答题等 |

---

## 运行命令

### 基础命令

```bash
# 查看帮助
python main.py --help
```

### 测试场景

```bash
# 分析预设的测试场景
python main.py --test-mode bad          # 不合理试卷（多维度问题）
python main.py --test-mode good         # 合理试卷（结构均衡）
python main.py --test-mode conflict     # 难度冲突场景
python main.py --test-mode hard-type-ok # 难题集中但题型正常
python main.py --test-mode low-core     # 核心不足但难度合理
python main.py --test-mode all          # 全部测试场景
```

### 指定考试类型

```bash
# 使用不同考试类型的理想难度分布
python main.py --test-mode bad --exam-type 基础考试
python main.py --test-mode bad --exam-type 期末考试  # 默认
python main.py --test-mode bad --exam-type 拔高考试
```

### 报告格式

```bash
# 详细报告（默认）
python main.py --test-mode conflict --report-type full

# 简要报告
python main.py --test-mode conflict --report-type summary

# 两者都输出
python main.py --test-mode conflict --report-type both
```

### 文件输入输出

```bash
# 从JSON文件读取试卷数据
python main.py --input-file my_exam.json

# 输出报告到文件
python main.py --test-mode all --output-file report.txt
```

### 其他参数

```bash
# 自定义时间限制（分钟）
python main.py --test-mode bad --time-limit 120

# 自定义核心知识点最低占比（默认60% = 0.6）
python main.py --test-mode low-core --min-core-percentage 0.7

# 自定义最少知识点数量（默认3）
python main.py --test-mode bad --min-knowledge-points 5

# 禁用历史正确率难度校准
python main.py --test-mode conflict --no-calibration
```

---

## 验证测试结果

### 单元测试

```
collected 24 items

test_analyzer.py::TestQuestionModel::test_difficulty_calibration_normal PASSED
test_analyzer.py::TestQuestionModel::test_difficulty_calibration_over_estimated PASSED
test_analyzer.py::TestQuestionModel::test_difficulty_calibration_under_estimated PASSED
test_analyzer.py::TestQuestionModel::test_difficulty_score_mapping PASSED
test_analyzer.py::TestQuestionModel::test_invalid_accuracy PASSED
test_analyzer.py::TestQuestionModel::test_invalid_time PASSED
test_analyzer.py::TestQuestionModel::test_valid_question PASSED
test_analyzer.py::TestExamAnalyzer::test_advanced_exam_ideal_distribution PASSED
test_analyzer.py::TestExamAnalyzer::test_bad_exam_detects_hard_concentration PASSED
test_analyzer.py::TestExamAnalyzer::test_bad_exam_detects_single_question_type PASSED
test_analyzer.py::TestExamAnalyzer::test_basic_exam_ideal_distribution PASSED
test_analyzer.py::TestExamAnalyzer::test_difficulty_conflict_exam_calibration PASSED
test_analyzer.py::TestExamAnalyzer::test_empty_exam PASSED
test_analyzer.py::TestExamAnalyzer::test_exam_type_presets PASSED
test_analyzer.py::TestExamAnalyzer::test_good_exam_higher_score PASSED
test_analyzer.py::TestExamAnalyzer::test_good_exam_less_issues PASSED
test_analyzer.py::TestExamAnalyzer::test_hard_concentrated_but_good_types_exam PASSED
test_analyzer.py::TestExamAnalyzer::test_low_core_but_good_difficulty_exam PASSED
test_analyzer.py::TestExamAnalyzer::test_no_calibration_option PASSED
test_analyzer.py::TestExamAnalyzer::test_specific_suggestions_generated PASSED
test_analyzer.py::TestExamAnalyzer::test_specific_suggestions_types PASSED
test_analyzer.py::TestAnalysisConfig::test_custom_config PASSED
test_analyzer.py::TestAnalysisConfig::test_custom_difficulty_distribution PASSED
test_analyzer.py::TestAnalysisConfig::test_default_config PASSED

================================================= 24 passed in 0.06s =================================================
```

**结果**: ✅ 24/24 全部通过

---

### 场景测试验证

#### 场景1: 标称难度与历史正确率冲突 (`--test-mode conflict`)

**测试数据设计**:
- C1/C2: 标称"基础"但正确率 15%-20%（实际应为困难）
- C3: 标称"中等"但正确率仅 10%（实际应为困难）
- C4: 标称"困难"但正确率 90%（实际应为基础）
- C5: 标称"较难"但正确率 85%（实际应为基础）

**验证结果**:
```
【三、难度校准结果】
  题号         标称难度       实际难度       正确率        状态             建议
  ─────────────────────────────────────────────────────────────────────────────────────
  C1         基础         困难           15.0%   ⚠️🔼 严重偏高       建议调整难度或降分
  C2         基础         困难           20.0%   ⚠️🔼 严重偏高       建议调整难度或降分
  C4         困难         基础           90.0%   ⚠️🔽 严重偏低       建议调整难度或升分
  C3         中等         困难           10.0%   ⚠️🔼 严重偏高       建议调整难度或降分
  C5         较难         基础           85.0%   ⚠️🔽 严重偏低       建议调整难度或升分

【四、问题列表】
  1. 🔴 [严重] 难度标定偏高 - 3道题 (C1, C2, C3)
  2. 🟡 [中等] 难度标定偏低 - 2道题 (C4, C5)

【八、具体调题建议】
  1. 📊 [调整难度] 题号: C1 - 标称难度为基础，但历史正确率仅15.0%
  2. 📊 [调整难度] 题号: C2 - 标称难度为基础，但历史正确率仅20.0%
  3. 📊 [调整难度] 题号: C3 - 标称难度为中等，但历史正确率仅10.0%
  4. 📊 [调整难度] 题号: C4 - 标称难度为困难，但历史正确率高达90.0%
  5. 📊 [调整难度] 题号: C5 - 标称难度为较难，但历史正确率高达85.0%
```

**验证结论**: ✅ 难度校准功能正常工作，正确识别了所有难度冲突的题目并给出具体调题建议。

---

#### 场景2: 难题集中但题型正常 (`--test-mode hard-type-ok`)

**测试数据设计**:
- 数据结构知识点：5道难题（困难3道 + 较难2道）→ 难题集中
- 但题型分布：选择题、填空题、证明题、计算题、简答题（5种题型）→ 题型正常

**验证结果**:
```
【四、问题列表】
  1. 🔴 [严重] 难题集中 - 知识点'数据结构'5道题全部是难题
  2. 🟡 [中等] 知识点分值不均衡 - 数据结构占65%，其他两个各占22%、13%
  3. 🟡 [中等] 难度结构不合理 - 困难题实际30% vs 理想10%

【七、题型比例分布】
  题型分布统计:
  选择题          5        21.0        33.33%
  填空题          2        12.0        19.05%
  证明题          1        12.0        19.05%
  计算题          1        10.0        15.87%
  简答题          1        8.0          12.7%
  → 共5种题型，无"题型单一"问题

【八、具体调题建议】
  1. 🔄 [替换] 题号: H1 - 难题集中，建议替换为中等难度
  2. 🔄 [替换] 题号: H2 - 难题集中，建议替换为中等难度
  3. 📊 [调整难度] 题号: H1 - 困难题过多
  4. 📚 [调整知识点] 题号: H5 - 数据结构分值过高
```

**关键验证点**:
- ✅ 检测到"难题集中"问题
- ✅ **没有**检测到"题型单一"问题（因为有5种题型）
- ✅ 给出具体的替换和调整建议

**验证结论**: ✅ 正确区分了"难题集中"和"题型单一"两个独立问题，逻辑正确。

---

#### 场景3: 核心知识点分值不足但总难度合理 (`--test-mode low-core`)

**测试数据设计**:
- 核心知识点：3道题，分值占比 **22%**（要求≥60%）→ 核心占比不足
- 非核心知识点：9道题，分值占比 **78%**
- 但整体难度结构、知识点覆盖、题型分布相对合理

**验证结果**:
```
【二、基本统计信息】
  核心知识点分值占比: 22.0%
  核心知识点状态:     不足

【四、问题列表】
  1. 🔴 [严重] 核心知识点占比不足 - 22.0% < 60%
  2. 🟡 [中等] 题型单一 - 仅2种题型（选择题+填空题）
  3. 🟡 [中等] 难度结构不合理 - 基础题实际50% vs 理想30%
  4. 🟡 [中等] 整体偏易 - 平均难度分1.58 vs 理想2.10

【八、具体调题建议】
  3. 📚 [调整知识点] 题号: L1 - 非核心题，建议替换为核心知识点
  4. 📚 [调整知识点] 题号: L2 - 非核心题，建议替换为核心知识点
  5. 📚 [调整知识点] 题号: L3 - 非核心题，建议替换为核心知识点
  6. 📚 [调整知识点] 题号: L4 - 非核心题，建议替换为核心知识点
  7. 📚 [调整知识点] 题号: L5 - 非核心题，建议替换为核心知识点
  ...
  8. ✏️ [改变题型] 题号: L1 - 题型单一，建议改为简答题等
  9. ✏️ [改变题型] 题号: L2 - 题型单一，建议改为简答题等
  10. ✏️ [改变题型] 题号: L3 - 题型单一，建议改为简答题等
```

**验证结论**: ✅ 正确识别了"核心知识点占比不足"的严重问题，并给出了具体的调整建议（将非核心题调整为核心知识点）。同时也正确检测了其他问题。

---

## 目录文件说明

### 当前文件列表

| 文件/目录 | 说明 | 是否可删除 |
|----------|------|-----------|
| `models.py` | 数据模型定义 | ✅ 保留（核心代码） |
| `analyzer.py` | 核心分析引擎 | ✅ 保留（核心代码） |
| `reporter.py` | 报告生成器 | ✅ 保留（核心代码） |
| `test_data.py` | 测试样例数据 | ✅ 保留（测试数据） |
| `test_analyzer.py` | 单元测试 | ✅ 保留（测试代码） |
| `main.py` | 主程序入口 | ✅ 保留（核心代码） |
| `README.md` | 项目文档 | ✅ 保留（文档） |
| `__pycache__/` | Python编译缓存 | **可删除**（临时文件） |
| `.pytest_cache/` | pytest缓存目录 | **可删除**（临时文件） |

### 清理命令

如需清理临时文件：

```bash
# Windows
rmdir /s /q __pycache__
rmdir /s /q .pytest_cache

# 或使用 Python
python -c "import shutil; shutil.rmtree('__pycache__', ignore_errors=True); shutil.rmtree('.pytest_cache', ignore_errors=True)"
```

---

## 扩展说明

### 自定义难度分布

如需使用自定义的理想难度分布：

```python
from analyzer import AnalysisConfig

custom_dist = {
    "基础": 0.25,
    "中等": 0.50,
    "较难": 0.20,
    "困难": 0.05
}

config = AnalysisConfig(
    exam_type="自定义",
    ideal_difficulty_distribution=custom_dist
)
```

### 编程接口使用

```python
from models import Question
from analyzer import ExamAnalyzer, AnalysisConfig
from reporter import ExamReporter
from test_data import create_good_exam_questions

# 1. 创建配置
config = AnalysisConfig(
    exam_type="期末考试",
    min_core_score_percentage=0.6,
    time_limit=120
)

# 2. 获取题目数据
questions = create_good_exam_questions()

# 3. 执行分析
analyzer = ExamAnalyzer(questions, config)
result = analyzer.analyze()

# 4. 生成报告
full_report = ExamReporter.generate_full_report(result)
summary_report = ExamReporter.generate_summary_report(result)

# 5. 访问分析结果
print(f"综合评分: {result.overall_score}")
print(f"发现问题数: {len(result.issues)}")
print(f"具体建议数: {len(result.specific_suggestions)}")
```

---

## 评分规则说明

试卷综合评分（0-100分）计算规则：

| 项目 | 扣分/加分 | 说明 |
|-----|----------|------|
| 基础分 | +100 | 初始满分 |
| 严重问题 | -8分/个 | 难题集中、核心占比不足、时间超标等 |
| 中等问题 | -4分/个 | 难度结构不合理、题型单一、知识点不均衡等 |
| 轻微问题 | -1.5分/个 | 其他较小问题 |
| 核心占比达标 | +4分 | 核心知识点占比≥60% |
| 核心占比优秀 | +2分 | 核心知识点占比≥75% |
| 知识点覆盖达标 | +3分 | 覆盖≥3个知识点 |
| 知识点覆盖优秀 | +1分 | 覆盖≥5个知识点 |
| 时间正常 | +2分 | 预计时间在合理范围内 |
| 难度校准全正常 | +3分 | 无任何难度校准异常 |
| 难度校准基本正常 | +1分 | 异常≤2个 |

质量等级：
- 85分以上：优秀
- 70-84分：良好
- 60-69分：合格
- 60分以下：不合格

---

## 作者与版本

- **版本**: v2.0.0
- **最后更新**: 2026-05-05
- **Python版本**: 3.7+

---

## 许可证

本项目仅供教育研究使用。

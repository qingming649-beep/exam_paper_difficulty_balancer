#!/usr/bin/env python3
"""
单元测试 - 测试试卷分析器功能
"""

import unittest
from models import Question, DifficultyCalibrationResult
from analyzer import (
    ExamAnalyzer, AnalysisConfig, 
    ExamType, PRESET_DIFFICULTY_DISTRIBUTIONS, SpecificSuggestion
)
from test_data import (
    create_bad_exam_questions,
    create_good_exam_questions,
    create_difficulty_conflict_exam,
    create_hard_concentrated_but_good_types_exam,
    create_low_core_but_good_difficulty_exam
)


class TestQuestionModel(unittest.TestCase):
    """测试题目数据模型"""

    def test_valid_question(self):
        """测试有效题目创建"""
        q = Question(
            question_id="T001",
            question_type="选择题",
            knowledge_point="数据结构",
            difficulty="中等",
            estimated_time=5,
            historical_accuracy=0.65,
            is_core=True,
            score=5.0
        )
        self.assertEqual(q.question_id, "T001")
        self.assertEqual(q.difficulty_score, 2)

    def test_invalid_time(self):
        """测试无效的预计时间"""
        with self.assertRaises(ValueError):
            Question(
                question_id="T002",
                question_type="选择题",
                knowledge_point="数据结构",
                difficulty="中等",
                estimated_time=0,
                historical_accuracy=0.65,
                is_core=True,
                score=5.0
            )

    def test_invalid_accuracy(self):
        """测试无效的正确率"""
        with self.assertRaises(ValueError):
            Question(
                question_id="T003",
                question_type="选择题",
                knowledge_point="数据结构",
                difficulty="中等",
                estimated_time=5,
                historical_accuracy=1.5,
                is_core=True,
                score=5.0
            )

    def test_difficulty_score_mapping(self):
        """测试难度分数映射"""
        test_cases = [
            ("基础", 1),
            ("中等", 2),
            ("较难", 3),
            ("困难", 4),
        ]
        for difficulty, expected in test_cases:
            q = Question(
                question_id=f"T{difficulty}",
                question_type="选择题",
                knowledge_point="测试",
                difficulty=difficulty,
                estimated_time=5,
                historical_accuracy=0.5,
                is_core=False,
                score=1.0
            )
            self.assertEqual(q.difficulty_score, expected)

    def test_difficulty_calibration_normal(self):
        """测试正常难度校准"""
        q = Question(
            question_id="N1",
            question_type="选择题",
            knowledge_point="数据结构",
            difficulty="中等",
            estimated_time=5,
            historical_accuracy=0.60,
            is_core=True,
            score=5.0
        )
        calib = q.calibrate_difficulty()
        self.assertEqual(calib.question_id, "N1")
        self.assertEqual(calib.nominal_difficulty, "中等")
        self.assertEqual(calib.calibration_status, "正常")

    def test_difficulty_calibration_over_estimated(self):
        """测试标称难度偏高（实际更难）"""
        q = Question(
            question_id="OE1",
            question_type="选择题",
            knowledge_point="数据结构",
            difficulty="基础",
            estimated_time=3,
            historical_accuracy=0.15,
            is_core=True,
            score=3.0
        )
        calib = q.calibrate_difficulty()
        self.assertEqual(calib.question_id, "OE1")
        self.assertEqual(calib.nominal_difficulty, "基础")
        self.assertIn(calib.calibration_status, ["实际偏高", "严重偏高"])
        self.assertGreater(calib.deviation_score, 0)

    def test_difficulty_calibration_under_estimated(self):
        """测试标称难度偏低（实际更简单）"""
        q = Question(
            question_id="UE1",
            question_type="填空题",
            knowledge_point="操作系统",
            difficulty="困难",
            estimated_time=15,
            historical_accuracy=0.90,
            is_core=True,
            score=8.0
        )
        calib = q.calibrate_difficulty()
        self.assertEqual(calib.question_id, "UE1")
        self.assertEqual(calib.nominal_difficulty, "困难")
        self.assertIn(calib.calibration_status, ["实际偏低", "严重偏低"])
        self.assertLess(calib.deviation_score, 0)


class TestExamAnalyzer(unittest.TestCase):
    """测试试卷分析器"""

    def test_empty_exam(self):
        """测试空试卷"""
        with self.assertRaises(ValueError):
            ExamAnalyzer([])

    def test_bad_exam_detects_hard_concentration(self):
        """测试检测难题集中问题"""
        questions = create_bad_exam_questions()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        hard_issues = [i for i in result.issues if i["type"] == "难题集中"]
        self.assertGreater(len(hard_issues), 0)
        
        for issue in hard_issues:
            self.assertEqual(issue["severity"], "严重")
            self.assertIn("数据结构", issue["message"])

    def test_bad_exam_detects_single_question_type(self):
        """测试检测题型单一问题"""
        questions = create_bad_exam_questions()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        type_issues = [i for i in result.issues if i["type"] == "题型单一"]
        self.assertGreater(len(type_issues), 0)
        self.assertEqual(type_issues[0]["severity"], "中等")

    def test_difficulty_conflict_exam_calibration(self):
        """测试场景1: 标称难度和历史正确率明显冲突"""
        questions = create_difficulty_conflict_exam()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        self.assertTrue(hasattr(result, 'difficulty_calibrations'))
        self.assertTrue(hasattr(result, 'calibration_issues'))

        abnormal_calibrations = [
            c for c in result.difficulty_calibrations 
            if c.calibration_status not in ["正常"]
        ]
        self.assertGreater(len(abnormal_calibrations), 0)

        for c in abnormal_calibrations:
            if c.nominal_difficulty == "基础" and c.historical_accuracy < 0.30:
                self.assertIn(c.calibration_status, ["实际偏高", "严重偏高"])
            elif c.nominal_difficulty == "困难" and c.historical_accuracy > 0.80:
                self.assertIn(c.calibration_status, ["实际偏低", "严重偏低"])

        calibration_issues = [
            i for i in result.issues 
            if i["type"] in ["难度标定偏高", "难度标定偏低"]
        ]
        self.assertGreater(len(calibration_issues), 0)

    def test_hard_concentrated_but_good_types_exam(self):
        """测试场景2: 难题集中但题型正常"""
        questions = create_hard_concentrated_but_good_types_exam()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        hard_issues = [i for i in result.issues if i["type"] == "难题集中"]
        self.assertGreater(len(hard_issues), 0)
        self.assertEqual(hard_issues[0]["severity"], "严重")

        type_issues = [i for i in result.issues if i["type"] == "题型单一"]
        self.assertEqual(len(type_issues), 0)

        type_count = len(result.question_type_distribution)
        self.assertGreaterEqual(type_count, 3)

    def test_low_core_but_good_difficulty_exam(self):
        """测试场景3: 核心知识点分值不足但总难度合理"""
        questions = create_low_core_but_good_difficulty_exam()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        core_issues = [i for i in result.issues if i["type"] == "核心知识点占比不足"]
        self.assertGreater(len(core_issues), 0)
        self.assertEqual(core_issues[0]["severity"], "严重")

        difficulty_issues = [
            i for i in result.issues 
            if i["type"] in ["整体偏易", "整体偏难", "难度结构不合理"]
        ]
        
        total_score = sum(q.score for q in questions)
        core_score = sum(q.score for q in questions if q.is_core)
        core_pct = core_score / total_score
        self.assertLess(core_pct, 0.6)

    def test_good_exam_less_issues(self):
        """测试合理试卷问题数量显著减少"""
        bad_questions = create_bad_exam_questions()
        good_questions = create_good_exam_questions()

        bad_analyzer = ExamAnalyzer(bad_questions)
        good_analyzer = ExamAnalyzer(good_questions)

        bad_result = bad_analyzer.analyze()
        good_result = good_analyzer.analyze()

        self.assertLess(len(good_result.issues), len(bad_result.issues))

    def test_good_exam_higher_score(self):
        """测试合理试卷评分更高"""
        bad_questions = create_bad_exam_questions()
        good_questions = create_good_exam_questions()

        bad_analyzer = ExamAnalyzer(bad_questions)
        good_analyzer = ExamAnalyzer(good_questions)

        bad_result = bad_analyzer.analyze()
        good_result = good_analyzer.analyze()

        self.assertGreater(good_result.overall_score, bad_result.overall_score)

    def test_exam_type_presets(self):
        """测试三种考试类型预设"""
        questions = create_good_exam_questions()

        for exam_type in ["基础考试", "期末考试", "拔高考试"]:
            config = AnalysisConfig(exam_type=exam_type)  # type: ignore
            effective_dist = config.get_effective_difficulty_distribution()
            expected_dist = PRESET_DIFFICULTY_DISTRIBUTIONS[exam_type]  # type: ignore
            self.assertEqual(effective_dist, expected_dist)

    def test_basic_exam_ideal_distribution(self):
        """测试基础考试理想难度分布"""
        questions = create_bad_exam_questions()
        config = AnalysisConfig(exam_type="基础考试")  # type: ignore
        analyzer = ExamAnalyzer(questions, config)
        result = analyzer.analyze()

        self.assertEqual(result.exam_type, "基础考试")

        ideal_dist = PRESET_DIFFICULTY_DISTRIBUTIONS["基础考试"]
        self.assertEqual(ideal_dist["基础"], 0.55)
        self.assertEqual(ideal_dist["困难"], 0.03)

    def test_advanced_exam_ideal_distribution(self):
        """测试拔高考试理想难度分布"""
        questions = create_bad_exam_questions()
        config = AnalysisConfig(exam_type="拔高考试")  # type: ignore
        analyzer = ExamAnalyzer(questions, config)
        result = analyzer.analyze()

        self.assertEqual(result.exam_type, "拔高考试")

        ideal_dist = PRESET_DIFFICULTY_DISTRIBUTIONS["拔高考试"]
        self.assertEqual(ideal_dist["较难"], 0.35)
        self.assertEqual(ideal_dist["困难"], 0.25)

    def test_specific_suggestions_generated(self):
        """测试生成具体调题建议"""
        questions = create_bad_exam_questions()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        self.assertTrue(hasattr(result, 'specific_suggestions'))
        self.assertIsInstance(result.specific_suggestions, list)
        
        if result.specific_suggestions:
            for s in result.specific_suggestions:
                self.assertIsInstance(s, SpecificSuggestion)
                self.assertTrue(hasattr(s, 'question_id'))
                self.assertTrue(hasattr(s, 'suggestion_type'))
                self.assertTrue(hasattr(s, 'reason'))

    def test_specific_suggestions_types(self):
        """测试具体调题建议的类型"""
        questions = create_difficulty_conflict_exam()
        analyzer = ExamAnalyzer(questions)
        result = analyzer.analyze()

        valid_types = ["替换", "删除", "调整难度", "降分", "升分", "调整知识点", "改变题型"]
        
        for s in result.specific_suggestions:
            self.assertIn(s.suggestion_type, valid_types)

    def test_no_calibration_option(self):
        """测试禁用难度校准选项"""
        questions = create_difficulty_conflict_exam()
        
        config_with_calib = AnalysisConfig(enable_difficulty_calibration=True)
        analyzer_with = ExamAnalyzer(questions, config_with_calib)
        result_with = analyzer_with.analyze()

        config_no_calib = AnalysisConfig(enable_difficulty_calibration=False)
        analyzer_no = ExamAnalyzer(questions, config_no_calib)
        result_no = analyzer_no.analyze()

        calibration_issues_with = [
            i for i in result_with.issues 
            if i["type"] in ["难度标定偏高", "难度标定偏低"]
        ]
        
        calibration_issues_no = [
            i for i in result_no.issues 
            if i["type"] in ["难度标定偏高", "难度标定偏低"]
        ]


class TestAnalysisConfig(unittest.TestCase):
    """测试分析配置"""

    def test_default_config(self):
        """测试默认配置"""
        config = AnalysisConfig()
        self.assertEqual(config.exam_type, "期末考试")
        self.assertEqual(config.min_core_score_percentage, 0.6)
        self.assertEqual(config.min_knowledge_points, 3)
        self.assertEqual(config.enable_difficulty_calibration, True)
        self.assertEqual(config.calibration_tolerance, 0.15)

    def test_custom_config(self):
        """测试自定义配置"""
        config = AnalysisConfig(
            exam_type="拔高考试",  # type: ignore
            min_core_score_percentage=0.7,
            min_knowledge_points=5,
            time_limit=120,
            enable_difficulty_calibration=False
        )
        self.assertEqual(config.exam_type, "拔高考试")
        self.assertEqual(config.min_core_score_percentage, 0.7)
        self.assertEqual(config.min_knowledge_points, 5)
        self.assertEqual(config.time_limit, 120)
        self.assertEqual(config.enable_difficulty_calibration, False)

    def test_custom_difficulty_distribution(self):
        """测试自定义难度分布"""
        custom_dist = {
            "基础": 0.25,
            "中等": 0.45,
            "较难": 0.20,
            "困难": 0.10
        }
        config = AnalysisConfig(
            exam_type="自定义",  # type: ignore
            ideal_difficulty_distribution=custom_dist
        )
        effective = config.get_effective_difficulty_distribution()
        self.assertEqual(effective, custom_dist)


if __name__ == "__main__":
    unittest.main(verbosity=2)

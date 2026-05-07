#!/usr/bin/env python3
"""
试卷难度均衡分析工具
Exam Difficulty Balance Analyzer
"""

import argparse
import json
from typing import List, Optional
from models import Question
from analyzer import (
    ExamAnalyzer, AnalysisConfig, 
    ExamType, PRESET_DIFFICULTY_DISTRIBUTIONS
)
from reporter import ExamReporter
from test_data import (
    create_bad_exam_questions,
    create_good_exam_questions,
    create_difficulty_conflict_exam,
    create_hard_concentrated_but_good_types_exam,
    create_low_core_but_good_difficulty_exam
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="试卷难度均衡分析工具 - 分析试卷知识点覆盖、难度结构、时间合理性等",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --test-mode bad           # 分析不合理的试卷样例
  python main.py --test-mode good          # 分析合理的试卷样例
  python main.py --test-mode conflict      # 分析难度冲突的试卷
  python main.py --test-mode hard-type-ok  # 分析难题集中但题型正常的试卷
  python main.py --test-mode low-core      # 分析核心不足但难度合理的试卷
  
  python main.py --exam-type 基础考试 --test-mode bad  # 指定考试类型分析
  
  python main.py --input-file exam.json    # 从JSON文件读取试卷数据
        """
    )

    parser.add_argument(
        "--test-mode",
        type=str,
        choices=["bad", "good", "conflict", "hard-type-ok", "low-core", "all"],
        default="bad",
        help="测试模式：选择预设的测试场景"
    )

    parser.add_argument(
        "--exam-type",
        type=str,
        choices=["基础考试", "期末考试", "拔高考试", "自定义"],
        default="期末考试",
        help="考试类型，决定理想难度分布"
    )

    parser.add_argument(
        "--input-file",
        type=str,
        help="从JSON文件读取试卷数据（如指定则忽略--test-mode）"
    )

    parser.add_argument(
        "--time-limit",
        type=int,
        help="考试时间限制（分钟），如不指定则根据预计时间自动计算"
    )

    parser.add_argument(
        "--min-core-percentage",
        type=float,
        default=0.6,
        help="核心知识点最低分值占比（默认0.6即60%）"
    )

    parser.add_argument(
        "--min-knowledge-points",
        type=int,
        default=3,
        help="要求覆盖的最少知识点数量（默认3）"
    )

    parser.add_argument(
        "--no-calibration",
        action="store_true",
        help="禁用历史正确率难度校准"
    )

    parser.add_argument(
        "--report-type",
        type=str,
        choices=["full", "summary", "both"],
        default="both",
        help="报告类型：full=详细报告, summary=简要报告, both=两者都输出"
    )

    parser.add_argument(
        "--output-file",
        type=str,
        help="将报告输出到文件而不是控制台"
    )

    return parser.parse_args()


def load_questions_from_json(file_path: str) -> List[Question]:
    """从JSON文件加载试题数据"""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    questions = []
    for item in data:
        q = Question(
            question_id=item["question_id"],
            question_type=item["question_type"],
            knowledge_point=item["knowledge_point"],
            difficulty=item["difficulty"],
            estimated_time=item["estimated_time"],
            historical_accuracy=item["historical_accuracy"],
            is_core=item["is_core"],
            score=item["score"],
            description=item.get("description")
        )
        questions.append(q)

    return questions


def analyze_exam(
    questions: List[Question],
    args,
    exam_name: str = "试卷"
) -> str:
    """分析试卷并返回报告字符串"""
    exam_type: ExamType = args.exam_type  # type: ignore

    config = AnalysisConfig(
        exam_type=exam_type,
        min_core_score_percentage=args.min_core_percentage,
        min_knowledge_points=args.min_knowledge_points,
        time_limit=args.time_limit,
        enable_difficulty_calibration=not args.no_calibration
    )

    analyzer = ExamAnalyzer(questions, config)
    result = analyzer.analyze()

    report_lines = []
    report_lines.append(f"\n{'='*80}")
    report_lines.append(f"  分析对象: {exam_name}")
    report_lines.append(f"  题目数量: {len(questions)} 道")
    report_lines.append(f"  总分值: {sum(q.score for q in questions)} 分")
    report_lines.append(f"{'='*80}")

    if args.report_type in ["full", "both"]:
        report_lines.append(ExamReporter.generate_full_report(result))

    if args.report_type in ["summary", "both"]:
        if args.report_type == "both":
            report_lines.append("\n" + "="*80)
            report_lines.append("  简 要 报 告")
            report_lines.append("="*80)
        report_lines.append(ExamReporter.generate_summary_report(result))

    return "\n".join(report_lines)


def main():
    args = parse_args()

    if args.input_file:
        print(f"从文件加载试卷数据: {args.input_file}")
        questions = load_questions_from_json(args.input_file)
        report = analyze_exam(questions, args, exam_name=args.input_file)
        
        if args.output_file:
            with open(args.output_file, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"报告已输出到: {args.output_file}")
        else:
            print(report)

    else:
        all_reports = []

        test_scenarios = {
            "bad": (create_bad_exam_questions, "不合理试卷样例（多维度问题）"),
            "good": (create_good_exam_questions, "合理试卷样例（结构均衡）"),
            "conflict": (create_difficulty_conflict_exam, "难度冲突试卷（标称难度与历史正确率冲突）"),
            "hard-type-ok": (create_hard_concentrated_but_good_types_exam, "难题集中但题型正常试卷"),
            "low-core": (create_low_core_but_good_difficulty_exam, "核心不足但难度合理试卷"),
        }

        if args.test_mode == "all":
            scenarios_to_run = list(test_scenarios.keys())
        else:
            scenarios_to_run = [args.test_mode]

        for scenario in scenarios_to_run:
            create_func, name = test_scenarios[scenario]
            print(f"正在分析【{name}】...")
            questions = create_func()
            report = analyze_exam(
                questions,
                args,
                exam_name=name
            )
            all_reports.append(report)

        full_report = "\n\n".join(all_reports)

        if args.output_file:
            with open(args.output_file, 'w', encoding='utf-8') as f:
                f.write(full_report)
            print(f"报告已输出到: {args.output_file}")
        else:
            print(full_report)


if __name__ == "__main__":
    main()

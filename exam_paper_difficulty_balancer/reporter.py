from typing import Dict, Any, List
from analyzer import AnalysisResult, PRESET_DESCRIPTIONS, SpecificSuggestion
from models import DifficultyCalibrationResult


class ExamReporter:
    @staticmethod
    def generate_full_report(result: AnalysisResult) -> str:
        report_parts = []

        report_parts.append(ExamReporter._generate_header())
        report_parts.append(ExamReporter._generate_exam_type_info(result))
        report_parts.append(ExamReporter._generate_overall_score(result))
        report_parts.append(ExamReporter._generate_summary_stats(result))
        report_parts.append(ExamReporter._generate_difficulty_calibration(result))
        report_parts.append(ExamReporter._generate_issues_list(result))
        report_parts.append(ExamReporter._generate_knowledge_coverage(result))
        report_parts.append(ExamReporter._generate_difficulty_structure(result))
        report_parts.append(ExamReporter._generate_question_type_distribution(result))
        report_parts.append(ExamReporter._generate_specific_suggestions(result))
        report_parts.append(ExamReporter._generate_suggestions(result))
        report_parts.append(ExamReporter._generate_footer())

        return "\n\n".join(report_parts)

    @staticmethod
    def _generate_header() -> str:
        return """
╔═══════════════════════════════════════════════════════════════════════════╗
║                          试 卷 难 度 均 衡 分 析 报 告                          ║
║                              Exam Difficulty Balance Report                    ║
╚═══════════════════════════════════════════════════════════════════════════╝
"""

    @staticmethod
    def _generate_exam_type_info(result: AnalysisResult) -> str:
        exam_type = result.exam_type
        description = PRESET_DESCRIPTIONS.get(exam_type, "")
        
        return f"""
【考试类型设定】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  当前考试类型: {exam_type}
  类型说明:   {description}
"""

    @staticmethod
    def _generate_overall_score(result: AnalysisResult) -> str:
        score = result.overall_score
        
        if score >= 85:
            rating = "优秀"
            rating_color = "★★★★★"
        elif score >= 70:
            rating = "良好"
            rating_color = "★★★★☆"
        elif score >= 60:
            rating = "合格"
            rating_color = "★★★☆☆"
        else:
            rating = "不合格"
            rating_color = "★★☆☆☆"

        return f"""
【一、试卷总体评分】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  综合评分: {score:.1f} / 100.0
  质量等级: {rating}
  星级评价: {rating_color}

  评分说明:
  - 85分以上: 试卷质量优秀，结构合理均衡
  - 70-84分: 试卷质量良好，存在少量可优化点
  - 60-69分: 试卷质量合格，建议进行调整
  - 60分以下: 试卷质量不合格，需要重大调整
"""

    @staticmethod
    def _generate_summary_stats(result: AnalysisResult) -> str:
        time_status = "正常"
        if result.total_time > result.time_limit:
            time_status = "超标"
        elif result.total_time < result.time_limit * 0.6:
            time_status = "偏短"

        core_status = "合格" if result.core_score_percentage >= 0.6 else "不足"

        return f"""
【二、基本统计信息】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  预计总作答时间: {result.total_time} 分钟
  考试时间限制:   {result.time_limit} 分钟
  时间状态:       {time_status}

  核心知识点分值占比: {result.core_score_percentage*100:.1f}%
  核心知识点状态:     {core_status}
"""

    @staticmethod
    def _generate_difficulty_calibration(result: AnalysisResult) -> str:
        calibrations = result.difficulty_calibrations
        if not calibrations:
            return ""

        abnormal_calibrations = [
            c for c in calibrations 
            if c.calibration_status not in ["正常"]
        ]

        if not abnormal_calibrations:
            return """
【三、难度校准结果】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ 所有题目标称难度与历史正确率基本匹配，无需调整。
"""

        lines = []
        lines.append("""
【三、难度校准结果】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  基于历史正确率的难度校准分析：
""")

        header = f"  {'题号':<10} {'标称难度':<10} {'实际难度':<10} {'正确率':<10} {'状态':<14} {'建议'}"
        lines.append(header)
        lines.append("  " + "─" * 85)

        status_symbol = {
            "正常": "✅",
            "实际偏高": "🔼",
            "实际偏低": "🔽",
            "严重偏高": "⚠️🔼",
            "严重偏低": "⚠️🔽"
        }

        for c in sorted(abnormal_calibrations, key=lambda x: abs(x.deviation_score), reverse=True):
            symbol = status_symbol.get(c.calibration_status, "⚪")
            lines.append(
                f"  {c.question_id:<10} "
                f"{c.nominal_difficulty:<10} "
                f"{c.actual_difficulty:<10} "
                f"{c.historical_accuracy*100:>6}%   "
                f"{symbol} {c.calibration_status:<10} "
                f"{c.suggested_action}"
            )

        lines.append("")
        lines.append("  说明:")
        lines.append("  - 标称难度: 题目标注的难度等级")
        lines.append("  - 实际难度: 根据历史正确率推算的实际难度")
        lines.append("  - 🔼 表示实际难度高于标称难度（正确率偏低）")
        lines.append("  - 🔽 表示实际难度低于标称难度（正确率偏高）")
        lines.append("  - ⚠️ 表示偏差较大，建议优先处理")

        return "\n".join(lines)

    @staticmethod
    def _generate_issues_list(result: AnalysisResult) -> str:
        if not result.issues:
            return """
【四、问题列表】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ 未发现严重问题，试卷结构合理。
"""

        severity_order = {"严重": 0, "中等": 1, "轻微": 2}
        sorted_issues = sorted(result.issues, key=lambda x: severity_order.get(x.get("severity", "中等"), 1))

        lines = []
        lines.append("""
【四、问题列表】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")

        for i, issue in enumerate(sorted_issues, 1):
            severity = issue.get("severity", "中等")
            severity_symbol = {"严重": "🔴", "中等": "🟡", "轻微": "🟢"}.get(severity, "⚪")
            
            lines.append(f"  {i}. {severity_symbol} [{severity}] {issue['type']}")
            lines.append(f"      说明: {issue['message']}")
            
            if "details" in issue:
                lines.append("      详情:")
                for key, value in issue["details"].items():
                    lines.append(f"        - {key}: {value}")
            
            if issue.get("related_questions"):
                lines.append(f"      相关题号: {', '.join(issue['related_questions'])}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _generate_knowledge_coverage(result: AnalysisResult) -> str:
        coverage = result.knowledge_coverage
        if not coverage:
            return ""

        lines = []
        lines.append("""
【五、知识点覆盖表】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  知识点分布统计:
""")

        header = f"  {'知识点':<20} {'题数':<6} {'分值':<8} {'占比':<10} {'难度分布':<20} {'核心'}"
        lines.append(header)
        lines.append("  " + "─" * 90)

        total_count = sum(data["count"] for data in coverage.values())
        total_score = sum(data["total_score"] for data in coverage.values())

        for kp, data in sorted(coverage.items()):
            diff_str = " ".join([f"{k[0]}{v}" for k, v in sorted(data["difficulties"].items())])
            core_marker = "★" if data["is_core"] else " "
            
            lines.append(
                f"  {kp:<20} "
                f"{data['count']:<6} "
                f"{data['total_score']:<8} "
                f"{data['score_percentage']:>6}% "
                f"{diff_str:<20} "
                f"{core_marker}"
            )

        lines.append("  " + "─" * 90)
        lines.append(f"  {'合计':<20} {total_count:<6} {total_score:<8} {'100.00%':<10}")
        
        lines.append("")
        lines.append("  说明:")
        lines.append("  - 难度分布: 基=基础, 中=中等, 较=较难, 困=困难")
        lines.append("  - ★ 表示该知识点为核心知识点")

        return "\n".join(lines)

    @staticmethod
    def _generate_difficulty_structure(result: AnalysisResult) -> str:
        structure = result.difficulty_structure
        if not structure:
            return ""

        lines = []
        lines.append("""
【六、难度结构说明】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  难度等级分布统计（基于当前考试类型）:
""")

        header = f"  {'难度等级':<10} {'题数':<8} {'分值':<8} {'实际占比':<12} {'理想占比':<12} {'状态'}"
        lines.append(header)
        lines.append("  " + "─" * 70)

        total_count = sum(data["count"] for data in structure.values())
        total_score = sum(data["total_score"] for data in structure.values())

        for diff in ["基础", "中等", "较难", "困难"]:
            data = structure.get(diff, {"count": 0, "total_score": 0, "count_percentage": 0, "ideal_percentage": 0})
            
            actual_pct = data["count_percentage"]
            ideal_pct = data["ideal_percentage"]
            
            diff_abs = abs(actual_pct - ideal_pct)
            if diff_abs <= 10:
                status = "✅ 正常"
            elif diff_abs <= 20:
                status = "⚠️ 可接受"
            else:
                status = "❌ 偏差大"

            lines.append(
                f"  {diff:<10} "
                f"{data['count']:<8} "
                f"{data['total_score']:<8} "
                f"{actual_pct:>8}% "
                f"{ideal_pct:>8}% "
                f"{status}"
            )

        lines.append("  " + "─" * 70)
        lines.append(f"  {'合计':<10} {total_count:<8} {total_score:<8} {'100.00%':<12} {'100.00%':<12}")

        return "\n".join(lines)

    @staticmethod
    def _generate_question_type_distribution(result: AnalysisResult) -> str:
        distribution = result.question_type_distribution
        if not distribution:
            return ""

        lines = []
        lines.append("""
【七、题型比例分布】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  题型分布统计:
""")

        header = f"  {'题型':<12} {'题数':<8} {'分值':<8} {'分值占比':<12}"
        lines.append(header)
        lines.append("  " + "─" * 45)

        total_count = sum(data["count"] for data in distribution.values())
        total_score = sum(data["total_score"] for data in distribution.values())

        for q_type, data in sorted(distribution.items(), key=lambda x: x[1]["total_score"], reverse=True):
            lines.append(
                f"  {q_type:<12} "
                f"{data['count']:<8} "
                f"{data['total_score']:<8} "
                f"{data['score_percentage']:>8}%"
            )

        lines.append("  " + "─" * 45)
        lines.append(f"  {'合计':<12} {total_count:<8} {total_score:<8} {'100.00%':<12}")

        return "\n".join(lines)

    @staticmethod
    def _generate_specific_suggestions(result: AnalysisResult) -> str:
        suggestions = result.specific_suggestions
        
        if not suggestions:
            return """
【八、具体调题建议】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ 无需要具体调整的题目。
"""

        suggestion_type_order = {
            "替换": 0,
            "删除": 1,
            "调整难度": 2,
            "降分": 3,
            "升分": 4,
            "调整知识点": 5,
            "改变题型": 6
        }

        sorted_suggestions = sorted(
            suggestions, 
            key=lambda x: suggestion_type_order.get(x.suggestion_type, 99)
        )

        lines = []
        lines.append("""
【八、具体调题建议】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  以下是针对具体题目的调整建议：
""")

        type_symbol = {
            "替换": "🔄",
            "删除": "🗑️",
            "调整难度": "📊",
            "降分": "⬇️",
            "升分": "⬆️",
            "调整知识点": "📚",
            "改变题型": "✏️"
        }

        for i, s in enumerate(sorted_suggestions, 1):
            symbol = type_symbol.get(s.suggestion_type, "💡")
            lines.append(f"  {i}. {symbol} [{s.suggestion_type}] 题号: {s.question_id}")
            lines.append(f"      原因: {s.reason}")
            
            if s.details:
                lines.append("      详情:")
                for key, value in s.details.items():
                    lines.append(f"        - {key}: {value}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _generate_suggestions(result: AnalysisResult) -> str:
        suggestions = result.suggestions
        
        if not suggestions:
            return """
【九、整体建议】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ 试卷结构合理，无需调整。
"""

        lines = []
        lines.append("""
【九、整体建议】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  根据分析结果，提出以下整体调整建议:
""")

        for i, suggestion in enumerate(suggestions, 1):
            lines.append(f"  {i}. 💡 {suggestion}")

        return "\n".join(lines)

    @staticmethod
    def _generate_footer() -> str:
        return """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  报告生成说明:
  - 本报告基于预设的教育测量学原理生成
  - 难度校准基于历史正确率进行动态调整
  - 考试类型支持: 基础考试、期末考试、拔高考试、自定义
  - 建议结合教师经验进行最终决策
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

    @staticmethod
    def generate_summary_report(result: AnalysisResult) -> str:
        score = result.overall_score
        issues_count = len(result.issues)
        specific_count = len(result.specific_suggestions)
        
        if score >= 85:
            verdict = "试卷质量优秀"
        elif score >= 70:
            verdict = "试卷质量良好"
        elif score >= 60:
            verdict = "试卷质量合格，建议调整"
        else:
            verdict = "试卷质量不合格，需重大调整"

        return f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                          试 卷 分 析 简 报
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  综合评分: {score:.1f}/100
  考试类型: {result.exam_type}
  总体评价: {verdict}
  发现问题: {issues_count} 个
  具体调题: {specific_count} 条

  核心指标:
    - 知识点覆盖: {len(result.knowledge_coverage)} 个
    - 预计时间: {result.total_time}分钟 (限制: {result.time_limit}分钟)
    - 核心占比: {result.core_score_percentage*100:.1f}%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

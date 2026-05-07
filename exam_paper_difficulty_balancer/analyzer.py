from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple, Literal
from collections import defaultdict
import statistics
from models import (
    Question, DifficultyLevel, DifficultyCalibrationResult,
    DIFFICULTY_SCORE_MAP, SCORE_TO_DIFFICULTY_MAP
)


ExamType = Literal["基础考试", "期末考试", "拔高考试", "自定义"]


PRESET_DIFFICULTY_DISTRIBUTIONS: Dict[ExamType, Dict[DifficultyLevel, float]] = {
    "基础考试": {
        "基础": 0.55,
        "中等": 0.30,
        "较难": 0.12,
        "困难": 0.03
    },
    "期末考试": {
        "基础": 0.30,
        "中等": 0.40,
        "较难": 0.20,
        "困难": 0.10
    },
    "拔高考试": {
        "基础": 0.15,
        "中等": 0.25,
        "较难": 0.35,
        "困难": 0.25
    },
    "自定义": {
        "基础": 0.30,
        "中等": 0.40,
        "较难": 0.20,
        "困难": 0.10
    }
}


PRESET_DESCRIPTIONS: Dict[ExamType, str] = {
    "基础考试": "侧重基础知识考查，难题占比极低（困难题<5%），适合单元测验、入门考试",
    "期末考试": "标准正态分布，全面考查各层次能力，适合期中、期末考试",
    "拔高考试": "侧重综合应用和创新能力，难题占比高（困难题25%），适合竞赛、选拔考试",
    "自定义": "使用用户自定义的难度分布"
}


@dataclass
class SpecificSuggestion:
    question_id: str
    suggestion_type: Literal["替换", "降分", "升分", "调整知识点", "改变题型", "调整难度", "删除"]
    reason: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    overall_score: float
    exam_type: ExamType
    issues: List[Dict[str, Any]]
    knowledge_coverage: Dict[str, Dict[str, Any]]
    difficulty_structure: Dict[str, Dict[str, Any]]
    question_type_distribution: Dict[str, Dict[str, Any]]
    total_time: int
    time_limit: int
    core_score_percentage: float
    suggestions: List[str]
    specific_suggestions: List[SpecificSuggestion]
    difficulty_calibrations: List[DifficultyCalibrationResult]
    calibration_issues: List[Dict[str, Any]]


@dataclass
class AnalysisConfig:
    exam_type: ExamType = "期末考试"
    min_core_score_percentage: float = 0.6
    min_knowledge_points: int = 3
    max_time_overage_percentage: float = 0.1
    ideal_difficulty_distribution: Optional[Dict[DifficultyLevel, float]] = None
    ideal_type_distribution: Optional[Dict[str, float]] = None
    time_limit: Optional[int] = None
    enable_difficulty_calibration: bool = True
    calibration_tolerance: float = 0.15

    def get_effective_difficulty_distribution(self) -> Dict[DifficultyLevel, float]:
        if self.ideal_difficulty_distribution is not None:
            return self.ideal_difficulty_distribution
        return PRESET_DIFFICULTY_DISTRIBUTIONS.get(
            self.exam_type,
            PRESET_DIFFICULTY_DISTRIBUTIONS["期末考试"]
        )


class ExamAnalyzer:
    def __init__(self, questions: List[Question], config: Optional[AnalysisConfig] = None):
        if not questions:
            raise ValueError("试卷不能为空")
        
        self.questions = questions
        self.config = config or AnalysisConfig()
        self._total_score = sum(q.score for q in questions)
        self._validate_time_limit()

    def _validate_time_limit(self):
        if self.config.time_limit is None:
            estimated_time = sum(q.estimated_time for q in self.questions)
            self.config.time_limit = int(estimated_time * 1.2)
        if self.config.time_limit <= 0:
            raise ValueError(f"考试时间限制必须为正数，当前值: {self.config.time_limit}")

    def analyze(self) -> AnalysisResult:
        issues = []
        suggestions = []
        specific_suggestions: List[SpecificSuggestion] = []

        difficulty_calibrations, calibration_issues, calib_suggestions = self._analyze_difficulty_calibration()
        issues.extend(calibration_issues)
        specific_suggestions.extend(calib_suggestions)

        knowledge_coverage, knowledge_issues, knowledge_suggestions, knowledge_spec_suggestions = self._analyze_knowledge_coverage()
        issues.extend(knowledge_issues)
        suggestions.extend(knowledge_suggestions)
        specific_suggestions.extend(knowledge_spec_suggestions)

        type_distribution, type_issues, type_suggestions, type_spec_suggestions = self._analyze_type_distribution()
        issues.extend(type_issues)
        suggestions.extend(type_suggestions)
        specific_suggestions.extend(type_spec_suggestions)

        difficulty_structure, diff_issues, diff_suggestions, diff_spec_suggestions = self._analyze_difficulty_structure()
        issues.extend(diff_issues)
        suggestions.extend(diff_suggestions)
        specific_suggestions.extend(diff_spec_suggestions)

        time_analysis, time_issues, time_suggestions, time_spec_suggestions = self._analyze_time()
        issues.extend(time_issues)
        suggestions.extend(time_suggestions)
        specific_suggestions.extend(time_spec_suggestions)

        core_analysis, core_issues, core_suggestions, core_spec_suggestions = self._analyze_core_knowledge()
        issues.extend(core_issues)
        suggestions.extend(core_suggestions)
        specific_suggestions.extend(core_spec_suggestions)

        overall_score = self._calculate_overall_score(
            knowledge_coverage,
            type_distribution,
            difficulty_structure,
            time_analysis,
            core_analysis,
            issues,
            difficulty_calibrations
        )

        return AnalysisResult(
            overall_score=overall_score,
            exam_type=self.config.exam_type,
            issues=issues,
            knowledge_coverage=knowledge_coverage,
            difficulty_structure=difficulty_structure,
            question_type_distribution=type_distribution,
            total_time=time_analysis["actual_time"],
            time_limit=time_analysis["time_limit"],
            core_score_percentage=core_analysis["percentage"],
            suggestions=suggestions,
            specific_suggestions=specific_suggestions,
            difficulty_calibrations=difficulty_calibrations,
            calibration_issues=calibration_issues
        )

    def _analyze_difficulty_calibration(self) -> Tuple[
        List[DifficultyCalibrationResult], 
        List[Dict[str, Any]], 
        List[SpecificSuggestion]
    ]:
        calibrations: List[DifficultyCalibrationResult] = []
        issues: List[Dict[str, Any]] = []
        suggestions: List[SpecificSuggestion] = []

        if not self.config.enable_difficulty_calibration:
            return calibrations, issues, suggestions

        high_conflict_questions: List[str] = []
        over_estimated: List[str] = []
        under_estimated: List[str] = []

        for q in self.questions:
            calib = q.calibrate_difficulty()
            calibrations.append(calib)

            if calib.calibration_status == "严重偏高":
                high_conflict_questions.append(q.question_id)
                over_estimated.append(q.question_id)
                suggestions.append(SpecificSuggestion(
                    question_id=q.question_id,
                    suggestion_type="调整难度",
                    reason=f"标称难度为{calib.nominal_difficulty}，但历史正确率仅{calib.historical_accuracy*100:.1f}%，实际难度偏高",
                    details={
                        "nominal": calib.nominal_difficulty,
                        "actual": calib.actual_difficulty,
                        "accuracy": calib.historical_accuracy,
                        "deviation": calib.deviation_score
                    }
                ))
            elif calib.calibration_status == "严重偏低":
                high_conflict_questions.append(q.question_id)
                under_estimated.append(q.question_id)
                suggestions.append(SpecificSuggestion(
                    question_id=q.question_id,
                    suggestion_type="调整难度",
                    reason=f"标称难度为{calib.nominal_difficulty}，但历史正确率高达{calib.historical_accuracy*100:.1f}%，实际难度偏低",
                    details={
                        "nominal": calib.nominal_difficulty,
                        "actual": calib.actual_difficulty,
                        "accuracy": calib.historical_accuracy,
                        "deviation": calib.deviation_score
                    }
                ))
            elif calib.calibration_status == "实际偏高":
                suggestions.append(SpecificSuggestion(
                    question_id=q.question_id,
                    suggestion_type="降分",
                    reason=f"标称难度为{calib.nominal_difficulty}，但历史正确率{calib.historical_accuracy*100:.1f}%略低于预期，实际难度偏高",
                    details={
                        "nominal": calib.nominal_difficulty,
                        "actual": calib.actual_difficulty,
                        "accuracy": calib.historical_accuracy
                    }
                ))
            elif calib.calibration_status == "实际偏低":
                suggestions.append(SpecificSuggestion(
                    question_id=q.question_id,
                    suggestion_type="升分",
                    reason=f"标称难度为{calib.nominal_difficulty}，但历史正确率{calib.historical_accuracy*100:.1f}%高于预期，实际难度偏低",
                    details={
                        "nominal": calib.nominal_difficulty,
                        "actual": calib.actual_difficulty,
                        "accuracy": calib.historical_accuracy
                    }
                ))

        if over_estimated:
            issues.append({
                "type": "难度标定偏高",
                "severity": "中等" if len(over_estimated) <= 2 else "严重",
                "message": f"有 {len(over_estimated)} 道题标称难度高于实际难度（历史正确率偏低）",
                "details": {
                    "题目数量": len(over_estimated),
                    "题目列表": over_estimated
                },
                "related_questions": over_estimated
            })

        if under_estimated:
            issues.append({
                "type": "难度标定偏低",
                "severity": "中等" if len(under_estimated) <= 2 else "严重",
                "message": f"有 {len(under_estimated)} 道题标称难度低于实际难度（历史正确率偏高）",
                "details": {
                    "题目数量": len(under_estimated),
                    "题目列表": under_estimated
                },
                "related_questions": under_estimated
            })

        return calibrations, issues, suggestions

    def _analyze_knowledge_coverage(self) -> Tuple[
        Dict[str, Dict[str, Any]], 
        List[Dict], 
        List[str],
        List[SpecificSuggestion]
    ]:
        coverage = defaultdict(lambda: {
            "count": 0,
            "total_score": 0.0,
            "questions": [],
            "difficulties": defaultdict(int),
            "is_core": False,
            "questions_list": []
        })

        for q in self.questions:
            kp = q.knowledge_point
            coverage[kp]["count"] += 1
            coverage[kp]["total_score"] += q.score
            coverage[kp]["questions"].append(q.question_id)
            coverage[kp]["questions_list"].append(q)
            coverage[kp]["difficulties"][q.difficulty] += 1
            coverage[kp]["is_core"] = q.is_core

        issues = []
        suggestions = []
        spec_suggestions: List[SpecificSuggestion] = []
        kp_count = len(coverage)

        if kp_count < self.config.min_knowledge_points:
            issues.append({
                "type": "知识覆盖不足",
                "severity": "严重",
                "message": f"知识点覆盖数量过少，仅覆盖 {kp_count} 个知识点，要求至少 {self.config.min_knowledge_points} 个",
                "related_questions": [q.question_id for q in self.questions]
            })
            suggestions.append(f"建议增加更多不同知识点的题目，目标覆盖至少 {self.config.min_knowledge_points} 个知识点")

        scores = [c["total_score"] for c in coverage.values()]
        if len(scores) > 1:
            mean_score = statistics.mean(scores)
            std_score = statistics.stdev(scores) if len(scores) > 1 else 0
            if std_score > mean_score * 0.8:
                imbalanced_kps = []
                for kp, data in coverage.items():
                    if data["total_score"] > mean_score * 1.5:
                        imbalanced_kps.append(kp)
                
                issues.append({
                    "type": "知识点分值不均衡",
                    "severity": "中等",
                    "message": "各知识点分值差异过大",
                    "details": {kp: c["total_score"] for kp, c in coverage.items()},
                    "related_questions": []
                })
                suggestions.append("建议均衡各知识点的分值分布")

                for kp in imbalanced_kps:
                    kp_data = coverage[kp]
                    if kp_data["questions_list"]:
                        q_to_adjust = kp_data["questions_list"][-1]
                        spec_suggestions.append(SpecificSuggestion(
                            question_id=q_to_adjust.question_id,
                            suggestion_type="调整知识点",
                            reason=f"知识点 '{kp}' 分值过高（{kp_data['total_score']}分），建议将部分题目分散到其他知识点",
                            details={
                                "current_kp": kp,
                                "current_score": kp_data["total_score"],
                                "mean_score": mean_score
                            }
                        ))

        hard_difficulties = ["较难", "困难"]
        for kp, data in coverage.items():
            total_count = data["count"]
            hard_count = sum(data["difficulties"].get(d, 0) for d in hard_difficulties)
            if total_count >= 3 and hard_count >= total_count * 0.6:
                issues.append({
                    "type": "难题集中",
                    "severity": "严重",
                    "message": f"知识点 '{kp}' 题目总数 {total_count} 道，其中难题 {hard_count} 道，占比超过60%",
                    "related_questions": data["questions"]
                })
                suggestions.append(f"建议减少知识点 '{kp}' 中的难题数量，或将难题分散到其他知识点")

                hard_questions_in_kp = [
                    q for q in data["questions_list"] 
                    if q.difficulty in hard_difficulties
                ]
                for q in hard_questions_in_kp[:2]:
                    spec_suggestions.append(SpecificSuggestion(
                        question_id=q.question_id,
                        suggestion_type="替换",
                        reason=f"题目属于难题集中的知识点 '{kp}'，建议替换为中等难度题目或分散到其他知识点",
                        details={
                            "current_kp": kp,
                            "current_difficulty": q.difficulty
                        }
                    ))

        coverage_dict = {}
        for kp, data in coverage.items():
            coverage_dict[kp] = {
                "count": data["count"],
                "total_score": data["total_score"],
                "questions": data["questions"],
                "difficulties": dict(data["difficulties"]),
                "is_core": data["is_core"],
                "score_percentage": round(data["total_score"] / self._total_score * 100, 2)
            }

        return coverage_dict, issues, suggestions, spec_suggestions

    def _analyze_type_distribution(self) -> Tuple[
        Dict[str, Dict[str, Any]], 
        List[Dict], 
        List[str],
        List[SpecificSuggestion]
    ]:
        type_stats = defaultdict(lambda: {"count": 0, "total_score": 0.0, "questions": [], "questions_list": []})
        
        for q in self.questions:
            q_type = q.question_type
            type_stats[q_type]["count"] += 1
            type_stats[q_type]["total_score"] += q.score
            type_stats[q_type]["questions"].append(q.question_id)
            type_stats[q_type]["questions_list"].append(q)

        issues = []
        suggestions = []
        spec_suggestions: List[SpecificSuggestion] = []
        type_count = len(type_stats)

        if type_count < 3:
            issues.append({
                "type": "题型单一",
                "severity": "中等",
                "message": f"题型种类过少，仅 {type_count} 种题型",
                "related_questions": [q.question_id for q in self.questions]
            })
            suggestions.append("建议增加更多题型种类，目标至少3种")

            dominant_type = max(type_stats.items(), key=lambda x: x[1]["count"])[0]
            dominant_questions = type_stats[dominant_type]["questions_list"]
            for q in dominant_questions[:3]:
                spec_suggestions.append(SpecificSuggestion(
                    question_id=q.question_id,
                    suggestion_type="改变题型",
                    reason=f"题型过于单一，当前以{dominant_type}为主，建议调整部分题目为填空题、简答题或其他题型",
                    details={
                        "current_type": dominant_type,
                        "suggested_types": ["填空题", "简答题", "计算题"][:3]
                    }
                ))

        type_dict = {}
        for q_type, data in type_stats.items():
            type_dict[q_type] = {
                "count": data["count"],
                "total_score": data["total_score"],
                "questions": data["questions"],
                "score_percentage": round(data["total_score"] / self._total_score * 100, 2)
            }

        return type_dict, issues, suggestions, spec_suggestions

    def _analyze_difficulty_structure(self) -> Tuple[
        Dict[str, Dict[str, Any]], 
        List[Dict], 
        List[str],
        List[SpecificSuggestion]
    ]:
        diff_stats = defaultdict(lambda: {"count": 0, "total_score": 0.0, "questions": [], "questions_list": []})
        
        for q in self.questions:
            diff = q.difficulty
            diff_stats[diff]["count"] += 1
            diff_stats[diff]["total_score"] += q.score
            diff_stats[diff]["questions"].append(q.question_id)
            diff_stats[diff]["questions_list"].append(q)

        issues = []
        suggestions = []
        spec_suggestions: List[SpecificSuggestion] = []

        total_count = len(self.questions)
        ideal = self.config.get_effective_difficulty_distribution()

        for diff, ideal_pct in ideal.items():
            actual_count = diff_stats[diff]["count"]
            actual_pct = actual_count / total_count if total_count > 0 else 0

            diff_pct = abs(actual_pct - ideal_pct)
            if diff_pct > self.config.calibration_tolerance:
                direction = "过多" if actual_pct > ideal_pct else "过少"
                issues.append({
                    "type": "难度结构不合理",
                    "severity": "中等" if diff_pct <= 0.20 else "严重",
                    "message": f"{diff}难度题目{direction}，理想占比 {ideal_pct*100:.0f}%，实际占比 {actual_pct*100:.0f}%",
                    "related_questions": diff_stats[diff]["questions"]
                })
                suggestions.append(f"建议调整{diff}难度题目的数量，使占比接近理想值 {ideal_pct*100:.0f}%")

                if actual_pct > ideal_pct and diff_stats[diff]["questions_list"]:
                    excess_count = int((actual_pct - ideal_pct) * total_count)
                    for q in diff_stats[diff]["questions_list"][:max(1, excess_count)]:
                        spec_suggestions.append(SpecificSuggestion(
                            question_id=q.question_id,
                            suggestion_type="调整难度",
                            reason=f"{diff}难度题目过多（实际{actual_pct*100:.0f}% vs 理想{ideal_pct*100:.0f}%）",
                            details={
                                "current_difficulty": diff,
                                "suggested_difficulty": "中等" if diff in ["较难", "困难"] else "中等"
                            }
                        ))
                elif actual_pct < ideal_pct:
                    pass

        avg_diff = sum(q.difficulty_score for q in self.questions) / len(self.questions)
        ideal_avg = sum(
            DIFFICULTY_SCORE_MAP.get(diff, 2) * pct 
            for diff, pct in ideal.items()
        )

        if avg_diff < ideal_avg - 0.5:
            issues.append({
                "type": "整体偏易",
                "severity": "中等",
                "message": f"试卷整体偏易，平均难度分 {avg_diff:.2f}，理想平均难度分 {ideal_avg:.2f}",
                "related_questions": diff_stats.get("基础", {"questions": []})["questions"]
            })
            suggestions.append("建议适当增加中等及以上难度的题目")
        elif avg_diff > ideal_avg + 0.5:
            issues.append({
                "type": "整体偏难",
                "severity": "中等",
                "message": f"试卷整体偏难，平均难度分 {avg_diff:.2f}，理想平均难度分 {ideal_avg:.2f}",
                "related_questions": diff_stats.get("困难", {"questions": []})["questions"]
            })
            suggestions.append("建议适当减少难题数量，增加基础和中等难度题目")

        diff_dict = {}
        for diff in ["基础", "中等", "较难", "困难"]:
            data = diff_stats[diff]
            diff_dict[diff] = {
                "count": data["count"],
                "total_score": data["total_score"],
                "questions": data["questions"],
                "score_percentage": round(data["total_score"] / self._total_score * 100, 2) if self._total_score > 0 else 0,
                "count_percentage": round(data["count"] / total_count * 100, 2) if total_count > 0 else 0,
                "ideal_percentage": round(ideal.get(diff, 0) * 100, 2)
            }

        return diff_dict, issues, suggestions, spec_suggestions

    def _analyze_time(self) -> Tuple[
        Dict, 
        List[Dict], 
        List[str],
        List[SpecificSuggestion]
    ]:
        actual_time = sum(q.estimated_time for q in self.questions)
        time_limit = self.config.time_limit
        max_allowed = int(time_limit * (1 + self.config.max_time_overage_percentage))

        issues = []
        suggestions = []
        spec_suggestions: List[SpecificSuggestion] = []

        result = {
            "actual_time": actual_time,
            "time_limit": time_limit,
            "max_allowed": max_allowed,
            "overage": actual_time > time_limit,
            "overage_percentage": (actual_time - time_limit) / time_limit * 100 if time_limit > 0 else 0
        }

        sorted_by_time = sorted(self.questions, key=lambda q: q.estimated_time, reverse=True)

        if actual_time > max_allowed:
            issues.append({
                "type": "作答时间超标",
                "severity": "严重",
                "message": f"预计总作答时间 {actual_time} 分钟，考试时间限制 {time_limit} 分钟，超出限制 {self.config.max_time_overage_percentage*100:.0f}% 以上",
                "details": {
                    "预计总时间": f"{actual_time}分钟",
                    "考试时限": f"{time_limit}分钟",
                    "允许超出": f"{self.config.max_time_overage_percentage*100:.0f}%",
                    "超出比例": f"{result['overage_percentage']:.1f}%"
                },
                "related_questions": [q.question_id for q in sorted_by_time[:3]]
            })
            suggestions.append(f"建议减少题目数量或降低题目复杂度，将预计总作答时间控制在 {max_allowed} 分钟以内")

            time_to_reduce = actual_time - max_allowed
            reduced_time = 0
            for q in sorted_by_time:
                if reduced_time >= time_to_reduce * 0.5:
                    break
                spec_suggestions.append(SpecificSuggestion(
                    question_id=q.question_id,
                    suggestion_type="删除",
                    reason=f"该题预计作答时间较长（{q.estimated_time}分钟），是造成总时间超标的主要因素之一",
                    details={
                        "estimated_time": q.estimated_time,
                        "score": q.score
                    }
                ))
                reduced_time += q.estimated_time

        elif actual_time > time_limit:
            issues.append({
                "type": "作答时间紧张",
                "severity": "中等",
                "message": f"预计总作答时间 {actual_time} 分钟，接近或略微超过考试时间限制 {time_limit} 分钟",
                "related_questions": []
            })
            suggestions.append("建议考虑适当减少题目数量或调整题目难度")
        elif actual_time < time_limit * 0.6:
            issues.append({
                "type": "作答时间过短",
                "severity": "中等",
                "message": f"预计总作答时间 {actual_time} 分钟，仅为考试时间限制 {time_limit} 分钟的 {(actual_time/time_limit*100):.0f}%",
                "related_questions": []
            })
            suggestions.append("建议适当增加题目数量或提高题目难度，充分利用考试时间")

        return result, issues, suggestions, spec_suggestions

    def _analyze_core_knowledge(self) -> Tuple[
        Dict, 
        List[Dict], 
        List[str],
        List[SpecificSuggestion]
    ]:
        core_questions = [q for q in self.questions if q.is_core]
        non_core_questions = [q for q in self.questions if not q.is_core]

        core_score = sum(q.score for q in core_questions)
        percentage = core_score / self._total_score if self._total_score > 0 else 0

        issues = []
        suggestions = []
        spec_suggestions: List[SpecificSuggestion] = []

        result = {
            "core_score": core_score,
            "total_score": self._total_score,
            "percentage": percentage,
            "min_required": self.config.min_core_score_percentage
        }

        if percentage < self.config.min_core_score_percentage:
            issues.append({
                "type": "核心知识点占比不足",
                "severity": "严重",
                "message": f"核心知识点分值占比 {percentage*100:.1f}%，低于要求的最低值 {self.config.min_core_score_percentage*100:.0f}%",
                "details": {
                    "核心知识点分值": core_score,
                    "总分值": self._total_score,
                    "占比": f"{percentage*100:.1f}%",
                    "要求最低占比": f"{self.config.min_core_score_percentage*100:.0f}%"
                },
                "related_questions": [q.question_id for q in non_core_questions]
            })
            suggestions.append(f"建议增加核心知识点相关题目，或将非核心知识点题目替换为核心知识点题目，使核心知识点分值占比达到 {self.config.min_core_score_percentage*100:.0f}% 以上")

            if non_core_questions:
                score_needed = self._total_score * self.config.min_core_score_percentage - core_score
                converted_score = 0
                for q in non_core_questions:
                    if converted_score >= score_needed:
                        break
                    spec_suggestions.append(SpecificSuggestion(
                        question_id=q.question_id,
                        suggestion_type="调整知识点",
                        reason=f"该题为非核心知识点题目，核心知识点分值占比不足（当前{percentage*100:.1f}%），建议替换为核心知识点题目",
                        details={
                            "is_core_current": False,
                            "suggested_is_core": True,
                            "score_contribution": q.score
                        }
                    ))
                    converted_score += q.score

        if not core_questions:
            issues.append({
                "type": "无核心知识点",
                "severity": "严重",
                "message": "试卷中未包含任何核心知识点的题目",
                "related_questions": []
            })
            suggestions.append("必须添加核心知识点相关题目")

        return result, issues, suggestions, spec_suggestions

    def _calculate_overall_score(
        self,
        knowledge_coverage: Dict,
        type_distribution: Dict,
        difficulty_structure: Dict,
        time_analysis: Dict,
        core_analysis: Dict,
        issues: List[Dict],
        difficulty_calibrations: List[DifficultyCalibrationResult]
    ) -> float:
        base_score = 100.0

        severity_weights = {
            "严重": 8.0,
            "中等": 4.0,
            "轻微": 1.5
        }

        for issue in issues:
            severity = issue.get("severity", "中等")
            base_score -= severity_weights.get(severity, 4.0)

        core_pct = core_analysis["percentage"]
        min_core = self.config.min_core_score_percentage
        if core_pct >= min_core:
            base_score += 4.0
            if core_pct >= min_core + 0.15:
                base_score += 2.0

        kp_count = len(knowledge_coverage)
        if kp_count >= self.config.min_knowledge_points:
            base_score += 3.0
            if kp_count >= self.config.min_knowledge_points + 2:
                base_score += 1.0

        time_ok = not time_analysis.get("overage", False)
        if time_ok:
            base_score += 2.0

        if self.config.enable_difficulty_calibration:
            abnormal_count = sum(
                1 for c in difficulty_calibrations 
                if c.calibration_status not in ["正常"]
            )
            if abnormal_count == 0:
                base_score += 3.0
            elif abnormal_count <= 2:
                base_score += 1.0

        return max(0.0, min(100.0, base_score))

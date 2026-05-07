from dataclasses import dataclass
from typing import Literal, Optional, Dict


DifficultyLevel = Literal["基础", "中等", "较难", "困难"]
QuestionType = Literal["选择题", "填空题", "判断题", "简答题", "计算题", "证明题", "论述题", "应用题"]


DIFFICULTY_SCORE_MAP: Dict[DifficultyLevel, int] = {
    "基础": 1,
    "中等": 2,
    "较难": 3,
    "困难": 4
}


SCORE_TO_DIFFICULTY_MAP: Dict[int, DifficultyLevel] = {
    1: "基础",
    2: "中等",
    3: "较难",
    4: "困难"
}


HISTORICAL_ACCURACY_THRESHOLDS = {
    "基础": {"high": 0.85, "low": 0.60},
    "中等": {"high": 0.75, "low": 0.45},
    "较难": {"high": 0.55, "low": 0.30},
    "困难": {"high": 0.35, "low": 0.15}
}


@dataclass
class DifficultyCalibrationResult:
    question_id: str
    nominal_difficulty: DifficultyLevel
    actual_difficulty: DifficultyLevel
    historical_accuracy: float
    calibration_status: Literal["正常", "实际偏高", "实际偏低", "严重偏高", "严重偏低"]
    deviation_score: int
    suggested_action: str


@dataclass
class Question:
    question_id: str
    question_type: QuestionType
    knowledge_point: str
    difficulty: DifficultyLevel
    estimated_time: int
    historical_accuracy: float
    is_core: bool
    score: float
    description: Optional[str] = None

    @property
    def difficulty_score(self) -> int:
        return DIFFICULTY_SCORE_MAP.get(self.difficulty, 2)

    @property
    def estimated_difficulty_from_accuracy(self) -> int:
        accuracy = self.historical_accuracy
        if accuracy >= 0.80:
            return 1
        elif accuracy >= 0.55:
            return 2
        elif accuracy >= 0.30:
            return 3
        else:
            return 4

    @property
    def estimated_difficulty_label_from_accuracy(self) -> DifficultyLevel:
        score = self.estimated_difficulty_from_accuracy
        return SCORE_TO_DIFFICULTY_MAP.get(score, "中等")

    def calibrate_difficulty(self) -> DifficultyCalibrationResult:
        nominal_score = self.difficulty_score
        actual_score = self.estimated_difficulty_from_accuracy
        deviation = actual_score - nominal_score

        thresholds = HISTORICAL_ACCURACY_THRESHOLDS[self.difficulty]
        accuracy = self.historical_accuracy

        if deviation == 0:
            status = "正常"
            suggestion = "难度标定合理"
        elif deviation >= 2:
            status = "严重偏高"
            suggested_difficulty = SCORE_TO_DIFFICULTY_MAP.get(max(1, nominal_score), "中等")
            suggestion = f"建议调整难度或降分，实际难度偏高"
        elif deviation == 1:
            if accuracy < thresholds["low"]:
                status = "实际偏高"
                suggestion = f"建议考虑降分或重新标定难度"
            else:
                status = "正常"
                suggestion = "难度基本合理"
        elif deviation <= -2:
            status = "严重偏低"
            suggested_difficulty = SCORE_TO_DIFFICULTY_MAP.get(min(4, nominal_score), "中等")
            suggestion = f"建议调整难度或升分，实际难度偏低"
        elif deviation == -1:
            if accuracy > thresholds["high"]:
                status = "实际偏低"
                suggestion = f"建议考虑升分或重新标定难度"
            else:
                status = "正常"
                suggestion = "难度基本合理"
        else:
            status = "正常"
            suggestion = "难度标定合理"

        return DifficultyCalibrationResult(
            question_id=self.question_id,
            nominal_difficulty=self.difficulty,
            actual_difficulty=self.estimated_difficulty_label_from_accuracy,
            historical_accuracy=accuracy,
            calibration_status=status,
            deviation_score=deviation,
            suggested_action=suggestion
        )

    def __post_init__(self):
        if self.estimated_time <= 0:
            raise ValueError(f"预计作答时间必须为正数，当前值: {self.estimated_time}")
        if not (0 <= self.historical_accuracy <= 1):
            raise ValueError(f"历史正确率必须在[0, 1]范围内，当前值: {self.historical_accuracy}")
        if self.score <= 0:
            raise ValueError(f"分值必须为正数，当前值: {self.score}")

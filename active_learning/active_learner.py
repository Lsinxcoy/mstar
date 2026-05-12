"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 主动学习                                 ║
║                                                                                  ║
║  主动学习机制 - 主动请求用户验证不确定性高的记忆                               ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


@dataclass
class LearningQuery:
    """
    学习查询
    """
    query_id: str                   # 查询 ID
    program_id: str                 # 相关程序
    question: str                  # 询问问题
    context: str                   # 上下文
    options: list[str] = field(default_factory=list)  # 选项
    correct_answer: str = ""       # 正确答案 (事后填充)
    answered: bool = False         # 是否已回答
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "query_id": self.query_id,
            "program_id": self.program_id,
            "question": self.question,
            "context": self.context,
            "options": self.options,
            "correct_answer": self.correct_answer,
            "answered": self.answered,
            "timestamp": self.timestamp,
        }


@dataclass
class LearningFeedback:
    """
    学习反馈
    """
    query_id: str
    answer: str
    is_correct: bool
    improvement: str = ""           # 改进建议
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "query_id": self.query_id,
            "answer": self.answer,
            "is_correct": self.is_correct,
            "improvement": self.improvement,
            "timestamp": self.timestamp,
        }


class ActiveLearner:
    """
    主动学习器
    
    核心思想:
    - 当程序对某类任务不确定时，主动请求用户验证
    - 用户反馈用于改进程序的适应度
    
    询问类型:
    1. 任务类型确认 - "这是 coding 任务还是 research 任务？"
    2. 答案验证 - "这个回答对你有帮助吗？"
    3. 偏好收集 - "你更喜欢哪种风格的回答？"
    4. 知识补充 - "关于这个主题，你还知道什么？"
    """
    
    # 询问阈值
    UNCERTAINTY_THRESHOLD = 0.3    # 不确定性阈值
    MAX_PENDING_QUERIES = 5        # 最大待处理询问
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/active_learning"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.queries_file = self.storage_dir / "learning_queries.jsonl"
        self.feedback_file = self.storage_dir / "learning_feedback.jsonl"
        
        self.queries_file.touch(exist_ok=True)
        self.feedback_file.touch(exist_ok=True)
    
    def should_query(
        self,
        program_id: str,
        confidence: float,
        context: str = "",
    ) -> bool:
        """
        判断是否应该主动询问
        
        Returns:
            bool
        """
        # 检查待处理询问数量
        pending = self._get_pending_count()
        if pending >= self.MAX_PENDING_QUERIES:
            return False
        
        # 检查不确定性
        if confidence < self.UNCERTAINTY_THRESHOLD:
            return True
        
        return False
    
    def generate_query(
        self,
        program_id: str,
        context: str = "",
        query_type: str = "validation",
    ) -> LearningQuery | None:
        """
        生成学习询问
        
        Args:
            program_id: 程序 ID
            context: 上下文
            query_type: 询问类型
            
        Returns:
            LearningQuery 或 None
        """
        import hashlib
        
        query_id = hashlib.md5(f"{program_id}{datetime.now().isoformat()}".encode()).hexdigest()[:12]
        
        if query_type == "validation":
            question = "这个回答对你有帮助吗？"
            options = ["非常有用", "有一点帮助", "不太有用", "完全没用"]
        
        elif query_type == "task_confirmation":
            question = "这个任务属于哪个类型？"
            options = ["编程开发", "研究调研", "创意创作", "分析总结", "写作编辑"]
        
        elif query_type == "preference":
            question = "你更喜欢哪种风格？"
            options = ["详细解释", "简洁直接", "举例说明", "对比分析"]
        
        elif query_type == "knowledge":
            question = "关于这个主题，你还知道什么？"
            options = []
        
        else:
            question = "这个回答符合你的期望吗？"
            options = ["符合", "基本符合", "不太符合", "不符合"]
        
        query = LearningQuery(
            query_id=query_id,
            program_id=program_id,
            question=question,
            context=context[:500],
            options=options,
        )
        
        # 保存询问
        self._save_query(query)
        
        return query
    
    def receive_feedback(self, feedback: LearningFeedback) -> dict:
        """
        接收用户反馈并更新程序
        
        Returns:
            dict: 改进建议
        """
        # 标记询问为已回答
        self._mark_answered(feedback.query_id)
        
        # 保存反馈
        self._save_feedback(feedback)
        
        # 生成改进建议
        improvements = self._generate_improvements(feedback)
        
        return improvements
    
    def _generate_improvements(self, feedback: LearningFeedback) -> dict:
        """生成改进建议"""
        improvements = {
            "query_id": feedback.query_id,
            "feedback": feedback.to_dict(),
            "suggestions": [],
        }
        
        if not feedback.is_correct:
            improvements["suggestions"].append("需要调整触发关键词")
            improvements["suggestions"].append("可能需要重新分类任务")
        
        if "详细" in feedback.improvement or "更详细" in feedback.improvement:
            improvements["suggestions"].append("增加回答详细程度")
        
        if "简洁" in feedback.improvement or "更简洁" in feedback.improvement:
            improvements["suggestions"].append("减少回答长度")
        
        return improvements
    
    def _get_pending_count(self) -> int:
        """获取待处理询问数量"""
        count = 0
        with open(self.queries_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    if not data.get("answered", False):
                        count += 1
        return count
    
    def _save_query(self, query: LearningQuery):
        """保存询问"""
        with open(self.queries_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(query.to_dict(), ensure_ascii=False) + "\n")
    
    def _mark_answered(self, query_id: str):
        """标记询问为已回答"""
        queries = []
        
        with open(self.queries_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    if data["query_id"] == query_id:
                        data["answered"] = True
                    queries.append(data)
        
        with open(self.queries_file, "w", encoding="utf-8") as f:
            for q in queries:
                f.write(json.dumps(q, ensure_ascii=False) + "\n")
    
    def _save_feedback(self, feedback: LearningFeedback):
        """保存反馈"""
        with open(self.feedback_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(feedback.to_dict(), ensure_ascii=False) + "\n")
    
    def get_active_queries(self) -> list[LearningQuery]:
        """获取活跃询问"""
        queries = []
        
        with open(self.queries_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    if not data.get("answered", False):
                        queries.append(LearningQuery(**data))
        
        return queries[-10:]  # 最近 10 个
    
    def get_feedback_stats(self) -> dict:
        """获取反馈统计"""
        stats = {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "accuracy": 0.0,
        }
        
        with open(self.feedback_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    stats["total"] += 1
                    data = json.loads(line)
                    if data.get("is_correct"):
                        stats["correct"] += 1
                    else:
                        stats["incorrect"] += 1
        
        if stats["total"] > 0:
            stats["accuracy"] = stats["correct"] / stats["total"]
        
        return stats


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_learner: ActiveLearner | None = None


def get_active_learner() -> ActiveLearner:
    global _learner
    if _learner is None:
        _learner = ActiveLearner()
    return _learner


__all__ = [
    "ActiveLearner",
    "LearningQuery",
    "LearningFeedback",
    "get_active_learner",
]

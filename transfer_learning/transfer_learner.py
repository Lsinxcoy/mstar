"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 跨任务迁移学习                             ║
║                                                                                  ║
║  跨任务知识迁移 - 将一个任务学到的知识应用到另一个任务                          ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class TransferKnowledge:
    """
    迁移知识
    """
    source_task: str                # 源任务
    target_task: str               # 目标任务
    knowledge_type: str             # 知识类型
    content: dict                  # 知识内容
    confidence: float              # 置信度
    usage_count: int = 0          # 使用次数
    success_rate: float = 0.5     # 成功率
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "source_task": self.source_task,
            "target_task": self.target_task,
            "knowledge_type": self.knowledge_type,
            "content": self.content,
            "confidence": self.confidence,
            "usage_count": self.usage_count,
            "success_rate": self.success_rate,
            "created_at": self.created_at,
        }


@dataclass
class TransferResult:
    """
    迁移结果
    """
    source_task: str
    target_task: str
    knowledge_used: str            # 使用的知识类型
    applied_successfully: bool
    improvement: float             # 改进程度
    details: str = ""
    
    def to_dict(self) -> dict:
        return {
            "source_task": self.source_task,
            "target_task": self.target_task,
            "knowledge_used": self.knowledge_used,
            "applied_successfully": self.applied_successfully,
            "improvement": self.improvement,
            "details": self.details,
        }


class TransferLearner:
    """
    跨任务迁移学习器
    
    核心思想:
    - 任务 A 学到的知识可能对任务 B 有帮助
    - 例如: coding 学到的调试技巧可能对 debugging 有帮助
    
    迁移类型:
    1. Schema Transfer - 数据结构迁移
    2. Logic Transfer - 逻辑模式迁移
    3. Keyword Transfer - 触发关键词迁移
    4. Priority Transfer - 优先级策略迁移
    """
    
    # 任务相似度矩阵 (手动定义)
    TASK_SIMILARITY = {
        ("coding", "debugging"): 0.9,
        ("coding", "review"): 0.8,
        ("research", "analysis"): 0.85,
        ("creative", "writing"): 0.75,
        ("writing", "analysis"): 0.7,
        ("planning", "analysis"): 0.6,
        ("debugging", "review"): 0.7,
    }
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/transfer_learning"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.knowledge_file = self.storage_dir / "transfer_knowledge.jsonl"
        self.history_file = self.storage_dir / "transfer_history.jsonl"
        
        self.knowledge_file.touch(exist_ok=True)
        self.history_file.touch(exist_ok=True)
        
        self._knowledge_cache: list[TransferKnowledge] = []
        self._load_knowledge()
    
    def _load_knowledge(self):
        """加载知识"""
        self._knowledge_cache = []
        
        with open(self.knowledge_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    self._knowledge_cache.append(TransferKnowledge(**data))
    
    def learn_from_task(
        self,
        task_type: str,
        program: dict,
        evaluation: dict,
    ):
        """
        从任务中学习
        
        从成功执行的任务中提取可迁移的知识
        """
        if not program or not evaluation:
            return []
        
        success_rate = evaluation.get("success_rate", 0)
        if success_rate < 0.7:
            return []  # 只从成功经验中学习
        
        extracted_knowledge = []
        
        # 1. 提取触发关键词
        keywords = program.get("instructions", {}).get("trigger_keywords", [])
        if keywords:
            # 尝试迁移到相似任务
            for similar_task in self._find_similar_tasks(task_type):
                knowledge = TransferKnowledge(
                    source_task=task_type,
                    target_task=similar_task,
                    knowledge_type="keywords",
                    content={"keywords": keywords[:5]},
                    confidence=success_rate * self._get_task_similarity(task_type, similar_task),
                )
                extracted_knowledge.append(knowledge)
        
        # 2. 提取逻辑模式
        logic = program.get("logic", {})
        if logic:
            read_template = logic.get("read_template", "")
            if len(read_template) > 20:
                for similar_task in self._find_similar_tasks(task_type):
                    knowledge = TransferKnowledge(
                        source_task=task_type,
                        target_task=similar_task,
                        knowledge_type="logic",
                        content={"read_template": read_template[:200]},
                        confidence=success_rate * 0.7,
                    )
                    extracted_knowledge.append(knowledge)
        
        # 3. 提取优先级策略
        priority = program.get("instructions", {}).get("priority", 50)
        for similar_task in self._find_similar_tasks(task_type):
            knowledge = TransferKnowledge(
                source_task=task_type,
                target_task=similar_task,
                knowledge_type="priority",
                content={"priority": priority},
                confidence=success_rate * 0.5,
            )
            extracted_knowledge.append(knowledge)
        
        # 保存知识
        for k in extracted_knowledge:
            self._save_knowledge(k)
        
        return extracted_knowledge
    
    def apply_to_task(
        self,
        target_task: str,
        program: dict,
    ) -> TransferResult:
        """
        将迁移知识应用到目标任务
        
        Returns:
            TransferResult
        """
        # 查找相关知识
        relevant_knowledge = [
            k for k in self._knowledge_cache
            if k.target_task == target_task
        ]
        
        if not relevant_knowledge:
            return TransferResult(
                source_task="",
                target_task=target_task,
                knowledge_used="none",
                applied_successfully=False,
                improvement=0.0,
                details="No relevant knowledge found",
            )
        
        # 按置信度排序
        relevant_knowledge.sort(key=lambda k: k.confidence, reverse=True)
        
        best = relevant_knowledge[0]
        
        # 应用知识
        improvements = []
        
        if best.knowledge_type == "keywords":
            new_keywords = best.content.get("keywords", [])
            old_keywords = program.get("instructions", {}).get("trigger_keywords", [])
            
            # 合并关键词
            merged = list(set(old_keywords + new_keywords))[:10]
            program["instructions"]["trigger_keywords"] = merged
            improvements.append("Added keywords from transfer")
        
        elif best.knowledge_type == "logic":
            new_logic = best.content.get("read_template", "")
            if new_logic and not program.get("logic", {}).get("read_template"):
                program.setdefault("logic", {})["read_template"] = new_logic
                improvements.append("Enhanced logic from transfer")
        
        elif best.knowledge_type == "priority":
            new_priority = best.content.get("priority", 50)
            if "instructions" not in program:
                program["instructions"] = {}
            program["instructions"]["priority"] = max(
                program["instructions"].get("priority", 50),
                new_priority
            )
            improvements.append("Increased priority from transfer")
        
        # 更新使用统计
        best.usage_count += 1
        
        # 记录结果
        result = TransferResult(
            source_task=best.source_task,
            target_task=target_task,
            knowledge_used=best.knowledge_type,
            applied_successfully=True,
            improvement=best.confidence * 0.1,  # 估算改进
            details="; ".join(improvements),
        )
        
        self._save_history(result)
        self._save_knowledge(best)  # 更新缓存
        
        return result
    
    def _find_similar_tasks(self, task_type: str) -> list[str]:
        """查找相似任务"""
        similar = []
        
        for (t1, t2), sim in self.TASK_SIMILARITY.items():
            if sim > 0.5:
                if t1 == task_type:
                    similar.append(t2)
                elif t2 == task_type:
                    similar.append(t1)
        
        return similar
    
    def _get_task_similarity(self, task1: str, task2: str) -> float:
        """获取任务相似度"""
        if task1 == task2:
            return 1.0
        
        key = (task1, task2)
        reverse_key = (task2, task1)
        
        return self.TASK_SIMILARITY.get(key, self.TASK_SIMILARITY.get(reverse_key, 0.3))
    
    def _save_knowledge(self, knowledge: TransferKnowledge):
        """保存知识"""
        with open(self.knowledge_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(knowledge.to_dict(), ensure_ascii=False) + "\n")
        
        # 更新缓存
        self._knowledge_cache.append(knowledge)
    
    def _save_history(self, result: TransferResult):
        """保存历史"""
        with open(self.history_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")
    
    def get_transfer_stats(self) -> dict:
        """获取迁移统计"""
        return {
            "total_knowledge": len(self._knowledge_cache),
            "by_type": self._count_by_type(),
            "by_task": self._count_by_task(),
            "high_confidence": sum(1 for k in self._knowledge_cache if k.confidence > 0.7),
        }
    
    def _count_by_type(self) -> dict:
        counts = {}
        for k in self._knowledge_cache:
            counts[k.knowledge_type] = counts.get(k.knowledge_type, 0) + 1
        return counts
    
    def _count_by_task(self) -> dict:
        counts = {}
        for k in self._knowledge_cache:
            counts[k.target_task] = counts.get(k.target_task, 0) + 1
        return counts


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_learner: TransferLearner | None = None


def get_transfer_learner() -> TransferLearner:
    global _learner
    if _learner is None:
        _learner = TransferLearner()
    return _learner


__all__ = [
    "TransferLearner",
    "TransferKnowledge",
    "TransferResult",
    "get_transfer_learner",
]

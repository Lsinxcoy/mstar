"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Evaluator                                      ║
║                                                                                  ║
║  MSTAR 任务 Episode 评估器                                                       ║
║  在真实任务上评估 MemoryProgram 的效果                                           ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class EvaluationResult(Enum):
    """评估结果"""
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILURE = "failure"
    ERROR = "error"


class FailureType(Enum):
    """失败类型"""
    COMPILE_ERROR = "compile_error"
    RUNTIME_ERROR = "runtime_error"
    LOGIC_ERROR = "logic_error"
    QUALITY_ERROR = "quality_error"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


@dataclass
class Episode:
    """
    任务 Episode - 一次完整的任务执行记录
    
    包含:
    - 输入: query, context
    - 输出: response, memory_used
    - 结果: success, metrics
    """
    episode_id: str
    program_id: str
    timestamp: str
    
    # Input
    query: str
    context: dict = field(default_factory=dict)
    
    # Output
    response: str = ""
    memory_used: list[str] = field(default_factory=list)  # 使用的 MemoryProgram IDs
    
    # Result
    success: bool = False
    result: EvaluationResult = EvaluationResult.FAILURE
    
    # Metrics
    latency_ms: float = 0.0
    tokens_used: int = 0
    quality_score: float = 0.0
    
    # Errors
    failure_type: FailureType | None = None
    error_message: str = ""
    
    # Meta
    user_feedback: str | None = None
    tags: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "episode_id": self.episode_id,
            "program_id": self.program_id,
            "timestamp": self.timestamp,
            "query": self.query,
            "context": self.context,
            "response": self.response,
            "memory_used": self.memory_used,
            "success": self.success,
            "result": self.result.value,
            "latency_ms": self.latency_ms,
            "tokens_used": self.tokens_used,
            "quality_score": self.quality_score,
            "failure_type": self.failure_type.value if self.failure_type else None,
            "error_message": self.error_message,
            "user_feedback": self.user_feedback,
            "tags": self.tags,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Episode":
        failure_type = None
        if data.get("failure_type"):
            failure_type = FailureType(data["failure_type"])
        
        return cls(
            episode_id=data["episode_id"],
            program_id=data["program_id"],
            timestamp=data["timestamp"],
            query=data["query"],
            context=data.get("context", {}),
            response=data.get("response", ""),
            memory_used=data.get("memory_used", []),
            success=data.get("success", False),
            result=EvaluationResult(data.get("result", "failure")),
            latency_ms=data.get("latency_ms", 0.0),
            tokens_used=data.get("tokens_used", 0),
            quality_score=data.get("quality_score", 0.0),
            failure_type=failure_type,
            error_message=data.get("error_message", ""),
            user_feedback=data.get("user_feedback"),
            tags=data.get("tags", []),
        )


@dataclass
class EvaluationReport:
    """评估报告"""
    program_id: str
    episode_count: int
    success_count: int
    failure_count: int
    
    # Metrics
    avg_latency_ms: float
    avg_quality_score: float
    avg_fitness: float
    
    # Failure Analysis
    failure_types: dict[str, int]
    common_errors: list[str]
    
    # Recommendations
    recommendations: list[str]
    
    # Fitness
    fitness_score: float
    confidence: float  # 评估置信度 (基于 episode 数量)
    
    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "episode_count": self.episode_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "avg_latency_ms": self.avg_latency_ms,
            "avg_quality_score": self.avg_quality_score,
            "avg_fitness": self.avg_fitness,
            "failure_types": self.failure_types,
            "common_errors": self.common_errors,
            "recommendations": self.recommendations,
            "fitness_score": self.fitness_score,
            "confidence": self.confidence,
        }


class Evaluator:
    """
    MSTAR Evaluator - 在任务 Episode 上评估 MemoryProgram
    
    职责:
    1. 记录 Episode
    2. 计算 Fitness Score
    3. 生成评估报告
    4. 分析失败原因
    """
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/evaluator"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Episodes 存储
        self.episodes_file = self.storage_dir / "episodes.jsonl"
        self.episodes_file.touch(exist_ok=True)
        
        # 内存缓存
        self._episodes_cache: dict[str, list[Episode]] = {}  # program_id -> episodes
    
    def record_episode(
        self,
        program_id: str,
        query: str,
        response: str = "",
        success: bool = False,
        latency_ms: float = 0.0,
        quality_score: float = 0.0,
        memory_used: list[str] | None = None,
        failure_type: FailureType | None = None,
        error_message: str = "",
        context: dict | None = None,
        tags: list[str] | None = None,
    ) -> Episode:
        """
        记录一个 Episode
        
        Args:
            program_id: 使用的 MemoryProgram ID
            query: 用户查询
            response: 系统响应
            success: 是否成功
            latency_ms: 延迟 (毫秒)
            quality_score: 质量分数 [0, 1]
            memory_used: 使用的记忆程序列表
            failure_type: 失败类型
            error_message: 错误信息
            context: 上下文
            tags: 标签
            
        Returns:
            Episode: 创建的 Episode
        """
        import hashlib
        
        # 生成 episode_id
        episode_id = hashlib.md5(
            f"{program_id}{query}{time.time()}".encode()
        ).hexdigest()[:12]
        
        episode = Episode(
            episode_id=episode_id,
            program_id=program_id,
            timestamp=datetime.now().isoformat(),
            query=query,
            context=context or {},
            response=response,
            memory_used=memory_used or [],
            success=success,
            result=EvaluationResult.SUCCESS if success else EvaluationResult.FAILURE,
            latency_ms=latency_ms,
            quality_score=quality_score,
            failure_type=failure_type,
            error_message=error_message,
            tags=tags or [],
        )
        
        # 写入文件
        with open(self.episodes_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(episode.to_dict()) + "\n")
        
        # 更新缓存
        if program_id not in self._episodes_cache:
            self._episodes_cache[program_id] = []
        self._episodes_cache[program_id].append(episode)
        
        return episode
    
    def get_program_episodes(
        self,
        program_id: str,
        limit: int = 100,
    ) -> list[Episode]:
        """
        获取程序的 Episodes
        
        Args:
            program_id: 程序 ID
            limit: 最多返回数量
            
        Returns:
            list[Episode]
        """
        # 从缓存或文件读取
        if program_id in self._episodes_cache:
            episodes = self._episodes_cache[program_id]
        else:
            episodes = []
            with open(self.episodes_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        ep_data = json.loads(line)
                        if ep_data["program_id"] == program_id:
                            episodes.append(Episode.from_dict(ep_data))
            self._episodes_cache[program_id] = episodes
        
        # 返回最近的 episodes
        return episodes[-limit:]
    
    def evaluate_program(self, program_id: str) -> EvaluationReport:
        """
        评估程序
        
        Args:
            program_id: 程序 ID
            
        Returns:
            EvaluationReport: 评估报告
        """
        episodes = self.get_program_episodes(program_id)
        
        if not episodes:
            return EvaluationReport(
                program_id=program_id,
                episode_count=0,
                success_count=0,
                failure_count=0,
                avg_latency_ms=0,
                avg_quality_score=0,
                avg_fitness=0,
                failure_types={},
                common_errors=[],
                recommendations=["需要更多评估数据"],
                fitness_score=0,
                confidence=0,
            )
        
        # 统计数据
        success_count = sum(1 for ep in episodes if ep.success)
        failure_count = len(episodes) - success_count
        
        # 平均值
        avg_latency = sum(ep.latency_ms for ep in episodes) / len(episodes)
        avg_quality = sum(ep.quality_score for ep in episodes) / len(episodes)
        
        # 失败类型统计
        failure_types: dict[str, int] = {}
        errors: list[str] = []
        for ep in episodes:
            if not ep.success:
                if ep.failure_type:
                    ft = ep.failure_type.value
                    failure_types[ft] = failure_types.get(ft, 0) + 1
                if ep.error_message:
                    errors.append(ep.error_message[:100])
        
        # 计算 Fitness (基于成功率 + 质量)
        success_rate = success_count / len(episodes)
        fitness = 0.7 * success_rate + 0.3 * avg_quality
        
        # 置信度 (基于 episode 数量)
        confidence = min(1.0, len(episodes) / 20)  # 20 个 episodes 达到最高置信度
        
        # 生成建议
        recommendations = self._generate_recommendations(
            episodes, failure_types, avg_latency, avg_quality
        )
        
        return EvaluationReport(
            program_id=program_id,
            episode_count=len(episodes),
            success_count=success_count,
            failure_count=failure_count,
            avg_latency_ms=avg_latency,
            avg_quality_score=avg_quality,
            avg_fitness=fitness,
            failure_types=failure_types,
            common_errors=errors[:5],
            recommendations=recommendations,
            fitness_score=fitness,
            confidence=confidence,
        )
    
    def _generate_recommendations(
        self,
        episodes: list[Episode],
        failure_types: dict[str, int],
        avg_latency: float,
        avg_quality: float,
    ) -> list[str]:
        """生成改进建议"""
        recommendations = []
        
        # 基于失败类型
        if (failure_types.get("timeout") or 0) > 0:
            recommendations.append("考虑优化响应速度，当前延迟较高")
        
        if (failure_types.get("quality_error") or 0) > 0:
            recommendations.append("质量分数较低，建议改进 Logic 部分")
        
        if (failure_types.get("runtime_error") or 0) > 0:
            recommendations.append("存在运行时错误，需要检查程序代码")
        
        # 基于延迟
        if avg_latency > 5000:  # 5 秒
            recommendations.append("延迟过高 (>5s)，建议添加缓存或优化逻辑")
        
        # 基于质量
        if avg_quality < 0.5:
            recommendations.append("质量分数偏低，建议更新 Instructions")
        
        # 基于成功率
        success_rate = sum(1 for ep in episodes if ep.success) / len(episodes)
        if success_rate < 0.5:
            recommendations.append("成功率较低 (<50%)，建议触发变异生成新版本")
        
        if not recommendations:
            recommendations.append("程序表现良好，继续监控")
        
        return recommendations
    
    def get_all_stats(self) -> dict:
        """获取所有程序的统计"""
        # 读取所有 episodes
        program_stats: dict[str, dict] = {}
        
        with open(self.episodes_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    ep_data = json.loads(line)
                    pid = ep_data["program_id"]
                    
                    if pid not in program_stats:
                        program_stats[pid] = {
                            "count": 0,
                            "success": 0,
                            "failure": 0,
                            "total_latency": 0,
                            "total_quality": 0,
                        }
                    
                    stats = program_stats[pid]
                    stats["count"] += 1
                    if ep_data["success"]:
                        stats["success"] += 1
                    else:
                        stats["failure"] += 1
                    stats["total_latency"] += ep_data.get("latency_ms", 0)
                    stats["total_quality"] += ep_data.get("quality_score", 0)
        
        # 计算平均值
        result = {}
        for pid, stats in program_stats.items():
            count = stats["count"]
            result[pid] = {
                "episode_count": count,
                "success_rate": stats["success"] / count if count > 0 else 0,
                "avg_latency_ms": stats["total_latency"] / count if count > 0 else 0,
                "avg_quality": stats["total_quality"] / count if count > 0 else 0,
            }
        
        return result
    
    def simulate_episode(
        self,
        program_id: str,
        query: str,
        response: str = "Test response",
        success: bool = True,
    ) -> Episode:
        """
        模拟一个 Episode (用于测试)
        
        Args:
            program_id: 程序 ID
            query: 查询
            response: 响应
            success: 是否成功
            
        Returns:
            Episode
        """
        return self.record_episode(
            program_id=program_id,
            query=query,
            response=response,
            success=success,
            latency_ms=100 + (hash(query) % 1000),  # 模拟延迟
            quality_score=0.5 + (hash(query) % 50) / 100,  # 模拟质量
            memory_used=[program_id],
        )


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_evaluator: Evaluator | None = None


def get_evaluator() -> Evaluator:
    """获取默认 Evaluator"""
    global _evaluator
    if _evaluator is None:
        _evaluator = Evaluator()
    return _evaluator


__all__ = [
    "Evaluator",
    "Episode",
    "EvaluationReport",
    "EvaluationResult",
    "FailureType",
    "get_evaluator",
]

"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 遗忘机制                                 ║
║                                                                                  ║
║  自动淘汰低价值程序 - 保持程序池健康                                          ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


@dataclass
class ForgetCandidate:
    """
    遗忘候选
    """
    program_id: str                 # 程序 ID
    fitness_score: float           # 适应度分数
    usage_count: int              # 使用次数
    last_used: str                # 最后使用时间
    stale_days: int               # 闲置天数
    reason: str                   # 遗忘原因
    
    # 评分
    forget_score: float = 0.0     # 遗忘评分 (越高越应该遗忘)
    
    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "fitness_score": self.fitness_score,
            "usage_count": self.usage_count,
            "last_used": self.last_used,
            "stale_days": self.stale_days,
            "reason": self.reason,
            "forget_score": self.forget_score,
        }


@dataclass
class ForgetResult:
    """
    遗忘结果
    """
    program_id: str
    forget_score: float
    reason: str
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "forget_score": self.forget_score,
            "reason": self.reason,
            "timestamp": self.timestamp,
        }


class ForgettingMechanism:
    """
    遗忘机制
    
    核心思想:
    - 不是所有记忆都是好的
    - 低价值的记忆应该被遗忘，释放空间给更有价值的
    - 保持程序池的健康和效率
    
    遗忘策略:
    1. 低适应度 - fitness_score < threshold
    2. 长期闲置 - stale_days > max_stale_days
    3. 零使用 - usage_count == 0 且创建已久
    4. 高错误率 - 持续失败
    5. 冗余程序 - 与其他程序高度相似
    """
    
    # 遗忘阈值
    FITNESS_THRESHOLD = 0.2        # 适应度阈值
    MAX_STALE_DAYS = 90            # 最大闲置天数
    MAX_AGE_DAYS = 180             # 最大年龄
    USAGE_THRESHOLD = 0            # 使用次数阈值
    
    # 遗忘评分权重
    WEIGHT_FITNESS = 0.4          # 适应度权重
    WEIGHT_STALE = 0.3            # 闲置权重
    WEIGHT_USAGE = 0.3            # 使用权重
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/forgetting"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.history_file = self.storage_dir / "forget_history.jsonl"
        self.history_file.touch(exist_ok=True)
    
    def evaluate_programs(self) -> list[ForgetCandidate]:
        """
        评估所有程序，生成遗忘候选
        
        Returns:
            list[ForgetCandidate]
        """
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        candidates = []
        
        if not programs_dir.exists():
            return candidates
        
        now = datetime.now()
        
        for program_file in programs_dir.glob("*.json"):
            try:
                data = json.loads(program_file.read_text())
                
                program_id = data.get("program_id", "")
                
                # 跳过精英程序 (高适应度)
                fitness = data.get("evolution", {}).get("fitness_score", 0.5)
                if fitness > 0.8:
                    continue
                
                # 计算各项指标
                usage_count = data.get("evolution", {}).get("episode_count", 0)
                
                # 最后更新时间
                updated_at = data.get("evolution", {}).get("updated_at", "")
                if updated_at:
                    try:
                        last_used = datetime.fromisoformat(updated_at)
                        stale_days = (now - last_used).days
                    except:
                        stale_days = 999
                else:
                    stale_days = 999
                
                # 创建时间
                created_at = data.get("evolution", {}).get("created_at", "")
                if created_at:
                    try:
                        created = datetime.fromisoformat(created_at)
                        age_days = (now - created).days
                    except:
                        age_days = 999
                else:
                    age_days = 999
                
                # 计算遗忘评分
                forget_score = self._calculate_forget_score(
                    fitness=fitness,
                    usage_count=usage_count,
                    stale_days=stale_days,
                    age_days=age_days,
                )
                
                # 生成原因
                reasons = []
                if fitness < self.FITNESS_THRESHOLD:
                    reasons.append(f"Low fitness ({fitness:.2f})")
                if stale_days > self.MAX_STALE_DAYS:
                    reasons.append(f"Stale ({stale_days}d)")
                if age_days > self.MAX_AGE_DAYS:
                    reasons.append(f"Old ({age_days}d)")
                if usage_count == 0 and age_days > 30:
                    reasons.append("Never used")
                
                if reasons:
                    candidate = ForgetCandidate(
                        program_id=program_id,
                        fitness_score=fitness,
                        usage_count=usage_count,
                        last_used=updated_at,
                        stale_days=stale_days,
                        reason="; ".join(reasons),
                        forget_score=forget_score,
                    )
                    candidates.append(candidate)
                    
            except Exception:
                continue
        
        # 按遗忘评分排序
        candidates.sort(key=lambda c: c.forget_score, reverse=True)
        
        return candidates
    
    def _calculate_forget_score(
        self,
        fitness: float,
        usage_count: int,
        stale_days: int,
        age_days: int,
    ) -> float:
        """计算遗忘评分"""
        # 适应度分数 (越低越应该遗忘)
        fitness_component = (1.0 - fitness) * self.WEIGHT_FITNESS
        
        # 闲置分数 (越久越应该遗忘)
        stale_component = min(1.0, stale_days / self.MAX_STALE_DAYS) * self.WEIGHT_STALE
        
        # 使用分数 (越少使用越应该遗忘)
        if usage_count == 0:
            usage_component = 0.5
        else:
            usage_component = max(0, 1.0 - usage_count / 100) * 0.5
        usage_component *= self.WEIGHT_USAGE
        
        return fitness_component + stale_component + usage_component
    
    def prune_programs(
        self,
        max_to_prune: int = 10,
        min_forget_score: float = 0.3,
    ) -> list[ForgetResult]:
        """
        修剪程序
        
        Args:
            max_to_prune: 最多修剪数量
            min_forget_score: 最小遗忘评分
            
        Returns:
            list[ForgetResult]
        """
        candidates = self.evaluate_programs()
        
        # 过滤低分
        candidates = [c for c in candidates if c.forget_score >= min_forget_score]
        
        # 限制数量
        candidates = candidates[:max_to_prune]
        
        results = []
        
        for candidate in candidates:
            # 执行遗忘
            result = self._forget_program(candidate)
            if result:
                results.append(result)
        
        return results
    
    def _forget_program(self, candidate: ForgetCandidate) -> ForgetResult | None:
        """执行遗忘"""
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        program_file = programs_dir / f"{candidate.program_id}.json"
        
        if not program_file.exists():
            return None
        
        try:
            # 读取程序
            data = json.loads(program_file.read_text())
            
            # 标记为遗忘
            data["status"] = "forgotten"
            data["forgotten_at"] = datetime.now().isoformat()
            data["forget_reason"] = candidate.reason
            data["forget_score"] = candidate.forget_score
            
            # 保存
            program_file.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
            
            # 记录历史
            result = ForgetResult(
                program_id=candidate.program_id,
                forget_score=candidate.forget_score,
                reason=candidate.reason,
            )
            
            self._save_history(result)
            
            return result
            
        except Exception:
            return None
    
    def restore_program(self, program_id: str) -> bool:
        """恢复被遗忘的程序"""
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        program_file = programs_dir / f"{program_id}.json"
        
        if not program_file.exists():
            return False
        
        try:
            data = json.loads(program_file.read_text())
            
            if data.get("status") == "forgotten":
                data["status"] = "active"
                data["restored_at"] = datetime.now().isoformat()
                data.pop("forgotten_at", None)
                data.pop("forget_reason", None)
                data.pop("forget_score", None)
                
                program_file.write_text(
                    json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8"
                )
                
                return True
                
        except Exception:
            pass
        
        return False
    
    def _save_history(self, result: ForgetResult):
        """保存历史"""
        with open(self.history_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")
    
    def get_forgetting_stats(self) -> dict:
        """获取遗忘统计"""
        forgotten = []
        restored = []
        
        with open(self.history_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    forgotten.append(data)
        
        return {
            "total_forgotten": len(forgotten),
            "recent_forgotten": forgotten[-10:] if forgotten else [],
            "avg_forget_score": sum(f.get("forget_score", 0) for f in forgotten) / len(forgotten) if forgotten else 0,
        }
    
    def get_forget_candidates(self, limit: int = 20) -> list[ForgetCandidate]:
        """获取遗忘候选"""
        return self.evaluate_programs()[:limit]


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_forgetting: ForgettingMechanism | None = None


def get_forgetting_mechanism() -> ForgettingMechanism:
    global _forgetting
    if _forgetting is None:
        _forgetting = ForgettingMechanism()
    return _forgetting


def prune_programs(max_to_prune: int = 10) -> list[ForgetResult]:
    """快捷修剪"""
    return get_forgetting_mechanism().prune_programs(max_to_prune)


__all__ = [
    "ForgettingMechanism",
    "ForgetCandidate",
    "ForgetResult",
    "get_forgetting_mechanism",
    "prune_programs",
]

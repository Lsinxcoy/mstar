"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Memory Router                               ║
║                                                                                  ║
║  记忆路由器 - 根据任务类型路由到专用 MemoryProgram                               ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class RouteStrategy(Enum):
    """路由策略"""
    PRECISE = "precise"             # 精确匹配
    BROAD = "broad"                 # 宽泛匹配
    ADAPTIVE = "adaptive"           # 自适应


@dataclass
class RoutingDecision:
    """
    路由决策
    """
    program_id: str                  # 选中的程序
    score: float                    # 匹配分数
    strategy: RouteStrategy          # 使用策略
    alternative_programs: list[str] = field(default_factory=list)  # 备选
    routing_reason: str = ""        # 路由原因
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "score": self.score,
            "strategy": self.strategy.value,
            "alternative_programs": self.alternative_programs,
            "routing_reason": self.routing_reason,
            "timestamp": self.timestamp,
        }


class MemoryRouter:
    """
    Memory Router - 记忆路由器
    
    职责:
    1. 根据任务类型路由到专用程序
    2. 管理动态记忆池
    3. 跟踪路由决策
    """
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/memory_router"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.route_history_file = self.storage_dir / "route_history.jsonl"
        self.route_history_file.touch(exist_ok=True)
        
        self.dynamic_pool_file = self.storage_dir / "dynamic_pool.json"
        
        # 加载动态池
        self._dynamic_pool: dict[str, list[str]] = {}
        self._load_dynamic_pool()
    
    def _load_dynamic_pool(self):
        """加载动态池"""
        if self.dynamic_pool_file.exists():
            try:
                self._dynamic_pool = json.loads(self.dynamic_pool_file.read_text())
            except Exception:
                self._dynamic_pool = {}
    
    def _save_dynamic_pool(self):
        """保存动态池"""
        self.dynamic_pool_file.write_text(
            json.dumps(self._dynamic_pool, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    
    def route(
        self,
        query: str,
        task_type: str,
        context: dict = None,
        strategy: RouteStrategy = RouteStrategy.ADAPTIVE,
    ) -> RoutingDecision:
        """
        路由任务到专用程序
        
        Args:
            query: 用户查询
            task_type: 任务类型
            context: 上下文
            strategy: 路由策略
            
        Returns:
            RoutingDecision
        """
        # 获取候选程序
        candidates = self._get_candidates(task_type, query)
        
        if not candidates:
            # 回退到通用程序
            return self._fallback_to_general(query)
        
        # 计算分数
        scored = []
        for program_id, program in candidates:
            score = self._calculate_score(
                program_id, program, query, task_type, context
            )
            scored.append((program_id, score, program))
        
        # 排序
        scored.sort(key=lambda x: x[1], reverse=True)
        
        # 选择最佳
        best = scored[0]
        program_id, score, program = best
        
        # 记录路由
        decision = RoutingDecision(
            program_id=program_id,
            score=score,
            strategy=strategy,
            alternative_programs=[p[0] for p in scored[1:5]],
            routing_reason=self._explain_routing(program, query, task_type),
        )
        
        # 更新动态池
        self._update_dynamic_pool(task_type, program_id)
        
        # 保存历史
        self._save_routing(query, task_type, decision)
        
        return decision
    
    def _get_candidates(
        self,
        task_type: str,
        query: str,
    ) -> list[tuple[str, dict]]:
        """获取候选程序"""
        candidates = []
        
        # 1. 从动态池获取
        if task_type in self._dynamic_pool:
            program_ids = self._dynamic_pool[task_type][:5]
            for pid in program_ids:
                program = self._load_program(pid)
                if program:
                    candidates.append((pid, program))
        
        # 2. 从注册表获取
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        
        if programs_dir.exists():
            for program_file in programs_dir.glob("*.json"):
                try:
                    program = json.loads(program_file.read_text())
                    program_id = program.get("program_id", "")
                    
                    # 检查是否已添加
                    if any(p[0] == program_id for p in candidates):
                        continue
                    
                    # 检查任务类型匹配
                    domain = program.get("schema", {}).get("domain", "general")
                    
                    if self._matches_task_type(program, task_type, query):
                        candidates.append((program_id, program))
                        
                except Exception:
                    continue
        
        return candidates
    
    def _matches_task_type(
        self,
        program: dict,
        task_type: str,
        query: str,
    ) -> bool:
        """检查程序是否匹配任务类型"""
        # 检查领域
        domain = program.get("schema", {}).get("domain", "")
        
        type_domain_map = {
            "coding": ["coding", "dev", "system"],
            "research": ["research", "knowledge"],
            "creative": ["creative"],
            "analysis": ["analysis"],
            "writing": ["writing"],
            "planning": ["planning"],
            "debugging": ["debugging", "debug"],
            "review": ["review"],
        }
        
        if task_type in type_domain_map:
            if domain in type_domain_map[task_type]:
                return True
        
        # 检查关键词
        keywords = program.get("instructions", {}).get("trigger_keywords", [])
        query_lower = query.lower()
        
        for keyword in keywords:
            if keyword.lower() in query_lower:
                return True
        
        return False
    
    def _calculate_score(
        self,
        program_id: str,
        program: dict,
        query: str,
        task_type: str,
        context: dict = None,
    ) -> float:
        """计算匹配分数"""
        score = 0.0
        
        # 1. 适应度分数 (40%)
        fitness = program.get("evolution", {}).get("fitness_score", 0.5)
        score += fitness * 0.4
        
        # 2. 关键词匹配 (30%)
        keywords = program.get("instructions", {}).get("trigger_keywords", [])
        query_lower = query.lower()
        
        matched = sum(1 for kw in keywords if kw.lower() in query_lower)
        if keywords:
            keyword_score = matched / len(keywords)
        else:
            keyword_score = 0
        score += keyword_score * 0.3
        
        # 3. 优先级 (20%)
        priority = program.get("instructions", {}).get("priority", 50)
        priority_score = priority / 100.0
        score += priority_score * 0.2
        
        # 4. 使用频率 (10%)
        usage_count = program.get("evolution", {}).get("episode_count", 0)
        usage_score = min(1.0, usage_count / 100)
        score += usage_score * 0.1
        
        return score
    
    def _explain_routing(
        self,
        program: dict,
        query: str,
        task_type: str,
    ) -> str:
        """解释路由决策"""
        reasons = []
        
        # 适应度
        fitness = program.get("evolution", {}).get("fitness_score", 0)
        reasons.append(f"适应度 {fitness:.2f}")
        
        # 匹配关键词
        keywords = program.get("instructions", {}).get("trigger_keywords", [])
        query_lower = query.lower()
        matched = [kw for kw in keywords if kw.lower() in query_lower]
        if matched:
            reasons.append(f"匹配 {len(matched)} 个关键词")
        
        # 任务类型
        domain = program.get("schema", {}).get("domain", "general")
        reasons.append(f"领域: {domain}")
        
        return "; ".join(reasons)
    
    def _fallback_to_general(self, query: str) -> RoutingDecision:
        """回退到通用程序"""
        # 查找通用程序
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        
        general_programs = []
        for program_file in programs_dir.glob("*.json"):
            try:
                program = json.loads(program_file.read_text())
                domain = program.get("schema", {}).get("domain", "general")
                
                if domain == "general":
                    fitness = program.get("evolution", {}).get("fitness_score", 0)
                    general_programs.append((program.get("program_id"), fitness, program))
            except Exception:
                continue
        
        if general_programs:
            general_programs.sort(key=lambda x: x[1], reverse=True)
            best = general_programs[0]
            
            return RoutingDecision(
                program_id=best[0],
                score=best[1],
                strategy=RouteStrategy.BROAD,
                routing_reason="Fallback to general program",
            )
        
        return RoutingDecision(
            program_id="default",
            score=0.0,
            strategy=RouteStrategy.BROAD,
            routing_reason="No matching program found",
        )
    
    def _load_program(self, program_id: str) -> dict | None:
        """加载程序"""
        program_file = Path.home() / f".hermes/mstar/registry/programs/{program_id}.json"
        
        if not program_file.exists():
            return None
        
        try:
            return json.loads(program_file.read_text())
        except Exception:
            return None
    
    def _update_dynamic_pool(self, task_type: str, program_id: str):
        """更新动态池"""
        if task_type not in self._dynamic_pool:
            self._dynamic_pool[task_type] = []
        
        # 将程序移到最前面
        if program_id in self._dynamic_pool[task_type]:
            self._dynamic_pool[task_type].remove(program_id)
        
        self._dynamic_pool[task_type].insert(0, program_id)
        
        # 保持最多 20 个
        self._dynamic_pool[task_type] = self._dynamic_pool[task_type][:20]
        
        self._save_dynamic_pool()
    
    def _save_routing(
        self,
        query: str,
        task_type: str,
        decision: RoutingDecision,
    ):
        """保存路由历史"""
        entry = {
            "query": query[:200],
            "task_type": task_type,
            "program_id": decision.program_id,
            "score": decision.score,
            "strategy": decision.strategy.value,
            "timestamp": decision.timestamp,
        }
        
        with open(self.route_history_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def get_routing_stats(self) -> dict:
        """获取路由统计"""
        stats = {
            "total": 0,
            "by_task_type": {},
            "by_program": {},
            "avg_score": 0.0,
        }
        
        scores = []
        
        if self.route_history_file.exists():
            with open(self.route_history_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        stats["total"] += 1
                        entry = json.loads(line)
                        
                        tt = entry.get("task_type", "unknown")
                        stats["by_task_type"][tt] = stats["by_task_type"].get(tt, 0) + 1
                        
                        pid = entry.get("program_id", "unknown")
                        stats["by_program"][pid] = stats["by_program"].get(pid, 0) + 1
                        
                        scores.append(entry.get("score", 0))
        
        if scores:
            stats["avg_score"] = sum(scores) / len(scores)
        
        return stats
    
    def get_dynamic_pool(self) -> dict[str, list[str]]:
        """获取动态池"""
        return self._dynamic_pool.copy()


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_router: MemoryRouter | None = None


def get_router() -> MemoryRouter:
    """获取默认路由器"""
    global _router
    if _router is None:
        _router = MemoryRouter()
    return _router


def route_task(
    query: str,
    task_type: str,
    context: dict = None,
    strategy: RouteStrategy = RouteStrategy.ADAPTIVE,
) -> RoutingDecision:
    """快捷路由函数"""
    return get_router().route(query, task_type, context, strategy)


__all__ = [
    "MemoryRouter",
    "RoutingDecision",
    "RouteStrategy",
    "get_router",
    "route_task",
]

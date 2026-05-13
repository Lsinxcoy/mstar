"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Population Manager                              ║
║                                                                                  ║
║  MSTAR 程序池管理器 - 管理程序的进化、淘汰和部署                                   ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import random
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Iterator


class SelectionStrategy(Enum):
    """选择策略"""
    FITNESS_PROPORTIONATE = "fitness_proportionate"  # 适应度比例
    TOURNAMENT = "tournament"                         # 锦标赛
    RANK = "rank"                                    # 排名
    RANDOM = "random"                                # 随机


from enum import Enum


@dataclass
class PopulationStats:
    """种群统计"""
    total_programs: int
    active_count: int
    evaluating_count: int
    deprecated_count: int
    
    avg_fitness: float
    best_fitness: float
    worst_fitness: float
    
    total_episodes: int
    avg_episodes_per_program: float
    
    mutation_count: int
    generation: int
    
    def to_dict(self) -> dict:
        return {
            "total_programs": self.total_programs,
            "active_count": self.active_count,
            "evaluating_count": self.evaluating_count,
            "deprecated_count": self.deprecated_count,
            "avg_fitness": self.avg_fitness,
            "best_fitness": self.best_fitness,
            "worst_fitness": self.worst_fitness,
            "total_episodes": self.total_episodes,
            "avg_episodes_per_program": self.avg_episodes_per_program,
            "mutation_count": self.mutation_count,
            "generation": self.generation,
        }


class PopulationManager:
    """
    MSTAR Population Manager - 程序池管理器
    
    职责:
    1. 管理程序池 (添加/删除/更新)
    2. 选择父程序进行变异
    3. 淘汰低适应度程序
    4. 部署最佳程序
    5. 跟踪进化代数
    """
    
    # 配置
    MAX_POOL_SIZE = 100                    # 最大池大小
    MIN_POOL_SIZE = 10                     # 最小池大小
    ELITE_COUNT = 5                        # 精英数量 (不淘汰)
    DEPRICATION_THRESHOLD = 0.2            # 淘汰阈值
    EVALUATION_MIN_EPISODES = 3            # 最少评估次数才能淘汰
    
    def __init__(self, registry_dir: Path | str = None):
        if registry_dir is None:
            registry_dir = Path.home() / ".hermes/mstar/registry"
        
        self.registry_dir = Path(registry_dir)
        self.programs_dir = self.registry_dir / "programs"
        self.programs_dir.mkdir(parents=True, exist_ok=True)
        
        self.stats_file = self.registry_dir / "population_stats.json"
        
        # 加载种群统计
        self.generation = 0
        self.mutation_count = 0
        self._load_stats()
    
    def _load_stats(self):
        """加载统计"""
        if self.stats_file.exists():
            try:
                data = json.loads(self.stats_file.read_text())
                self.generation = data.get("generation", 0)
                self.mutation_count = data.get("mutation_count", 0)
            except Exception:
                pass
    
    def _save_stats(self):
        """保存统计"""
        data = {
            "generation": self.generation,
            "mutation_count": self.mutation_count,
            "last_updated": datetime.now().isoformat(),
        }
        self.stats_file.write_text(json.dumps(data))
    
    def add_program(self, program: dict) -> bool:
        """
        添加程序到池
        
        Args:
            program: MemoryProgram JSON
            
        Returns:
            bool: 是否成功
        """
        program_id = program.get("program_id")
        if not program_id:
            return False
        
        # 检查池大小
        if len(self) >= self.MAX_POOL_SIZE:
            # 尝试淘汰低适应度程序
            self._deprecate_low_fitness()
        
        # 保存程序
        program_file = self.programs_dir / f"{program_id}.json"
        program_file.write_text(
            json.dumps(program, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        
        # 更新索引
        self._update_index(program)
        
        return True
    
    def get_program(self, program_id: str) -> dict | None:
        """获取程序"""
        program_file = self.programs_dir / f"{program_id}.json"
        if not program_file.exists():
            return None
        
        try:
            return json.loads(program_file.read_text())
        except Exception:
            return None
    
    def update_program(self, program: dict) -> bool:
        """更新程序"""
        return self.add_program(program)
    
    def remove_program(self, program_id: str, deprecate: bool = True) -> bool:
        """
        删除程序
        
        Args:
            program_id: 程序 ID
            deprecate: 是否标记为废弃 (而非直接删除)
            
        Returns:
            bool
        """
        program = self.get_program(program_id)
        if not program:
            return False
        
        if deprecate:
            # 标记为废弃
            program["status"] = "deprecated"
            program["deprecated_at"] = datetime.now().isoformat()
            self.add_program(program)
        else:
            # 直接删除
            program_file = self.programs_dir / f"{program_id}.json"
            program_file.unlink()
            self._remove_from_index(program_id)
        
        return True
    
    def list_programs(
        self,
        status: str | None = None,
        domain: str | None = None,
    ) -> list[dict]:
        """
        列出程序
        
        Args:
            status: 按状态过滤
            domain: 按领域过滤
            
        Returns:
            list[dict]
        """
        programs = []
        
        for program_file in self.programs_dir.glob("*.json"):
            try:
                program = json.loads(program_file.read_text())
                
                # 状态过滤
                if status and program.get("status") != status:
                    continue
                
                # 领域过滤
                if domain and program.get("schema", {}).get("domain") != domain:
                    continue
                
                programs.append(program)
            except Exception:
                continue
        
        return programs
    
    def select_parent(
        self,
        strategy: SelectionStrategy = SelectionStrategy.FITNESS_PROPORTIONATE,
        domain: str | None = None,
    ) -> dict | None:
        """
        选择父程序进行变异
        
        Args:
            strategy: 选择策略
            domain: 限制领域
            
        Returns:
            dict 或 None
        """
        # 获取活跃程序
        candidates = self.list_programs(status="active")
        if domain:
            candidates = [p for p in candidates 
                          if p.get("schema", {}).get("domain") == domain]
        
        if not candidates:
            return None
        
        if strategy == SelectionStrategy.RANDOM:
            return random.choice(candidates)
        
        elif strategy == SelectionStrategy.TOURNAMENT:
            # 锦标赛选择
            tournament_size = min(5, len(candidates))
            tournament = random.sample(candidates, tournament_size)
            return max(tournament, key=lambda p: p.get("evolution", {}).get("fitness_score", 0))
        
        elif strategy == SelectionStrategy.FITNESS_PROPORTIONATE:
            # 适应度比例选择
            fitness_scores = [
                max(0.01, p.get("evolution", {}).get("fitness_score", 0.5))
                for p in candidates
            ]
            total = sum(fitness_scores)
            probs = [f / total for f in fitness_scores]
            
            return random.choices(candidates, weights=probs, k=1)[0]
        
        elif strategy == SelectionStrategy.RANK:
            # 排名选择
            sorted_programs = sorted(
                candidates,
                key=lambda p: p.get("evolution", {}).get("fitness_score", 0),
                reverse=True,
            )
            # 排名加权
            weights = [len(sorted_programs) - i for i in range(len(sorted_programs))]
            total = sum(weights)
            probs = [w / total for w in weights]
            
            return random.choices(sorted_programs, weights=probs, k=1)[0]
        
        return None
    
    def get_best_program(self, domain: str | None = None) -> dict | None:
        """获取最佳程序"""
        candidates = self.list_programs(status="active", domain=domain)
        if not candidates:
            return None
        
        return max(
            candidates,
            key=lambda p: p.get("evolution", {}).get("fitness_score", 0),
        )
    
    def _deprecate_low_fitness(self):
        """淘汰低适应度程序"""
        candidates = self.list_programs(status="active")
        
        # 过滤出可以淘汰的 (评估次数足够多)
        evaluable = [
            p for p in candidates
            if p.get("evolution", {}).get("episode_count", 0) >= self.EVALUATION_MIN_EPISODES
        ]
        
        if not evaluable:
            return
        
        # 按适应度排序
        sorted_programs = sorted(
            evaluable,
            key=lambda p: p.get("evolution", {}).get("fitness_score", 0),
        )
        
        # 淘汰最低的 (保留精英)
        to_deprecate = sorted_programs[:max(1, len(sorted_programs) // 10)]
        
        for program in to_deprecate:
            if program.get("evolution", {}).get("fitness_score", 1) < self.DEPRICATION_THRESHOLD:
                self.remove_program(program["program_id"], deprecate=True)
    
    def _update_index(self, program: dict):
        """更新索引"""
        index_file = self.registry_dir / "index.json"
        
        if index_file.exists():
            try:
                index = json.loads(index_file.read_text())
            except Exception:
                index = {"by_status": {}, "by_domain": {}, "by_system": {}}
        else:
            index = {"by_status": {}, "by_domain": {}, "by_system": {}}
        
        pid = program["program_id"]
        status = program.get("status", "active")
        domain = program.get("schema", {}).get("domain", "general")
        system = program.get("source_system", "unknown")
        
        # 更新索引
        for key, value in [("by_status", status), ("by_domain", domain), ("by_system", system)]:
            if value not in index.get(key, {}):
                index[key][value] = []
            if pid not in index[key][value]:
                index[key][value].append(pid)
        
        index_file.write_text(json.dumps(index, indent=2))
    
    def _remove_from_index(self, program_id: str):
        """从索引移除"""
        index_file = self.registry_dir / "index.json"
        
        if not index_file.exists():
            return
        
        try:
            index = json.loads(index_file.read_text())
            
            for key in ["by_status", "by_domain", "by_system"]:
                for subkey in list(index.get(key, {}).keys()):
                    if program_id in index[key][subkey]:
                        index[key][subkey].remove(program_id)
            
            index_file.write_text(json.dumps(index, indent=2))
        except Exception:
            pass
    
    def update_program_fitness(
        self,
        program_id: str,
        episode_count: int,
        success_count: int,
        quality_score: float,
    ):
        """
        Update a program's evolution metrics from real episode data.
        Recalculates fitness_score based on actual performance.
        """
        program_file = self.programs_dir / f"{program_id}.json"
        if not program_file.exists():
            return
        
        try:
            program = json.loads(program_file.read_text())
            evolution = program.get("evolution", {})
            
            # Update episode counts
            prev_episodes = evolution.get("episode_count", 0)
            prev_successes = evolution.get("success_count", 0)
            evolution["episode_count"] = prev_episodes + episode_count
            evolution["success_count"] = prev_successes + success_count
            
            # Recalculate fitness: success_rate × quality_score (weighted)
            total_episodes = evolution["episode_count"]
            total_successes = evolution["success_count"]
            
            if total_episodes > 0:
                success_rate = total_successes / total_episodes
                adj_quality = quality_score if quality_score > 0 else 0.5
                evolution["fitness_score"] = round(
                    (success_rate * 0.6 + adj_quality * 0.4), 4
                )
            else:
                evolution["fitness_score"] = 0.5  # neutral default
            
            program["evolution"] = evolution
            program_file.write_text(json.dumps(program, indent=2, ensure_ascii=False))
            
            # Update status based on fitness
            if evolution["fitness_score"] < 0.2 and total_episodes >= 3:
                program["status"] = "deprecated"
                program_file.write_text(json.dumps(program, indent=2, ensure_ascii=False))
        
        except Exception:
            pass
    
    def get_stats(self) -> PopulationStats:
        """获取种群统计"""
        programs = self.list_programs()
        
        if not programs:
            return PopulationStats(
                total_programs=0,
                active_count=0,
                evaluating_count=0,
                deprecated_count=0,
                avg_fitness=0,
                best_fitness=0,
                worst_fitness=0,
                total_episodes=0,
                avg_episodes_per_program=0,
                mutation_count=self.mutation_count,
                generation=self.generation,
            )
        
        # 统计数据
        active = [p for p in programs if p.get("status") == "active"]
        evaluating = [p for p in programs if p.get("status") == "evaluating"]
        deprecated = [p for p in programs if p.get("status") == "deprecated"]
        
        fitness_scores = [p.get("evolution", {}).get("fitness_score", 0) for p in programs]
        episodes = [p.get("evolution", {}).get("episode_count", 0) for p in programs]
        
        return PopulationStats(
            total_programs=len(programs),
            active_count=len(active),
            evaluating_count=len(evaluating),
            deprecated_count=len(deprecated),
            avg_fitness=sum(fitness_scores) / len(fitness_scores) if fitness_scores else 0,
            best_fitness=max(fitness_scores) if fitness_scores else 0,
            worst_fitness=min(fitness_scores) if fitness_scores else 0,
            total_episodes=sum(episodes),
            avg_episodes_per_program=sum(episodes) / len(programs) if programs else 0,
            mutation_count=self.mutation_count,
            generation=self.generation,
        )
    
    def increment_generation(self):
        """增加进化代数"""
        self.generation += 1
        self._save_stats()
    
    def increment_mutation_count(self, count: int = 1):
        """增加变异计数"""
        self.mutation_count += count
        self._save_stats()
    
    def deploy_best(self, domain: str | None = None) -> dict | None:
        """
        部署最佳程序
        
        将最佳程序标记为 active，用于实际使用
        
        Args:
            domain: 限制领域
            
        Returns:
            被部署的程序
        """
        best = self.get_best_program(domain)
        if not best:
            return None
        
        # 确保是 active 状态
        best["status"] = "active"
        best["deployed_at"] = datetime.now().isoformat()
        self.add_program(best)
        
        return best
    
    def __len__(self) -> int:
        """程序池大小"""
        return len(list(self.programs_dir.glob("*.json")))


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_population_manager: PopulationManager | None = None


def get_population_manager() -> PopulationManager:
    """获取默认 PopulationManager"""
    global _population_manager
    if _population_manager is None:
        _population_manager = PopulationManager()
    return _population_manager


__all__ = [
    "PopulationManager",
    "PopulationStats",
    "SelectionStrategy",
    "get_population_manager",
]

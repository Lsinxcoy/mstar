"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Evolution Scheduler                             ║
║                                                                                  ║
║  MSTAR 进化调度器 - 自动化进化循环                                               ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


@dataclass
class EvolutionCycle:
    """
    进化周期记录
    """
    cycle_id: str
    generation: int
    timestamp: str
    duration_ms: float
    
    # 阶段结果
    evaluate_count: int = 0
    evaluate_success: int = 0
    reflect_count: int = 0
    mutate_count: int = 0
    quality_pass_count: int = 0
    quality_fail_count: int = 0
    
    # 结果
    best_program_id: str = ""
    best_fitness: float = 0.0
    avg_fitness_delta: float = 0.0
    
    # 错误
    errors: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "cycle_id": self.cycle_id,
            "generation": self.generation,
            "timestamp": self.timestamp,
            "duration_ms": self.duration_ms,
            "evaluate_count": self.evaluate_count,
            "evaluate_success": self.evaluate_success,
            "reflect_count": self.reflect_count,
            "mutate_count": self.mutate_count,
            "quality_pass_count": self.quality_pass_count,
            "quality_fail_count": self.quality_fail_count,
            "best_program_id": self.best_program_id,
            "best_fitness": self.best_fitness,
            "avg_fitness_delta": self.avg_fitness_delta,
            "errors": self.errors,
        }


class EvolutionScheduler:
    """
    MSTAR Evolution Scheduler - 进化调度器
    
    职责:
    1. 执行完整的进化循环
    2. 调度定期评估
    3. 记录进化历史
    4. 生成进化报告
    """
    
    # 进化配置
    MUTATIONS_PER_CYCLE = 3           # 每个周期生成的变异数
    EVALUATIONS_PER_CYCLE = 10        # 每个周期评估次数
    QUALITY_THRESHOLD = 0.3           # 质量阈值
    FITNESS_IMPROVEMENT_THRESHOLD = 0.01  # 适应度改进阈值
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.cycles_file = self.storage_dir / "evolution_cycles.jsonl"
        self.cycles_file.touch(exist_ok=True)
        
        self.report_file = self.storage_dir / "evolution_report.json"
        
        # 子组件
        self._evaluator = None
        self._quality_gates = None
        self._reflector = None
        self._mutator = None
        self._population = None
    
    @property
    def evaluator(self):
        if self._evaluator is None:
            from evaluator.evaluator import get_evaluator
            self._evaluator = get_evaluator()
        return self._evaluator
    
    @property
    def quality_gates(self):
        if self._quality_gates is None:
            from evaluator.quality_gates import get_quality_gates
            self._quality_gates = get_quality_gates()
        return self._quality_gates
    
    @property
    def reflector(self):
        if self._reflector is None:
            from reflector.reflector import get_reflector
            self._reflector = get_reflector()
        return self._reflector
    
    @property
    def mutator(self):
        if self._mutator is None:
            from mutator.mutator import get_mutator
            self._mutator = get_mutator()
        return self._mutator
    
    @property
    def population(self):
        if self._population is None:
            from population_manager import get_population_manager
            self._population = get_population_manager()
        return self._population
    
    def run_cycle(self) -> EvolutionCycle:
        """
        执行一个完整的进化周期
        
        周期流程:
        1. 评估现有程序
        2. 反思失败案例
        3. 生成变异
        4. 质量门禁检查
        5. 更新种群
        """
        import hashlib
        start_time = time.time()
        
        # 生成周期 ID
        cycle_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:12]
        
        # 获取当前代数
        generation = self.population.generation
        
        cycle = EvolutionCycle(
            cycle_id=cycle_id,
            generation=generation,
            timestamp=datetime.now().isoformat(),
            duration_ms=0,
        )
        
        try:
            # Phase 1: 评估 (简化版 - 使用模拟数据)
            cycle = self._phase_evaluate(cycle)
            
            # Phase 2: 反思
            cycle = self._phase_reflect(cycle)
            
            # Phase 3: 变异
            cycle = self._phase_mutate(cycle)
            
            # Phase 4: 质量门禁
            cycle = self._phase_quality_gates(cycle)
            
            # Phase 5: 更新种群
            cycle = self._phase_update_population(cycle)
            
            # 增加代数
            self.population.increment_generation()
            
        except Exception as e:
            import traceback as tb
            cycle.errors.append(str(e))
            cycle.errors.append(tb.format_exc())
        
        # 计算持续时间
        cycle.duration_ms = (time.time() - start_time) * 1000
        
        # 保存周期
        self._save_cycle(cycle)
        
        # 更新报告
        self._update_report(cycle)
        
        return cycle
    
    def _phase_evaluate(self, cycle: EvolutionCycle) -> EvolutionCycle:
        """
        Phase 1: Evaluate — load REAL episode data from evaluator storage.
        
        Only evaluates programs that have real episode records.
        For programs with no real episodes, skips them entirely (no fake data).
        """
        all_programs = self.population.list_programs(status="active")
        
        evaluated_this_cycle = set()
        
        for program in all_programs:
            program_id = program.get("program_id")
            
            # Get REAL episodes from evaluator storage
            episodes = self.evaluator.get_program_episodes(program_id)
            
            # Filter out legacy fake episodes (query="evaluation query")
            real_episodes = [
                e for e in episodes
                if e.query and e.query != "evaluation query"
            ]
            
            if not real_episodes:
                # No real data — do NOT fake it. Skip this program.
                continue
            episodes = real_episodes
            
            # Compute real fitness from actual episodes
            total = len(episodes)
            successes = sum(1 for e in episodes if e.success)
            quality_scores = [e.quality_score for e in episodes if e.quality_score > 0]
            avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0.0
            
            # Real success rate
            success_rate = successes / total if total > 0 else 0.0
            real_success = success_rate >= 0.5  # ≥50% success = success
            
            # Update population program with REAL episode counts
            self.population.update_program_fitness(
                program_id=program_id,
                episode_count=total,
                success_count=successes,
                quality_score=avg_quality,
            )
            
            cycle.evaluate_count += 1
            if real_success:
                cycle.evaluate_success += 1
            
            evaluated_this_cycle.add(program_id)
        
        return cycle
    
    def _phase_reflect(self, cycle: EvolutionCycle) -> EvolutionCycle:
        """阶段 2: 反思"""
        # 获取最近失败的 episodes
        programs = self.population.list_programs()[:3]
        
        for program in programs:
            evaluation = self.evaluator.evaluate_program(program.get("program_id"))
            
            if evaluation.success_count < evaluation.episode_count:
                # 失败分析
                result = self.reflector.analyze_failure(
                    program=program,
                    episode={"failure_type": "quality_error", "error_message": "low quality"},
                    evaluation=evaluation.to_dict(),
                )
                cycle.reflect_count += 1
        
        return cycle
    
    def _phase_mutate(self, cycle: EvolutionCycle) -> EvolutionCycle:
        """阶段 3: 变异"""
        # 选择父程序
        for _ in range(self.MUTATIONS_PER_CYCLE):
            parent = self.population.select_parent()
            if not parent:
                continue
            
            # 执行随机变异
            child, result = self.mutator.random_mutate(parent)
            
            if result.success:
                cycle.mutate_count += 1
                self.population.add_program(child)
                self.population.increment_mutation_count()
        
        return cycle
    
    def _phase_quality_gates(self, cycle: EvolutionCycle) -> EvolutionCycle:
        """阶段 4: 质量门禁"""
        # 检查最近的变异
        programs = self.population.list_programs(status="evaluating")[:5]
        
        for program in programs:
            report = self.quality_gates.run_all_gates(program)
            
            if report.overall_passed:
                cycle.quality_pass_count += 1
                # 标记为 active
                program["status"] = "active"
                program["quality_passed_at"] = datetime.now().isoformat()
                self.population.add_program(program)
            else:
                cycle.quality_fail_count += 1
                # 标记为 deprecated
                self.population.remove_program(program.get("program_id"), deprecate=True)
        
        return cycle
    
    def _phase_update_population(self, cycle: EvolutionCycle) -> EvolutionCycle:
        """阶段 5: 更新种群"""
        stats = self.population.get_stats()
        
        cycle.best_fitness = stats.best_fitness
        
        # 部署最佳程序
        best = self.population.deploy_best()
        if best:
            cycle.best_program_id = best.get("program_id", "")
        
        return cycle
    
    def _save_cycle(self, cycle: EvolutionCycle):
        """保存周期记录"""
        with open(self.cycles_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(cycle.to_dict()) + "\n")
    
    def _update_report(self, cycle: EvolutionCycle):
        """更新进化报告"""
        # 读取现有报告
        if self.report_file.exists():
            try:
                report = json.loads(self.report_file.read_text())
            except Exception:
                report = {"cycles": [], "summary": {}}
        else:
            report = {"cycles": [], "summary": {}}
        
        # 添加当前周期
        report["cycles"].append(cycle.to_dict())
        
        # 保持最近 100 个周期
        report["cycles"] = report["cycles"][-100:]
        
        # 更新摘要
        all_cycles = report["cycles"]
        if all_cycles:
            report["summary"] = {
                "total_cycles": len(all_cycles),
                "total_mutations": sum(c.get("mutate_count", 0) for c in all_cycles),
                "total_evaluations": sum(c.get("evaluate_count", 0) for c in all_cycles),
                "avg_fitness": sum(c.get("best_fitness", 0) for c in all_cycles) / len(all_cycles),
                "last_cycle": all_cycles[-1].get("timestamp", ""),
                "current_generation": self.population.generation,
            }
        
        self.report_file.write_text(json.dumps(report, indent=2))
    
    def get_evolution_report(self) -> dict:
        """获取进化报告"""
        if self.report_file.exists():
            return json.loads(self.report_file.read_text())
        return {"cycles": [], "summary": {}}
    
    def get_recent_cycles(self, limit: int = 10) -> list[EvolutionCycle]:
        """获取最近的进化周期"""
        cycles = []
        
        with open(self.cycles_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    cycles.append(EvolutionCycle(**data))
        
        return cycles[-limit:]
    
    def should_run_cycle(self, min_interval_hours: int = 24) -> bool:
        """
        检查是否应该运行进化周期
        
        Args:
            min_interval_hours: 最小间隔小时数
            
        Returns:
            bool
        """
        cycles = self.get_recent_cycles(limit=1)
        
        if not cycles:
            return True
        
        last_cycle_time = datetime.fromisoformat(cycles[-1].timestamp)
        time_since = datetime.now() - last_cycle_time
        
        return time_since >= timedelta(hours=min_interval_hours)


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_scheduler: EvolutionScheduler | None = None


def get_scheduler() -> EvolutionScheduler:
    """获取默认调度器"""
    global _scheduler
    if _scheduler is None:
        _scheduler = EvolutionScheduler()
    return _scheduler


def run_evolution_cycle() -> EvolutionCycle:
    """运行一个进化周期"""
    scheduler = get_scheduler()
    return scheduler.run_cycle()


__all__ = [
    "EvolutionScheduler",
    "EvolutionCycle",
    "get_scheduler",
    "run_evolution_cycle",
]

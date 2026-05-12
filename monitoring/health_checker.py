"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 健康检查器                                  ║
║                                                                                  ║
║  系统健康检查 - 监控所有组件状态                                                 ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import psutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class ComponentHealth:
    """
    组件健康状态
    """
    name: str                        # 组件名称
    status: str                      # healthy/warning/error
    message: str = ""               # 状态消息
    details: dict = field(default_factory=dict)
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "status": self.status,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp,
        }


@dataclass
class SystemHealth:
    """
    系统健康状态
    """
    overall_status: str              # healthy/degraded/critical
    score: float                    # 健康分数 [0, 1]
    
    components: list[ComponentHealth] = field(default_factory=list)
    system_metrics: dict = field(default_factory=dict)
    
    issues: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "overall_status": self.overall_status,
            "score": self.score,
            "components": [c.to_dict() for c in self.components],
            "system_metrics": self.system_metrics,
            "issues": self.issues,
            "recommendations": self.recommendations,
            "timestamp": self.timestamp,
        }


class HealthChecker:
    """
    MSTAR 健康检查器
    
    检查所有组件的健康状态
    """
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/monitoring"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.health_file = self.storage_dir / "health_history.jsonl"
        self.health_file.touch(exist_ok=True)
    
    def check_all(self) -> SystemHealth:
        """
        检查所有组件
        
        Returns:
            SystemHealth
        """
        components = []
        issues = []
        recommendations = []
        
        # 1. 检查程序注册表
        components.append(self._check_registry())
        
        # 2. 检查进化系统
        components.append(self._check_evolution())
        
        # 3. 检查任务分类器
        components.append(self._check_task_classifier())
        
        # 4. 检查记忆路由
        components.append(self._check_memory_router())
        
        # 5. 检查系统资源
        components.append(self._check_system_resources())
        
        # 6. 检查 Hermes 实例
        components.append(self._check_hermes_instance())
        
        # 计算总体状态
        healthy = sum(1 for c in components if c.status == "healthy")
        warning = sum(1 for c in components if c.status == "warning")
        error = sum(1 for c in components if c.status == "error")
        
        total = len(components)
        
        if error > 0:
            overall_status = "critical"
            score = error / total
        elif warning > 0:
            overall_status = "degraded"
            score = (healthy + warning * 0.5) / total
        else:
            overall_status = "healthy"
            score = 1.0
        
        # 收集问题和建议
        for c in components:
            if c.status != "healthy":
                issues.append(f"{c.name}: {c.message}")
                recommendations.extend(c.details.get("recommendations", []))
        
        # 系统指标
        system_metrics = {
            "components_checked": total,
            "healthy": healthy,
            "warning": warning,
            "error": error,
            "uptime": self._get_uptime(),
        }
        
        health = SystemHealth(
            overall_status=overall_status,
            score=score,
            components=components,
            system_metrics=system_metrics,
            issues=issues,
            recommendations=recommendations[:5],  # 最多 5 条
        )
        
        # 保存历史
        self._save_health(health)
        
        return health
    
    def _check_registry(self) -> ComponentHealth:
        """检查程序注册表"""
        try:
            programs_dir = Path.home() / ".hermes/mstar/registry/programs"
            
            if not programs_dir.exists():
                return ComponentHealth(
                    name="Registry",
                    status="error",
                    message="Registry directory not found",
                    details={"recommendations": ["Run migration tool"]},
                )
            
            programs = list(programs_dir.glob("*.json"))
            
            # 统计
            fitness_scores = []
            for p in programs:
                try:
                    data = json.loads(p.read_text())
                    fitness = data.get("evolution", {}).get("fitness_score", 0)
                    fitness_scores.append(fitness)
                except Exception:
                    pass
            
            if not fitness_scores:
                avg_fitness = 0
            else:
                avg_fitness = sum(fitness_scores) / len(fitness_scores)
            
            # 评估状态
            if avg_fitness < 0.3:
                status = "warning"
                message = f"Low avg fitness: {avg_fitness:.2f}"
            else:
                status = "healthy"
                message = f"{len(programs)} programs, avg fitness: {avg_fitness:.2f}"
            
            return ComponentHealth(
                name="Registry",
                status=status,
                message=message,
                details={
                    "program_count": len(programs),
                    "avg_fitness": avg_fitness,
                    "recommendations": [],
                },
            )
        except Exception as e:
            return ComponentHealth(
                name="Registry",
                status="error",
                message=str(e),
                details={"recommendations": ["Check file permissions"]},
            )
    
    def _check_evolution(self) -> ComponentHealth:
        """检查进化系统"""
        try:
            # 检查进化周期
            cycles_file = Path.home() / ".hermes/mstar/evolution_cycles.jsonl"
            
            if not cycles_file.exists():
                return ComponentHealth(
                    name="Evolution",
                    status="warning",
                    message="No evolution cycles found",
                    details={"recommendations": ["Run evolution cycle manually"]},
                )
            
            cycles = []
            with open(cycles_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        cycles.append(json.loads(line))
            
            recent = cycles[-10:] if cycles else []
            
            # 检查最近的进化
            avg_mutations = sum(c.get("mutate_count", 0) for c in recent) / max(1, len(recent))
            
            if len(cycles) == 0:
                status = "warning"
                message = "No evolution cycles recorded"
            else:
                status = "healthy"
                message = f"{len(cycles)} cycles, avg {avg_mutations:.1f} mutations/cycle"
            
            return ComponentHealth(
                name="Evolution",
                status=status,
                message=message,
                details={
                    "total_cycles": len(cycles),
                    "avg_mutations_per_cycle": avg_mutations,
                    "recommendations": [],
                },
            )
        except Exception as e:
            return ComponentHealth(
                name="Evolution",
                status="error",
                message=str(e),
                details={"recommendations": ["Check evolution log"]},
            )
    
    def _check_task_classifier(self) -> ComponentHealth:
        """检查任务分类器"""
        try:
            history_file = Path.home() / ".hermes/mstar/task_classifier/classification_history.jsonl"
            
            if not history_file.exists():
                return ComponentHealth(
                    name="TaskClassifier",
                    status="warning",
                    message="No classification history",
                    details={"recommendations": ["Start using task classification"]},
                )
            
            count = 0
            with open(history_file, "r", encoding="utf-8") as f:
                for _ in f:
                    count += 1
            
            return ComponentHealth(
                name="TaskClassifier",
                status="healthy",
                message=f"{count} classifications recorded",
                details={"recommendations": []},
            )
        except Exception as e:
            return ComponentHealth(
                name="TaskClassifier",
                status="error",
                message=str(e),
                details={"recommendations": ["Check classifier logs"]},
            )
    
    def _check_memory_router(self) -> ComponentHealth:
        """检查记忆路由器"""
        try:
            history_file = Path.home() / ".hermes/mstar/memory_router/route_history.jsonl"
            
            if not history_file.exists():
                return ComponentHealth(
                    name="MemoryRouter",
                    status="warning",
                    message="No routing history",
                    details={"recommendations": ["Start routing tasks"]},
                )
            
            count = 0
            avg_score = 0
            with open(history_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        count += 1
                        entry = json.loads(line)
                        avg_score += entry.get("score", 0)
            
            avg_score = avg_score / max(1, count)
            
            if avg_score < 0.4:
                status = "warning"
                message = f"Low routing score: {avg_score:.2f}"
            else:
                status = "healthy"
                message = f"{count} routes, avg score: {avg_score:.2f}"
            
            return ComponentHealth(
                name="MemoryRouter",
                status=status,
                message=message,
                details={
                    "total_routes": count,
                    "avg_score": avg_score,
                    "recommendations": [],
                },
            )
        except Exception as e:
            return ComponentHealth(
                name="MemoryRouter",
                status="error",
                message=str(e),
                details={"recommendations": ["Check router logs"]},
            )
    
    def _check_system_resources(self) -> ComponentHealth:
        """检查系统资源"""
        try:
            # CPU
            cpu_percent = psutil.cpu_percent(interval=0.1)
            
            # 内存
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # 磁盘
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            # 判断状态
            issues = []
            if cpu_percent > 80:
                issues.append(f"High CPU: {cpu_percent:.1f}%")
            if memory_percent > 85:
                issues.append(f"High Memory: {memory_percent:.1f}%")
            if disk_percent > 90:
                issues.append(f"High Disk: {disk_percent:.1f}%")
            
            if issues:
                status = "warning"
                message = "; ".join(issues)
            else:
                status = "healthy"
                message = f"CPU: {cpu_percent:.1f}%, Memory: {memory_percent:.1f}%, Disk: {disk_percent:.1f}%"
            
            return ComponentHealth(
                name="SystemResources",
                status=status,
                message=message,
                details={
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent,
                    "disk_percent": disk_percent,
                    "recommendations": issues,
                },
            )
        except Exception as e:
            return ComponentHealth(
                name="SystemResources",
                status="error",
                message=str(e),
                details={"recommendations": []},
            )
    
    def _check_hermes_instance(self) -> ComponentHealth:
        """检查 Hermes 实例"""
        try:
            hermes_dir = Path.home() / ".hermes"
            
            if not hermes_dir.exists():
                return ComponentHealth(
                    name="HermesInstance",
                    status="error",
                    message="Hermes directory not found",
                    details={"recommendations": ["Check Hermes installation"]},
                )
            
            # 检查关键文件
            config = hermes_dir / "config.yaml"
            state_db = hermes_dir / "state.db"
            
            has_config = config.exists()
            has_state = state_db.exists()
            
            if has_config and has_state:
                status = "healthy"
                message = "Hermes instance OK"
            else:
                status = "warning"
                message = "Hermes instance partial"
            
            return ComponentHealth(
                name="HermesInstance",
                status=status,
                message=message,
                details={
                    "has_config": has_config,
                    "has_state": has_state,
                    "recommendations": [],
                },
            )
        except Exception as e:
            return ComponentHealth(
                name="HermesInstance",
                status="error",
                message=str(e),
                details={"recommendations": []},
            )
    
    def _get_uptime(self) -> str:
        """获取系统运行时间"""
        try:
            boot_time = psutil.boot_time()
            uptime_seconds = datetime.now().timestamp() - boot_time
            
            days = int(uptime_seconds // 86400)
            hours = int((uptime_seconds % 86400) // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            
            return f"{days}d {hours}h {minutes}m"
        except Exception:
            return "unknown"
    
    def _save_health(self, health: SystemHealth):
        """保存健康状态"""
        with open(self.health_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(health.to_dict()) + "\n")
    
    def get_health_history(self, limit: int = 100) -> list[SystemHealth]:
        """获取健康历史"""
        history = []
        
        with open(self.health_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    components = [ComponentHealth(**c) for c in data.get("components", [])]
                    history.append(SystemHealth(
                        overall_status=data["overall_status"],
                        score=data["score"],
                        components=components,
                        system_metrics=data.get("system_metrics", {}),
                        issues=data.get("issues", []),
                        recommendations=data.get("recommendations", []),
                        timestamp=data.get("timestamp", ""),
                    ))
        
        return history[-limit:]


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_health_checker: HealthChecker | None = None


def get_health_checker() -> HealthChecker:
    """获取健康检查器"""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker


def check_health() -> SystemHealth:
    """快捷健康检查"""
    return get_health_checker().check_all()


__all__ = [
    "HealthChecker",
    "SystemHealth",
    "ComponentHealth",
    "get_health_checker",
    "check_health",
]

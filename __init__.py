"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR Module                                        ║
║                                                                                  ║
║  基于 MSTAR (arxiv:2604.11811) 的统一记忆系统                                   ║
║  Phase 1-5: 完整实现                                                            ║
║                                                                                  ║
║  Components:                                                                     ║
║      • Phase 1: 架构重构 (MemoryProgram Protocol)                                   ║
║      • Phase 2: 进化引擎 (Evaluator/Reflector/Mutator)                             ║
║      • Phase 3: 任务专用化 (Task Classifier/Router)                               ║
║      • Phase 4: 自动化 (Health Check/Snapshot/Rollback)                           ║
║      • Phase 5: 持续改进 (Transfer Learning/Active Learning/Forgetting)            ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

__version__ = "1.0.0"
__phase__ = 5

# Phase 1: 架构重构
from memory_program import (
    MemoryProgram,
    Schema,
    Logic,
    Instructions,
    Evolution,
    QualityGates,
    StorageType,
    TaskDomain,
    ProgramStatus,
    FitnessLevel,
)

# Phase 2: 进化引擎
from evaluator import Evaluator, Episode, EvaluationReport, FailureType
from evaluator.quality_gates import QualityGates, QualityReport, GateResult
from reflector import Reflector, ReflectionResult, MutationProposal
from mutator import Mutator, MutationResult, MutationType
from population_manager import PopulationManager, SelectionStrategy
from evolution_scheduler import EvolutionScheduler, EvolutionCycle, get_scheduler, run_evolution_cycle

# Phase 3: 任务专用化
from task_classifier import TaskClassifier, TaskType, TaskProfile, get_classifier, classify_task
from memory_router import MemoryRouter, RoutingDecision, RouteStrategy, get_router, route_task
from dynamic_memory_switcher import DynamicMemorySwitcher, MemoryContext, get_switcher
from programs.task_specific import create_task_specific_program, TASK_SPECIFIC_PROGRAMS

# Phase 4: 自动化
from monitoring import (
    HealthChecker,
    SystemHealth,
    ComponentHealth,
    get_health_checker,
    check_health,
    SnapshotManager,
    Snapshot,
    RollbackResult,
    get_snapshot_manager,
    create_snapshot,
    rollback,
)

# Phase 5: 持续改进
from transfer_learning import (
    TransferLearner,
    TransferKnowledge,
    TransferResult,
    get_transfer_learner,
)

from active_learning import (
    ActiveLearner,
    LearningQuery,
    LearningFeedback,
    get_active_learner,
)

from forgetting import (
    ForgettingMechanism,
    ForgetCandidate,
    ForgetResult,
    get_forgetting_mechanism,
    prune_programs,
)

from trend_analysis import (
    TrendAnalyzer,
    TrendReport,
    get_trend_analyzer,
    analyze_trends,
)

__all__ = [
    # Phase 1
    "MemoryProgram",
    "Schema",
    "Logic",
    "Instructions",
    "Evolution",
    "QualityGates",
    "StorageType",
    "TaskDomain",
    "ProgramStatus",
    "FitnessLevel",
    
    # Phase 2
    "Evaluator",
    "Episode",
    "EvaluationReport",
    "FailureType",
    "QualityGates",
    "QualityReport",
    "GateResult",
    "Reflector",
    "ReflectionResult",
    "MutationProposal",
    "Mutator",
    "MutationResult",
    "MutationType",
    "PopulationManager",
    "SelectionStrategy",
    "EvolutionScheduler",
    "EvolutionCycle",
    "get_scheduler",
    "run_evolution_cycle",
    
    # Phase 3
    "TaskClassifier",
    "TaskType",
    "TaskProfile",
    "get_classifier",
    "classify_task",
    "MemoryRouter",
    "RoutingDecision",
    "RouteStrategy",
    "get_router",
    "route_task",
    "DynamicMemorySwitcher",
    "MemoryContext",
    "get_switcher",
    "create_task_specific_program",
    "TASK_SPECIFIC_PROGRAMS",
    
    # Phase 4
    "HealthChecker",
    "SystemHealth",
    "ComponentHealth",
    "get_health_checker",
    "check_health",
    "SnapshotManager",
    "Snapshot",
    "RollbackResult",
    "get_snapshot_manager",
    "create_snapshot",
    "rollback",
    
    # Phase 5
    "TransferLearner",
    "TransferKnowledge",
    "TransferResult",
    "get_transfer_learner",
    "ActiveLearner",
    "LearningQuery",
    "LearningFeedback",
    "get_active_learner",
    "ForgettingMechanism",
    "ForgetCandidate",
    "ForgetResult",
    "get_forgetting_mechanism",
    "prune_programs",
    "TrendAnalyzer",
    "TrendReport",
    "get_trend_analyzer",
    "analyze_trends",
]

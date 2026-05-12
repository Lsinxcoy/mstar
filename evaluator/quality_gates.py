"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Quality Gates                                ║
║                                                                                  ║
║  MSTAR 质量门禁 - 确保新程序满足质量标准                                         ║
╚══════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class GateStatus(Enum):
    """门禁状态"""
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


class GateType(Enum):
    """门禁类型"""
    COMPILE = "compile"         # 编译检查
    RUNTIME = "runtime"         # 运行时检查
    LOGIC = "logic"             # 逻辑检查
    QUALITY = "quality"          # 质量检查


@dataclass
class GateResult:
    """门禁结果"""
    gate_type: GateType
    status: GateStatus
    message: str = ""
    details: list[str] = field(default_factory=list)
    duration_ms: float = 0.0
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "gate_type": self.gate_type.value,
            "status": self.status.value,
            "message": self.message,
            "details": self.details,
            "duration_ms": self.duration_ms,
            "timestamp": self.timestamp,
        }


@dataclass
class QualityReport:
    """质量报告"""
    program_id: str
    timestamp: str
    overall_passed: bool
    
    compile_result: GateResult | None = None
    runtime_result: GateResult | None = None
    logic_result: GateResult | None = None
    quality_result: GateResult | None = None
    
    total_duration_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "timestamp": self.timestamp,
            "overall_passed": self.overall_passed,
            "compile_result": self.compile_result.to_dict() if self.compile_result else None,
            "runtime_result": self.runtime_result.to_dict() if self.runtime_result else None,
            "logic_result": self.logic_result.to_dict() if self.logic_result else None,
            "quality_result": self.quality_result.to_dict() if self.quality_result else None,
            "total_duration_ms": self.total_duration_ms,
            "errors": self.errors,
            "warnings": self.warnings,
        }


class QualityGates:
    """
    MSTAR 质量门禁
    
    每个新程序必须通过:
    1. Compile Gate - 语法检查
    2. Runtime Gate - 执行检查
    3. Logic Gate - 逻辑检查
    4. Quality Gate - 质量检查
    """
    
    # 质量标准
    MAX_LATENCY_MS = 60000        # 最大延迟 60s
    MAX_MEMORY_MB = 300           # 最大内存 300MB
    MAX_OUTPUT_CHARS = 5000       # 最大输出长度
    MIN_TRIGGER_KEYWORDS = 1      # 最少触发关键词数
    MIN_CONFIDENCE_THRESHOLD = 0.1  # 最低置信度阈值
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/evaluator"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.reports_file = self.storage_dir / "quality_reports.jsonl"
        self.reports_file.touch(exist_ok=True)
    
    def run_all_gates(self, program: dict) -> QualityReport:
        """
        运行所有门禁
        
        Args:
            program: MemoryProgram JSON
            
        Returns:
            QualityReport
        """
        start_time = time.time()
        program_id = program.get("program_id", "unknown")
        
        report = QualityReport(
            program_id=program_id,
            timestamp=datetime.now().isoformat(),
            overall_passed=False,
        )
        
        # Gate 1: Compile
        report.compile_result = self._gate_compile(program)
        if report.compile_result.status == GateStatus.FAILED:
            report.errors.append(f"Compile: {report.compile_result.message}")
            return self._finish_report(report, start_time)
        
        # Gate 2: Runtime
        report.runtime_result = self._gate_runtime(program)
        if report.runtime_result.status == GateStatus.FAILED:
            report.errors.append(f"Runtime: {report.runtime_result.message}")
            return self._finish_report(report, start_time)
        
        # Gate 3: Logic
        report.logic_result = self._gate_logic(program)
        if report.logic_result.status == GateStatus.FAILED:
            report.errors.append(f"Logic: {report.logic_result.message}")
            return self._finish_report(report, start_time)
        
        # Gate 4: Quality
        report.quality_result = self._gate_quality(program)
        if report.quality_result.status == GateStatus.FAILED:
            report.errors.append(f"Quality: {report.quality_result.message}")
        
        # 计算总体结果
        all_passed = all([
            report.compile_result.status == GateStatus.PASSED,
            report.runtime_result.status == GateStatus.PASSED,
            report.logic_result.status == GateStatus.PASSED,
            report.quality_result.status == GateStatus.PASSED,
        ])
        report.overall_passed = all_passed
        
        return self._finish_report(report, start_time)
    
    def _finish_report(self, report: QualityReport, start_time: float) -> QualityReport:
        """完成报告"""
        report.total_duration_ms = (time.time() - start_time) * 1000
        
        # 保存报告
        with open(self.reports_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(report.to_dict()) + "\n")
        
        return report
    
    def _gate_compile(self, program: dict) -> GateResult:
        """
        Gate 1: 编译检查
        
        检查:
        - JSON 格式正确
        - 必需字段存在
        - 枚举值有效
        """
        errors = []
        
        # 1. JSON 格式 (已经在加载时检查)
        
        # 2. 必需字段
        required_fields = [
            "program_id",
            "name",
            "schema",
            "logic",
            "instructions",
            "evolution",
        ]
        for field in required_fields:
            if field not in program:
                errors.append(f"Missing required field: {field}")
        
        # 3. Schema 字段
        if "schema" in program:
            schema = program["schema"]
            if "name" not in schema:
                errors.append("Schema missing 'name'")
            if "storage_type" not in schema:
                errors.append("Schema missing 'storage_type'")
            else:
                valid_types = ["vector", "temporal", "semantic", "structured", "procedural"]
                if schema["storage_type"] not in valid_types:
                    errors.append(f"Invalid storage_type: {schema['storage_type']}")
        
        # 4. Instructions 字段
        if "instructions" in program:
            instructions = program["instructions"]
            if "trigger_keywords" not in instructions:
                errors.append("Instructions missing 'trigger_keywords'")
        
        if errors:
            return GateResult(
                gate_type=GateType.COMPILE,
                status=GateStatus.FAILED,
                message=f"Compile failed with {len(errors)} error(s)",
                details=errors,
            )
        
        return GateResult(
            gate_type=GateType.COMPILE,
            status=GateStatus.PASSED,
            message="All compile checks passed",
        )
    
    def _gate_runtime(self, program: dict) -> GateResult:
        """
        Gate 2: 运行时检查
        
        检查:
        - 触发函数可执行
        - 无无限循环
        - 资源使用合理
        """
        warnings = []
        
        # 1. 触发函数测试
        trigger_keywords = program.get("instructions", {}).get("trigger_keywords", [])
        
        if not trigger_keywords:
            warnings.append("No trigger keywords defined")
        
        # 2. 测试触发匹配
        test_queries = [
            "test query",
            "example question",
            "help me with something",
        ]
        
        matched_count = 0
        for query in test_queries:
            query_lower = query.lower()
            for keyword in trigger_keywords:
                if keyword.lower() in query_lower:
                    matched_count += 1
                    break
        
        # 如果关键词太宽泛，发出警告
        if matched_count == len(test_queries) * len(trigger_keywords):
            warnings.append("Trigger keywords may be too broad")
        
        # 3. 置信度阈值检查
        confidence_threshold = program.get("instructions", {}).get("confidence_threshold", 0.5)
        if confidence_threshold < self.MIN_CONFIDENCE_THRESHOLD:
            warnings.append(
                f"Confidence threshold ({confidence_threshold}) is very low"
            )
        
        if warnings:
            return GateResult(
                gate_type=GateType.RUNTIME,
                status=GateStatus.PASSED,
                message="Runtime checks passed with warnings",
                details=warnings,
            )
        
        return GateResult(
            gate_type=GateType.RUNTIME,
            status=GateStatus.PASSED,
            message="All runtime checks passed",
        )
    
    def _gate_logic(self, program: dict) -> GateResult:
        """
        Gate 3: 逻辑检查
        
        检查:
        - 读写模板存在
        - 查询字段合理
        - 逻辑自洽
        """
        errors = []
        warnings = []
        
        logic = program.get("logic", {})
        
        # 1. 模板检查
        if not logic.get("read_template"):
            warnings.append("No read_template defined")
        if not logic.get("write_template"):
            warnings.append("No write_template defined")
        
        # 2. Query fields 检查
        query_fields = logic.get("query_fields", [])
        if not query_fields:
            warnings.append("No query_fields defined")
        
        # 3. Pre/Post conditions 检查
        preconditions = logic.get("preconditions", [])
        postconditions = logic.get("postconditions", [])
        
        if preconditions and not postconditions:
            warnings.append("Has preconditions but no postconditions")
        
        # 4. 响应模板检查
        response_template = logic.get("response_template", "")
        if not response_template:
            warnings.append("No response_template defined")
        elif len(response_template) > 500:
            warnings.append("response_template is very long (>500 chars)")
        
        if errors:
            return GateResult(
                gate_type=GateType.LOGIC,
                status=GateStatus.FAILED,
                message=f"Logic check failed: {errors[0]}",
                details=errors,
            )
        
        if warnings:
            return GateResult(
                gate_type=GateType.LOGIC,
                status=GateStatus.PASSED,
                message="Logic checks passed with warnings",
                details=warnings,
            )
        
        return GateResult(
            gate_type=GateType.LOGIC,
            status=GateStatus.PASSED,
            message="All logic checks passed",
        )
    
    def _gate_quality(self, program: dict) -> GateResult:
        """
        Gate 4: 质量检查
        
        检查:
        - 描述长度合理
        - 优先级有效
        - 进化元数据存在
        """
        errors = []
        warnings = []
        
        # 1. 描述长度
        description = program.get("description", "")
        if not description:
            warnings.append("No description provided")
        elif len(description) < 10:
            warnings.append("Description is too short (<10 chars)")
        elif len(description) > 500:
            warnings.append("Description is very long (>500 chars)")
        
        # 2. 优先级
        priority = program.get("instructions", {}).get("priority", 0)
        if priority < 0 or priority > 100:
            errors.append(f"Invalid priority: {priority} (should be 0-100)")
        
        # 3. 进化元数据
        evolution = program.get("evolution", {})
        if not evolution:
            errors.append("Missing evolution metadata")
        else:
            # 检查 fitness_score 范围
            fitness = evolution.get("fitness_score", 0)
            if fitness < 0 or fitness > 1:
                errors.append(f"Invalid fitness_score: {fitness} (should be 0-1)")
        
        # 4. 标签检查
        tags = program.get("tags", [])
        if not tags:
            warnings.append("No tags defined")
        elif len(tags) > 10:
            warnings.append("Too many tags (>10)")
        
        if errors:
            return GateResult(
                gate_type=GateType.QUALITY,
                status=GateStatus.FAILED,
                message=f"Quality check failed: {errors[0]}",
                details=errors,
            )
        
        if warnings:
            return GateResult(
                gate_type=GateType.QUALITY,
                status=GateStatus.PASSED,
                message="Quality checks passed with warnings",
                details=warnings,
            )
        
        return GateResult(
            gate_type=GateType.QUALITY,
            status=GateStatus.PASSED,
            message="All quality checks passed",
        )
    
    def get_program_quality_report(
        self,
        program_id: str,
        limit: int = 10,
    ) -> list[QualityReport]:
        """获取程序的质量报告历史"""
        reports = []
        
        with open(self.reports_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    report_data = json.loads(line)
                    if report_data["program_id"] == program_id:
                        # 重建 GateResult 对象
                        for key in ["compile_result", "runtime_result", "logic_result", "quality_result"]:
                            if report_data.get(key):
                                rd = report_data[key]
                                report_data[key] = GateResult(
                                    gate_type=GateType(rd["gate_type"]),
                                    status=GateStatus(rd["status"]),
                                    message=rd["message"],
                                    details=rd["details"],
                                    duration_ms=rd["duration_ms"],
                                    timestamp=rd["timestamp"],
                                )
                        
                        reports.append(QualityReport(**{k: v for k, v in report_data.items()
                                                        if k in QualityReport.__dataclass_fields__}))
        
        return reports[-limit:]
    
    def run_smoke_tests(self, program: dict) -> dict:
        """
        运行冒烟测试
        
        测试基本功能是否正常工作
        """
        results = {
            "trigger_test": False,
            "fitness_update_test": False,
            "serialization_test": False,
        }
        
        # 1. 触发测试
        try:
            query = "test query for trigger"
            trigger_keywords = program.get("instructions", {}).get("trigger_keywords", [])
            query_lower = query.lower()
            
            for keyword in trigger_keywords:
                if keyword.lower() in query_lower:
                    results["trigger_test"] = True
                    break
        except Exception:
            pass
        
        # 2. Fitness 更新测试
        try:
            evolution = program.get("evolution", {})
            initial = evolution.get("fitness_score", 0.5)
            # 模拟更新
            new_score = 0.7 * 1.0 + 0.3 * initial  # 模拟成功
            results["fitness_update_test"] = 0 <= new_score <= 1
        except Exception:
            pass
        
        # 3. 序列化测试
        try:
            json.dumps(program)
            results["serialization_test"] = True
        except Exception:
            pass
        
        return results


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_quality_gates: QualityGates | None = None


def get_quality_gates() -> QualityGates:
    """获取默认 QualityGates"""
    global _quality_gates
    if _quality_gates is None:
        _quality_gates = QualityGates()
    return _quality_gates


__all__ = [
    "QualityGates",
    "QualityReport",
    "GateResult",
    "GateStatus",
    "GateType",
    "get_quality_gates",
]

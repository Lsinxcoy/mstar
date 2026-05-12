"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Reflector                                    ║
║                                                                                  ║
║  MSTAR LLM 反思器 - 分析失败原因并生成改进建议                                    ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class ReflectionType(Enum):
    """反思类型"""
    FAILURE_ANALYSIS = "failure_analysis"  # 失败分析
    IMPROVEMENT_SUGGESTION = "improvement_suggestion"  # 改进建议
    MUTATION_PROPOSAL = "mutation_proposal"  # 变异提案
    SUCCESS_ANALYSIS = "success_analysis"  # 成功分析
    ARCHITECTURE_REVIEW = "architecture_review"  # 架构审查


@dataclass
class FailureAnalysis:
    """
    失败分析结果
    """
    root_cause: str                    # 根本原因
    failure_type: str                 # 失败类型
    affected_components: list[str]    # 受影响的组件
    severity: str                     # 严重程度 (low/medium/high/critical)
    suggestions: list[str]            # 改进建议
    confidence: float                 # 分析置信度 [0, 1]
    analysis_text: str                # 详细分析文本
    
    def to_dict(self) -> dict:
        return {
            "root_cause": self.root_cause,
            "failure_type": self.failure_type,
            "affected_components": self.affected_components,
            "severity": self.severity,
            "suggestions": self.suggestions,
            "confidence": self.confidence,
            "analysis_text": self.analysis_text,
        }


@dataclass
class MutationProposal:
    """
    变异提案
    """
    mutation_type: str                # 变异类型
    target_component: str             # 目标组件
    current_value: str                # 当前值
    proposed_value: str               # 建议值
    rationale: str                    # 改动理由
    expected_improvement: str        # 预期改进
    confidence: float                 # 置信度
    code_patch: str | None = None    # 代码补丁 (如果有)
    
    def to_dict(self) -> dict:
        return {
            "mutation_type": self.mutation_type,
            "target_component": self.target_component,
            "current_value": self.current_value,
            "proposed_value": self.proposed_value,
            "rationale": self.rationale,
            "expected_improvement": self.expected_improvement,
            "confidence": self.confidence,
            "code_patch": self.code_patch,
        }


@dataclass
class ReflectionResult:
    """
    反思结果
    """
    reflection_type: ReflectionType
    program_id: str
    timestamp: str
    
    # Analysis
    failure_analysis: FailureAnalysis | None = None
    mutation_proposals: list[MutationProposal] = field(default_factory=list)
    
    # Summary
    summary: str = ""                # 简短总结
    recommendations: list[str] = field(default_factory=list)
    
    # Meta
    model_used: str = "unknown"
    processing_time_ms: float = 0.0
    
    def to_dict(self) -> dict:
        return {
            "reflection_type": self.reflection_type.value,
            "program_id": self.program_id,
            "timestamp": self.timestamp,
            "failure_analysis": self.failure_analysis.to_dict() if self.failure_analysis else None,
            "mutation_proposals": [m.to_dict() for m in self.mutation_proposals],
            "summary": self.summary,
            "recommendations": self.recommendations,
            "model_used": self.model_used,
            "processing_time_ms": self.processing_time_ms,
        }


class Reflector:
    """
    MSTAR Reflector - LLM 反思器
    
    职责:
    1. 分析评估失败的原因
    2. 生成结构化的改进建议
    3. 提出具体的变异提案
    4. 分析成功案例的要素
    """
    
    # 失败类型映射
    FAILURE_TYPE_PATTERNS = {
        "timeout": {
            "keywords": ["timeout", "超时", "延迟过高"],
            "likely_cause": "Logic execution too slow or infinite loop",
            "suggestions": [
                "Add execution timeout",
                "Simplify query logic",
                "Add early termination conditions",
            ],
        },
        "quality_error": {
            "keywords": ["quality", "质量", "输出不完整"],
            "likely_cause": "Response quality below threshold",
            "suggestions": [
                "Improve response_template",
                "Add more context to instructions",
                "Refine query matching logic",
            ],
        },
        "runtime_error": {
            "keywords": ["error", "错误", "异常", "crash"],
            "likely_cause": "Runtime exception in program logic",
            "suggestions": [
                "Check logic implementation",
                "Add error handling",
                "Validate input parameters",
            ],
        },
        "logic_error": {
            "keywords": ["logic", "逻辑", "结果不对"],
            "likely_cause": "Logic produces incorrect results",
            "suggestions": [
                "Review read/write templates",
                "Check query field mapping",
                "Verify data flow",
            ],
        },
        "compile_error": {
            "keywords": ["compile", "syntax", "格式错误"],
            "likely_cause": "Program structure invalid",
            "suggestions": [
                "Validate JSON structure",
                "Check required fields",
                "Verify enum values",
            ],
        },
    }
    
    # 变异类型
    MUTATION_TYPES = [
        "schema_field_add",      # 添加字段
        "schema_field_remove",    # 删除字段
        "logic_read_modify",     # 修改读取逻辑
        "logic_write_modify",    # 修改写入逻辑
        "instruction_keyword_add",       # 添加触发关键词
        "instruction_keyword_remove",    # 删除触发关键词
        "instruction_threshold_adjust",  # 调整置信度阈值
        "instruction_priority_adjust",    # 调整优先级
        "trigger_sensitivity_increase",   # 增加触发灵敏度
        "trigger_sensitivity_decrease", # 降低触发灵敏度
    ]
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/reflector"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.reflections_file = self.storage_dir / "reflections.jsonl"
        self.reflections_file.touch(exist_ok=True)
        
        self._reflection_cache: list[ReflectionResult] = []
    
    def analyze_failure(
        self,
        program: dict,
        episode: dict,
        evaluation: dict,
    ) -> ReflectionResult:
        """
        分析失败原因
        
        Args:
            program: MemoryProgram JSON
            episode: Episode 数据
            evaluation: EvaluationReport 数据
            
        Returns:
            ReflectionResult
        """
        timestamp = datetime.now().isoformat()
        program_id = program.get("program_id", "unknown")
        
        # 提取失败信息
        failure_type = episode.get("failure_type", "unknown")
        error_message = episode.get("error_message", "")
        query = episode.get("query", "")
        response = episode.get("response", "")
        
        # 匹配失败模式
        matched_pattern = None
        for ft, pattern in self.FAILURE_TYPE_PATTERNS.items():
            for keyword in pattern["keywords"]:
                if keyword.lower() in error_message.lower():
                    matched_pattern = pattern
                    break
            if matched_pattern:
                break
        
        # 生成失败分析
        if matched_pattern:
            root_cause = matched_pattern["likely_cause"]
            suggestions = matched_pattern["suggestions"]
        else:
            root_cause = "Unknown failure cause"
            suggestions = ["Review program logic", "Collect more failure data"]
        
        # 确定严重程度
        severity = "medium"
        if evaluation.get("success_rate", 1.0) < 0.3:
            severity = "critical"
        elif evaluation.get("success_rate", 1.0) < 0.5:
            severity = "high"
        elif evaluation.get("success_rate", 1.0) < 0.7:
            severity = "medium"
        else:
            severity = "low"
        
        # 确定受影响的组件
        affected = ["program"]
        if failure_type in ["timeout"]:
            affected.append("logic")
        elif failure_type in ["quality_error"]:
            affected.append("instructions")
        elif failure_type in ["runtime_error", "logic_error"]:
            affected.append("schema")
        
        failure_analysis = FailureAnalysis(
            root_cause=root_cause,
            failure_type=failure_type,
            affected_components=affected,
            severity=severity,
            suggestions=suggestions,
            confidence=0.7,
            analysis_text=self._generate_analysis_text(
                program, episode, failure_type, root_cause
            ),
        )
        
        # 生成变异提案
        proposals = self._generate_mutation_proposals(
            program, episode, failure_analysis
        )
        
        # 生成总结
        summary = f"Analysis of {program_id}: {failure_type} detected. Root cause: {root_cause}"
        
        result = ReflectionResult(
            reflection_type=ReflectionType.FAILURE_ANALYSIS,
            program_id=program_id,
            timestamp=timestamp,
            failure_analysis=failure_analysis,
            mutation_proposals=proposals,
            summary=summary,
            recommendations=suggestions,
            processing_time_ms=0.0,
        )
        
        self._save_reflection(result)
        return result
    
    def _generate_analysis_text(
        self,
        program: dict,
        episode: dict,
        failure_type: str,
        root_cause: str,
    ) -> str:
        """生成详细分析文本"""
        lines = [
            f"Failure Analysis for {program.get('program_id')}",
            "=" * 50,
            "",
            f"Failure Type: {failure_type}",
            f"Root Cause: {root_cause}",
            "",
            "Program Context:",
            f"  Name: {program.get('name')}",
            f"  Domain: {program.get('schema', {}).get('domain')}",
            f"  Fitness: {program.get('evolution', {}).get('fitness_score', 0):.2f}",
            "",
            "Episode Context:",
            f"  Query: {episode.get('query', '')[:100]}",
            f"  Response: {episode.get('response', '')[:100]}",
            f"  Latency: {episode.get('latency_ms', 0):.0f}ms",
            "",
        ]
        
        if episode.get("error_message"):
            lines.append(f"Error Message: {episode['error_message']}")
        
        return "\n".join(lines)
    
    def _generate_mutation_proposals(
        self,
        program: dict,
        episode: dict,
        analysis: FailureAnalysis,
    ) -> list[MutationProposal]:
        """生成变异提案"""
        proposals = []
        failure_type = episode.get("failure_type", "")
        
        # 根据失败类型生成不同提案
        if failure_type == "timeout":
            # 提案: 简化逻辑
            current_threshold = program.get("instructions", {}).get("confidence_threshold", 0.5)
            proposals.append(MutationProposal(
                mutation_type="instruction_threshold_adjust",
                target_component="instructions.confidence_threshold",
                current_value=str(current_threshold),
                proposed_value=str(min(0.8, current_threshold + 0.1)),
                rationale="Higher threshold reduces unnecessary triggers",
                expected_improvement="Reduce timeout errors",
                confidence=0.6,
            ))
        
        elif failure_type == "quality_error":
            # 提案: 改进触发关键词
            keywords = program.get("instructions", {}).get("trigger_keywords", [])
            if len(keywords) < 5:
                proposals.append(MutationProposal(
                    mutation_type="instruction_keyword_add",
                    target_component="instructions.trigger_keywords",
                    current_value=str(keywords),
                    proposed_value=str(keywords + ["相关", "similar"]),
                    rationale="More keywords improve matching coverage",
                    expected_improvement="Better recall on related queries",
                    confidence=0.5,
                ))
        
        elif failure_type in ["runtime_error", "logic_error"]:
            # 提案: 添加错误处理
            current_read = program.get("logic", {}).get("read_template", "")
            proposals.append(MutationProposal(
                mutation_type="logic_read_modify",
                target_component="logic.read_template",
                current_value=current_read[:50] + "...",
                proposed_value="try: " + current_read + " except: return default",
                rationale="Add error handling to prevent crashes",
                expected_improvement="Reduce runtime errors",
                confidence=0.7,
            ))
        
        # 默认提案: 如果没有特定提案，生成一个通用提案
        if not proposals:
            priority = program.get("instructions", {}).get("priority", 50)
            proposals.append(MutationProposal(
                mutation_type="instruction_priority_adjust",
                target_component="instructions.priority",
                current_value=str(priority),
                proposed_value=str(min(100, priority + 5)),
                rationale="Increase priority to gather more evaluation data",
                expected_improvement="Better understanding of program's effectiveness",
                confidence=0.4,
            ))
        
        return proposals
    
    def suggest_improvements(
        self,
        program: dict,
        evaluation: dict,
    ) -> ReflectionResult:
        """
        基于评估建议改进
        
        Args:
            program: MemoryProgram JSON
            evaluation: EvaluationReport 数据
            
        Returns:
            ReflectionResult
        """
        timestamp = datetime.now().isoformat()
        program_id = program.get("program_id", "unknown")
        
        recommendations = []
        proposals = []
        
        # 基于指标的建议
        success_rate = evaluation.get("success_rate", 0)
        avg_latency = evaluation.get("avg_latency_ms", 0)
        avg_quality = evaluation.get("avg_quality", 0)
        
        if success_rate < 0.5:
            recommendations.append("成功率过低，建议触发程序变异")
            proposals.append(MutationProposal(
                mutation_type="trigger_sensitivity_increase",
                target_component="instructions.confidence_threshold",
                current_value=str(program.get("instructions", {}).get("confidence_threshold", 0.5)),
                proposed_value="0.3",
                rationale="Lower threshold to trigger more often",
                expected_improvement="Increase success opportunities",
                confidence=0.6,
            ))
        
        if avg_latency > 3000:
            recommendations.append("延迟过高，建议优化逻辑")
            proposals.append(MutationProposal(
                mutation_type="logic_read_modify",
                target_component="logic",
                current_value="complex query",
                proposed_value="simplified query with limit",
                rationale="Simplify to reduce latency",
                expected_improvement="Reduce latency to <3s",
                confidence=0.5,
            ))
        
        if avg_quality < 0.6:
            recommendations.append("质量分数偏低，建议更新指令")
            proposals.append(MutationProposal(
                mutation_type="instruction_keyword_add",
                target_component="instructions.agent_guidance",
                current_value=program.get("instructions", {}).get("agent_guidance", "")[:50],
                proposed_value="Enhanced guidance with examples",
                rationale="Better guidance improves quality",
                expected_improvement="Increase quality score",
                confidence=0.5,
            ))
        
        if not recommendations:
            recommendations.append("程序表现良好，继续监控")
        
        return ReflectionResult(
            reflection_type=ReflectionType.IMPROVEMENT_SUGGESTION,
            program_id=program_id,
            timestamp=timestamp,
            mutation_proposals=proposals,
            summary=f"Improvement suggestions for {program_id}",
            recommendations=recommendations,
        )
    
    def analyze_success(
        self,
        program: dict,
        episodes: list[dict],
    ) -> ReflectionResult:
        """
        分析成功案例
        
        Args:
            program: MemoryProgram JSON
            episodes: 成功的 Episodes
            
        Returns:
            ReflectionResult
        """
        timestamp = datetime.now().isoformat()
        program_id = program.get("program_id", "unknown")
        
        # 分析成功要素
        success_patterns = []
        
        # 提取成功的查询模式
        queries = [ep.get("query", "") for ep in episodes]
        keywords_found = {}
        
        trigger_keywords = program.get("instructions", {}).get("trigger_keywords", [])
        for keyword in trigger_keywords:
            count = sum(1 for q in queries if keyword.lower() in q.lower())
            if count > 0:
                keywords_found[keyword] = count
        
        # 找出最有效的关键词
        if keywords_found:
            best_keyword = max(keywords_found.items(), key=lambda x: x[1])
            success_patterns.append(
                f"Keyword '{best_keyword[0]}' triggered {best_keyword[1]} successes"
            )
        
        # 分析延迟
        latencies = [ep.get("latency_ms", 0) for ep in episodes]
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            success_patterns.append(f"Average latency: {avg_latency:.0f}ms")
        
        # 建议
        recommendations = [
            "保持当前配置",
            "记录成功模式用于未来优化",
        ]
        
        summary = f"Success analysis for {program_id}: {len(episodes)} successful episodes"
        if success_patterns:
            summary += f". Patterns: {success_patterns[0]}"
        
        return ReflectionResult(
            reflection_type=ReflectionType.SUCCESS_ANALYSIS,
            program_id=program_id,
            timestamp=timestamp,
            summary=summary,
            recommendations=recommendations,
        )
    
    def _save_reflection(self, result: ReflectionResult):
        """保存反思结果"""
        with open(self.reflections_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result.to_dict()) + "\n")
        self._reflection_cache.append(result)
    
    def get_program_reflections(
        self,
        program_id: str,
        limit: int = 10,
    ) -> list[ReflectionResult]:
        """获取程序的反思历史"""
        reflections = []
        
        with open(self.reflections_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    if data["program_id"] == program_id:
                        reflections.append(ReflectionResult(**data))
        
        return reflections[-limit:]
    
    def get_all_stats(self) -> dict:
        """获取统计信息"""
        reflections = []
        with open(self.reflections_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    reflections.append(json.loads(line))
        
        by_type = {}
        for r in reflections:
            rt = r.get("reflection_type", "unknown")
            by_type[rt] = by_type.get(rt, 0) + 1
        
        return {
            "total": len(reflections),
            "by_type": by_type,
        }


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_reflector: Reflector | None = None


def get_reflector() -> Reflector:
    """获取默认 Reflector"""
    global _reflector
    if _reflector is None:
        _reflector = Reflector()
    return _reflector


__all__ = [
    "Reflector",
    "ReflectionResult",
    "FailureAnalysis",
    "MutationProposal",
    "ReflectionType",
    "get_reflector",
]

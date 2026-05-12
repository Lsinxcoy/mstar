"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 趋势分析                                 ║
║                                                                                  ║
║  长期趋势监控 - 分析记忆系统进化方向                                          ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


@dataclass
class TrendReport:
    """
    趋势报告
    """
    timestamp: str
    period_days: int
    
    # 数量趋势
    program_count_trend: str       # growing/stable/declining
    avg_fitness_trend: str
    
    # 质量趋势
    quality_score: float          # 0-100
    
    # 主要发现
    findings: list[str] = field(default_factory=list)
    
    # 建议
    recommendations: list[str] = field(default_factory=list)
    
    # 详细数据
    details: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "period_days": self.period_days,
            "program_count_trend": self.program_count_trend,
            "avg_fitness_trend": self.avg_fitness_trend,
            "quality_score": self.quality_score,
            "findings": self.findings,
            "recommendations": self.recommendations,
            "details": self.details,
        }


class TrendAnalyzer:
    """
    趋势分析器
    
    分析内容:
    1. 程序数量趋势 - 增长/稳定/下降
    2. 适应度趋势 - 改进/稳定/退化
    3. 任务分布趋势 - 哪些任务越来越多
    4. 进化速度趋势 - 变异频率变化
    5. 遗忘率趋势 - 是否过度遗忘
    """
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/trend_analysis"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.reports_file = self.storage_dir / "trend_reports.jsonl"
        self.reports_file.touch(exist_ok=True)
        
        self.metrics_file = self.storage_dir / "daily_metrics.jsonl"
        self.metrics_file.touch(exist_ok=True)
    
    def collect_daily_metrics(self) -> dict:
        """
        收集每日指标
        
        Returns:
            dict: 当日指标
        """
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "program_count": 0,
            "active_count": 0,
            "forgotten_count": 0,
            "avg_fitness": 0.0,
            "best_fitness": 0.0,
            "by_domain": {},
            "by_status": {},
        }
        
        if not programs_dir.exists():
            return metrics
        
        fitness_scores = []
        
        for program_file in programs_dir.glob("*.json"):
            try:
                data = json.loads(program_file.read_text())
                
                metrics["program_count"] += 1
                
                # 状态统计
                status = data.get("status", "active")
                metrics["by_status"][status] = metrics["by_status"].get(status, 0) + 1
                
                if status == "active":
                    metrics["active_count"] += 1
                elif status == "forgotten":
                    metrics["forgotten_count"] += 1
                
                # 适应度
                fitness = data.get("evolution", {}).get("fitness_score", 0)
                fitness_scores.append(fitness)
                
                # 领域分布
                domain = data.get("schema", {}).get("domain", "unknown")
                metrics["by_domain"][domain] = metrics["by_domain"].get(domain, 0) + 1
                
            except Exception:
                continue
        
        # 计算统计
        if fitness_scores:
            metrics["avg_fitness"] = sum(fitness_scores) / len(fitness_scores)
            metrics["best_fitness"] = max(fitness_scores)
        
        # 保存
        self._save_daily_metrics(metrics)
        
        return metrics
    
    def _save_daily_metrics(self, metrics: dict):
        """保存每日指标"""
        with open(self.metrics_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(metrics, ensure_ascii=False) + "\n")
    
    def analyze_trends(self, period_days: int = 30) -> TrendReport:
        """
        分析趋势
        
        Args:
            period_days: 分析周期（天）
            
        Returns:
            TrendReport
        """
        metrics_history = self._load_metrics_history(period_days)
        
        if len(metrics_history) < 2:
            return TrendReport(
                timestamp=datetime.now().isoformat(),
                period_days=period_days,
                program_count_trend="unknown",
                avg_fitness_trend="unknown",
                quality_score=50.0,
                findings=["数据不足，无法分析趋势"],
                recommendations=["继续使用系统以积累数据"],
            )
        
        # 分析各项趋势
        program_count_trend = self._analyze_count_trend(
            [m["program_count"] for m in metrics_history]
        )
        
        avg_fitness_trend = self._analyze_value_trend(
            [m["avg_fitness"] for m in metrics_history]
        )
        
        # 生成发现
        findings = self._generate_findings(metrics_history)
        
        # 生成建议
        recommendations = self._generate_recommendations(
            findings, program_count_trend, avg_fitness_trend
        )
        
        # 计算质量分数
        quality_score = self._calculate_quality_score(
            program_count_trend, avg_fitness_trend, len(metrics_history)
        )
        
        report = TrendReport(
            timestamp=datetime.now().isoformat(),
            period_days=period_days,
            program_count_trend=program_count_trend,
            avg_fitness_trend=avg_fitness_trend,
            quality_score=quality_score,
            findings=findings,
            recommendations=recommendations,
            details={
                "data_points": len(metrics_history),
                "program_count_range": [
                    min(m["program_count"] for m in metrics_history),
                    max(m["program_count"] for m in metrics_history),
                ],
                "avg_fitness_range": [
                    min(m["avg_fitness"] for m in metrics_history),
                    max(m["avg_fitness"] for m in metrics_history),
                ],
            },
        )
        
        # 保存报告
        self._save_report(report)
        
        return report
    
    def _load_metrics_history(self, days: int) -> list[dict]:
        """加载历史指标"""
        metrics = []
        cutoff = datetime.now() - timedelta(days=days)
        
        with open(self.metrics_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    try:
                        ts = datetime.fromisoformat(data["timestamp"])
                        if ts >= cutoff:
                            metrics.append(data)
                    except Exception:
                        continue
        
        return metrics
    
    def _analyze_count_trend(self, values: list[int]) -> str:
        """分析数量趋势"""
        if len(values) < 2:
            return "stable"
        
        first = values[0]
        last = values[-1]
        
        if last > first * 1.1:
            return "growing"
        elif last < first * 0.9:
            return "declining"
        else:
            return "stable"
    
    def _analyze_value_trend(self, values: list[float]) -> str:
        """分析数值趋势"""
        if len(values) < 2:
            return "stable"
        
        first = values[0]
        last = values[-1]
        
        if last > first * 1.05:
            return "improving"
        elif last < first * 0.95:
            return "declining"
        else:
            return "stable"
    
    def _generate_findings(self, metrics_history: list[dict]) -> list[str]:
        """生成发现"""
        findings = []
        
        if not metrics_history:
            return ["没有数据"]
        
        # 程序数量
        first = metrics_history[0]["program_count"]
        last = metrics_history[-1]["program_count"]
        change = (last - first) / first * 100 if first > 0 else 0
        
        if change > 20:
            findings.append(f"程序数量大幅增长 (+{change:.0f}%)")
        elif change < -20:
            findings.append(f"程序数量大幅下降 ({change:.0f}%)")
        
        # 适应度
        first_fitness = metrics_history[0]["avg_fitness"]
        last_fitness = metrics_history[-1]["avg_fitness"]
        fitness_change = (last_fitness - first_fitness) * 100
        
        if fitness_change > 5:
            findings.append(f"平均适应度提升 (+{fitness_change:.0f}%)")
        elif fitness_change < -5:
            findings.append(f"平均适应度下降 ({fitness_change:.0f}%)")
        
        # 活跃程序比例
        last_metrics = metrics_history[-1]
        total = last_metrics["program_count"]
        active = last_metrics.get("active_count", total)
        forgotten = last_metrics.get("forgotten_count", 0)
        
        if total > 0:
            active_ratio = active / total
            if active_ratio < 0.5:
                findings.append(f"活跃程序比例偏低 ({active_ratio:.0%})")
        
        if forgotten > total * 0.3:
            findings.append("遗忘率较高，可能过度修剪")
        
        # 领域分布
        by_domain = last_metrics.get("by_domain", {})
        if by_domain:
            dominant = max(by_domain.items(), key=lambda x: x[1])
            if dominant[1] > total * 0.5:
                findings.append(f"程序集中在 {dominant[0]} 领域")
        
        return findings
    
    def _generate_recommendations(
        self,
        findings: list[str],
        count_trend: str,
        fitness_trend: str,
    ) -> list[str]:
        """生成建议"""
        recommendations = []
        
        if count_trend == "declining":
            recommendations.append("程序数量下降，建议增加迁移或创建新程序")
        
        if fitness_trend == "declining":
            recommendations.append("适应度下降，建议运行进化周期")
        
        if "活跃程序比例偏低" in " ".join(findings):
            recommendations.append("检查遗忘机制阈值，可能过于激进")
        
        if "遗忘率较高" in " ".join(findings):
            recommendations.append("降低遗忘阈值或增加精英保留数量")
        
        if count_trend == "growing" and fitness_trend == "stable":
            recommendations.append("程序增长良好，保持当前节奏")
        
        if not recommendations:
            recommendations.append("系统运行正常，继续监控")
        
        return recommendations
    
    def _calculate_quality_score(
        self,
        count_trend: str,
        fitness_trend: str,
        data_points: int,
    ) -> float:
        """计算质量分数"""
        score = 50.0  # 基础分
        
        # 数据充分性
        if data_points > 20:
            score += 10
        elif data_points > 10:
            score += 5
        
        # 数量趋势
        if count_trend == "growing":
            score += 15
        elif count_trend == "stable":
            score += 10
        else:
            score += 0
        
        # 适应度趋势
        if fitness_trend == "improving":
            score += 20
        elif fitness_trend == "stable":
            score += 15
        else:
            score += 5
        
        return min(100, score)
    
    def _save_report(self, report: TrendReport):
        """保存报告"""
        with open(self.reports_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(report.to_dict(), ensure_ascii=False) + "\n")
    
    def get_recent_reports(self, limit: int = 5) -> list[TrendReport]:
        """获取最近的报告"""
        reports = []
        
        with open(self.reports_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    reports.append(TrendReport(**data))
        
        return reports[-limit:]
    
    def get_summary(self) -> dict:
        """获取摘要"""
        # 最新指标
        metrics_history = self._load_metrics_history(1)
        latest_metrics = metrics_history[-1] if metrics_history else {}
        
        # 最近报告
        recent_reports = self.get_recent_reports(1)
        latest_report = recent_reports[-1] if recent_reports else None
        
        return {
            "latest_metrics": latest_metrics,
            "latest_report": latest_report.to_dict() if latest_report else None,
            "report_count": len(list(open(self.reports_file))) if self.reports_file.exists() else 0,
        }


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_analyzer: TrendAnalyzer | None = None


def get_trend_analyzer() -> TrendAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = TrendAnalyzer()
    return _analyzer


def analyze_trends(period_days: int = 30) -> TrendReport:
    """快捷趋势分析"""
    return get_trend_analyzer().analyze_trends(period_days)


__all__ = [
    "TrendAnalyzer",
    "TrendReport",
    "get_trend_analyzer",
    "analyze_trends",
]

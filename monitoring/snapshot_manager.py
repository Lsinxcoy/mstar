"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 自动回滚机制                                ║
║                                                                                  ║
║  版本快照和回滚 - 确保进化过程安全                                               ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class Snapshot:
    """
    版本快照
    """
    snapshot_id: str                 # 快照 ID
    timestamp: str                   # 创建时间
    description: str = ""            # 描述
    program_count: int = 0          # 程序数量
    avg_fitness: float = 0.0        # 平均适应度
    checksum: str = ""              # 校验和
    size_bytes: int = 0            # 大小
    
    def to_dict(self) -> dict:
        return {
            "snapshot_id": self.snapshot_id,
            "timestamp": self.timestamp,
            "description": self.description,
            "program_count": self.program_count,
            "avg_fitness": self.avg_fitness,
            "checksum": self.checksum,
            "size_bytes": self.size_bytes,
        }


@dataclass
class RollbackResult:
    """
    回滚结果
    """
    success: bool
    snapshot_id: str
    programs_restored: int
    errors: list[str] = field(default_factory=list)
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "snapshot_id": self.snapshot_id,
            "programs_restored": self.programs_restored,
            "errors": self.errors,
            "timestamp": self.timestamp,
        }


class SnapshotManager:
    """
    快照管理器
    
    职责:
    1. 创建版本快照
    2. 管理快照列表
    3. 执行回滚操作
    4. 清理旧快照
    """
    
    # 配置
    MAX_SNAPSHOTS = 20              # 最多保留快照数
    SNAPSHOT_PREFIX = "snapshot_"
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/snapshots"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.index_file = self.storage_dir / "snapshot_index.json"
        self.log_file = self.storage_dir / "rollback_log.jsonl"
        
        self.log_file.touch(exist_ok=True)
        
        # 加载索引
        self._snapshots: list[Snapshot] = []
        self._load_index()
    
    def _load_index(self):
        """加载快照索引"""
        if self.index_file.exists():
            try:
                data = json.loads(self.index_file.read_text())
                self._snapshots = [Snapshot(**s) for s in data.get("snapshots", [])]
            except Exception:
                self._snapshots = []
    
    def _save_index(self):
        """保存快照索引"""
        data = {"snapshots": [s.to_dict() for s in self._snapshots]}
        self.index_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    
    def create_snapshot(self, description: str = "") -> Snapshot:
        """
        创建快照
        
        Args:
            description: 快照描述
            
        Returns:
            Snapshot
        """
        import hashlib
        
        timestamp = datetime.now().isoformat()
        snapshot_id = f"{self.SNAPSHOT_PREFIX}{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 创建快照目录
        snapshot_dir = self.storage_dir / snapshot_id
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        
        # 复制程序
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        programs_restored = 0
        checksum_data = []
        
        if programs_dir.exists():
            for program_file in programs_dir.glob("*.json"):
                try:
                    # 复制文件
                    dest = snapshot_dir / program_file.name
                    shutil.copy2(program_file, dest)
                    programs_restored += 1
                    
                    # 计算校验和
                    content = program_file.read_bytes()
                    checksum_data.append(hashlib.md5(content).hexdigest())
                except Exception:
                    pass
        
        # 计算总校验和
        combined = "".join(checksum_data)
        checksum = hashlib.md5(combined.encode()).hexdigest()
        
        # 计算大小
        size_bytes = sum(
            f.stat().st_size for f in snapshot_dir.glob("*.json")
        )
        
        # 计算平均适应度
        avg_fitness = 0.0
        if programs_restored > 0:
            fitness_sum = 0
            for pfile in snapshot_dir.glob("*.json"):
                try:
                    data = json.loads(pfile.read_text())
                    fitness = data.get("evolution", {}).get("fitness_score", 0)
                    fitness_sum += fitness
                except Exception:
                    pass
            avg_fitness = fitness_sum / programs_restored
        
        # 创建快照记录
        snapshot = Snapshot(
            snapshot_id=snapshot_id,
            timestamp=timestamp,
            description=description,
            program_count=programs_restored,
            avg_fitness=avg_fitness,
            checksum=checksum,
            size_bytes=size_bytes,
        )
        
        # 添加到列表
        self._snapshots.append(snapshot)
        
        # 清理旧快照
        self._cleanup_old_snapshots()
        
        # 保存索引
        self._save_index()
        
        return snapshot
    
    def list_snapshots(self) -> list[Snapshot]:
        """列出所有快照"""
        return sorted(self._snapshots, key=lambda s: s.timestamp, reverse=True)
    
    def get_snapshot(self, snapshot_id: str) -> Snapshot | None:
        """获取快照"""
        for s in self._snapshots:
            if s.snapshot_id == snapshot_id:
                return s
        return None
    
    def rollback(self, snapshot_id: str) -> RollbackResult:
        """
        回滚到指定快照
        
        Args:
            snapshot_id: 快照 ID
            
        Returns:
            RollbackResult
        """
        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            return RollbackResult(
                success=False,
                snapshot_id=snapshot_id,
                programs_restored=0,
                errors=[f"Snapshot not found: {snapshot_id}"],
            )
        
        snapshot_dir = self.storage_dir / snapshot_id
        if not snapshot_dir.exists():
            return RollbackResult(
                success=False,
                snapshot_id=snapshot_id,
                programs_restored=0,
                errors=[f"Snapshot directory not found"],
            )
        
        errors = []
        programs_restored = 0
        
        try:
            # 先创建当前状态的快照（安全回滚）
            self.create_snapshot(f"Auto-backup before rollback to {snapshot_id}")
            
            # 清理当前程序
            programs_dir = Path.home() / ".hermes/mstar/registry/programs"
            
            # 恢复快照中的程序
            for program_file in snapshot_dir.glob("*.json"):
                try:
                    dest = programs_dir / program_file.name
                    shutil.copy2(program_file, dest)
                    programs_restored += 1
                except Exception as e:
                    errors.append(f"Failed to restore {program_file.name}: {e}")
            
        except Exception as e:
            errors.append(f"Rollback failed: {e}")
        
        result = RollbackResult(
            success=len(errors) == 0,
            snapshot_id=snapshot_id,
            programs_restored=programs_restored,
            errors=errors,
        )
        
        # 记录回滚日志
        self._log_rollback(result)
        
        return result
    
    def _cleanup_old_snapshots(self):
        """清理旧快照"""
        if len(self._snapshots) <= self.MAX_SNAPSHOTS:
            return
        
        # 按时间排序，保留最新的
        sorted_snapshots = sorted(self._snapshots, key=lambda s: s.timestamp, reverse=True)
        
        to_delete = sorted_snapshots[self.MAX_SNAPSHOTS:]
        
        for snapshot in to_delete:
            # 删除目录
            snapshot_dir = self.storage_dir / snapshot.snapshot_id
            if snapshot_dir.exists():
                shutil.rmtree(snapshot_dir)
            
            # 从列表移除
            self._snapshots.remove(snapshot)
    
    def _log_rollback(self, result: RollbackResult):
        """记录回滚日志"""
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result.to_dict()) + "\n")
    
    def get_rollback_history(self, limit: int = 50) -> list[RollbackResult]:
        """获取回滚历史"""
        results = []
        
        with open(self.log_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    results.append(RollbackResult(**json.loads(line)))
        
        return results[-limit:]


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_snapshot_manager: SnapshotManager | None = None


def get_snapshot_manager() -> SnapshotManager:
    """获取快照管理器"""
    global _snapshot_manager
    if _snapshot_manager is None:
        _snapshot_manager = SnapshotManager()
    return _snapshot_manager


def create_snapshot(description: str = "") -> Snapshot:
    """快捷创建快照"""
    return get_snapshot_manager().create_snapshot(description)


def rollback(snapshot_id: str) -> RollbackResult:
    """快捷回滚"""
    return get_snapshot_manager().rollback(snapshot_id)


__all__ = [
    "SnapshotManager",
    "Snapshot",
    "RollbackResult",
    "get_snapshot_manager",
    "create_snapshot",
    "rollback",
]

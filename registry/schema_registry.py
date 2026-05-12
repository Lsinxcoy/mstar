"""
╔══════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Schema Registry                           ║
║                                                                                  ║
║  MemoryProgram 的注册和管理中心                                                   ║
║  管理程序的创建、更新、查询、进化                                                  ║
╚══════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Iterator

from memory_program import (
    MemoryProgram,
    RegistryEntry,
    StorageType,
    TaskDomain,
    ProgramStatus,
)


class SchemaRegistry:
    """
    MemoryProgram 的注册和管理中心
    
    职责:
    1. 程序注册和存储
    2. 程序版本管理
    3. 按标签/领域/状态查询
    4. 程序进化跟踪
    """
    
    def __init__(
        self,
        registry_dir: Path | str = None,
        backup_dir: Path | str = None,
    ):
        """
        Args:
            registry_dir: 注册表目录 (默认: ~/.hermes/mstar/registry)
            backup_dir: 备份目录 (默认: ~/.hermes/mstar/registry/backups)
        """
        if registry_dir is None:
            registry_dir = Path.home() / ".hermes/mstar/registry"
        if backup_dir is None:
            backup_dir = Path.home() / ".hermes/mstar/registry/backups"
        
        self.registry_dir = Path(registry_dir)
        self.backup_dir = Path(backup_dir)
        
        # 确保目录存在
        self.registry_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # 注册表文件
        self.programs_file = self.registry_dir / "programs.jsonl"
        self.index_file = self.registry_dir / "index.json"
        self.lineage_file = self.registry_dir / "lineage.jsonl"
        
        # 初始化文件
        self._init_files()
        
        # 内存缓存
        self._programs_cache: dict[str, MemoryProgram] = {}
        self._index: dict[str, list[str]] = {
            "by_domain": {},      # domain -> [program_ids]
            "by_status": {},     # status -> [program_ids]
            "by_tag": {},        # tag -> [program_ids]
            "by_system": {},     # system -> [program_ids]
        }
        self._load_index()
    
    def _init_files(self):
        """初始化注册表文件"""
        if not self.programs_file.exists():
            self.programs_file.touch()
        if not self.lineage_file.exists():
            self.lineage_file.touch()
    
    def _load_index(self):
        """加载索引"""
        if self.index_file.exists():
            try:
                self._index = json.loads(self.index_file.read_text())
            except Exception:
                self._rebuild_index()
        else:
            self._rebuild_index()
    
    def _save_index(self):
        """保存索引"""
        self.index_file.write_text(json.dumps(self._index, indent=2))
    
    def _rebuild_index(self):
        """重建索引"""
        self._index = {
            "by_domain": {},
            "by_status": {},
            "by_tag": {},
            "by_system": {},
        }
        
        for program in self.list_programs():
            # By domain
            domain = program.schema.domain.value
            if domain not in self._index["by_domain"]:
                self._index["by_domain"][domain] = []
            self._index["by_domain"][domain].append(program.program_id)
            
            # By status
            status = program.status.value
            if status not in self._index["by_status"]:
                self._index["by_status"][status] = []
            self._index["by_status"][status].append(program.program_id)
            
            # By tag
            for tag in program.tags:
                if tag not in self._index["by_tag"]:
                    self._index["by_tag"][tag] = []
                self._index["by_tag"][tag].append(program.program_id)
            
            # By system
            system = program.source_system
            if system not in self._index["by_system"]:
                self._index["by_system"][system] = []
            self._index["by_system"][system].append(program.program_id)
        
        self._save_index()
    
    def _get_storage_path(self, program_id: str) -> Path:
        """获取程序的存储路径"""
        return self.registry_dir / "programs" / f"{program_id}.json"
    
    def register(self, program: MemoryProgram, overwrite: bool = False) -> bool:
        """
        注册新程序
        
        Args:
            program: MemoryProgram 实例
            overwrite: 是否覆盖已存在的程序
            
        Returns:
            bool: 注册是否成功
        """
        program_id = program.program_id
        storage_path = self._get_storage_path(program_id)
        
        # 检查是否存在
        if storage_path.exists() and not overwrite:
            existing = self.get(program_id)
            if existing:
                return False
        
        # 创建程序目录
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 保存程序
        storage_path.write_text(program.to_json(), encoding="utf-8")
        
        # 更新索引
        self._update_index(program)
        
        # 更新缓存
        self._programs_cache[program_id] = program
        
        return True
    
    def _update_index(self, program: MemoryProgram):
        """更新索引"""
        program_id = program.program_id
        
        # By domain
        domain = program.schema.domain.value
        if domain not in self._index["by_domain"]:
            self._index["by_domain"][domain] = []
        if program_id not in self._index["by_domain"][domain]:
            self._index["by_domain"][domain].append(program_id)
        
        # By status
        status = program.status.value
        if status not in self._index["by_status"]:
            self._index["by_status"][status] = []
        if program_id not in self._index["by_status"][status]:
            self._index["by_status"][status].append(program_id)
        
        # By tag
        for tag in program.tags:
            if tag not in self._index["by_tag"]:
                self._index["by_tag"][tag] = []
            if program_id not in self._index["by_tag"][tag]:
                self._index["by_tag"][tag].append(program_id)
        
        # By system
        system = program.source_system
        if system not in self._index["by_system"]:
            self._index["by_system"][system] = []
        if program_id not in self._index["by_system"][system]:
            self._index["by_system"][system].append(program_id)
        
        self._save_index()
    
    def get(self, program_id: str) -> MemoryProgram | None:
        """
        获取程序
        
        Args:
            program_id: 程序 ID
            
        Returns:
            MemoryProgram 或 None
        """
        # 检查缓存
        if program_id in self._programs_cache:
            return self._programs_cache[program_id]
        
        # 从文件加载
        storage_path = self._get_storage_path(program_id)
        if not storage_path.exists():
            return None
        
        try:
            program = MemoryProgram.from_json(storage_path.read_text(encoding="utf-8"))
            self._programs_cache[program_id] = program
            return program
        except Exception as e:
            print(f"Error loading program {program_id}: {e}")
            return None
    
    def update(self, program: MemoryProgram) -> bool:
        """
        更新程序
        
        Args:
            program: 更新的程序
            
        Returns:
            bool: 更新是否成功
        """
        # 更新进化时间戳
        program.evolution.updated_at = datetime.now().isoformat()
        
        return self.register(program, overwrite=True)
    
    def delete(self, program_id: str, backup: bool = True) -> bool:
        """
        删除程序
        
        Args:
            program_id: 程序 ID
            backup: 是否备份
            
        Returns:
            bool: 删除是否成功
        """
        program = self.get(program_id)
        if not program:
            return False
        
        storage_path = self._get_storage_path(program_id)
        
        # 备份
        if backup:
            backup_path = self.backup_dir / f"{program_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            shutil.copy2(storage_path, backup_path)
        
        # 删除
        storage_path.unlink()
        
        # 从索引移除
        self._remove_from_index(program)
        
        # 从缓存移除
        self._programs_cache.pop(program_id, None)
        
        return True
    
    def _remove_from_index(self, program: MemoryProgram):
        """从索引移除"""
        program_id = program.program_id
        
        for index_type in ["by_domain", "by_status", "by_tag", "by_system"]:
            domain_val = getattr(program, {
                "by_domain": "schema",
                "by_status": "status",
                "by_tag": "tags",
                "by_system": "source_system",
            }[index_type], None)
            
            if index_type == "by_tag":
                for tag in program.tags:
                    if tag in self._index[index_type]:
                        self._index[index_type][tag] = [
                            pid for pid in self._index[index_type][tag]
                            if pid != program_id
                        ]
            elif index_type == "by_status":
                status = program.status.value
                if status in self._index[index_type]:
                    self._index[index_type][status] = [
                        pid for pid in self._index[index_type][status]
                        if pid != program_id
                    ]
            elif index_type == "by_domain":
                domain = program.schema.domain.value
                if domain in self._index[index_type]:
                    self._index[index_type][domain] = [
                        pid for pid in self._index[index_type][domain]
                        if pid != program_id
                    ]
            elif index_type == "by_system":
                system = program.source_system
                if system in self._index[index_type]:
                    self._index[index_type][system] = [
                        pid for pid in self._index[index_type][system]
                        if pid != program_id
                    ]
        
        self._save_index()
    
    def list_programs(
        self,
        domain: TaskDomain | str | None = None,
        status: ProgramStatus | str | None = None,
        tag: str | None = None,
        system: str | None = None,
    ) -> Iterator[MemoryProgram]:
        """
        列出程序
        
        Args:
            domain: 按领域过滤
            status: 按状态过滤
            tag: 按标签过滤
            system: 按来源系统过滤
            
        Yields:
            MemoryProgram
        """
        # 确定要遍历的 ID 列表
        if domain:
            if isinstance(domain, str):
                domain = TaskDomain(domain)
            id_list = self._index["by_domain"].get(domain.value, [])
        elif status:
            if isinstance(status, str):
                status = ProgramStatus(status)
            id_list = self._index["by_status"].get(status.value, [])
        elif tag:
            id_list = self._index["by_tag"].get(tag, [])
        elif system:
            id_list = self._index["by_system"].get(system, [])
        else:
            # 遍历所有
            programs_dir = self.registry_dir / "programs"
            if not programs_dir.exists():
                return
            id_list = [p.stem for p in programs_dir.glob("*.json")]
        
        for program_id in id_list:
            program = self.get(program_id)
            if program:
                yield program
    
    def query(self, text: str, domains: list[TaskDomain] | None = None) -> list[MemoryProgram]:
        """
        查询可能相关的程序
        
        Args:
            text: 查询文本
            domains: 限制领域
            
        Returns:
            list[MemoryProgram]: 按相关性排序
        """
        results = []
        
        # 确定搜索范围
        if domains:
            id_lists = [self._index["by_domain"].get(d.value, []) for d in domains]
            search_ids = set().union(*id_lists) if id_lists else set()
        else:
            search_ids = None
        
        for program in self.list_programs():
            if search_ids and program.program_id not in search_ids:
                continue
            
            # 触发检查
            trigger_result = program.trigger(text)
            if trigger_result["trigger"]:
                results.append((program, trigger_result["confidence"], trigger_result["priority"]))
        
        # 按置信度和优先级排序
        results.sort(key=lambda x: (x[1], x[2]), reverse=True)
        
        return [r[0] for r in results]
    
    def get_best_program(self, domain: TaskDomain | None = None) -> MemoryProgram | None:
        """
        获取最佳程序
        
        Args:
            domain: 领域过滤
            
        Returns:
            MemoryProgram 或 None
        """
        best = None
        best_score = -1
        
        for program in self.list_programs(domain=domain, status=ProgramStatus.ACTIVE):
            if program.evolution.fitness_score > best_score:
                best_score = program.evolution.fitness_score
                best = program
        
        return best
    
    def evolve_program(
        self,
        program_id: str,
        mutation_type: str,
        updated_data: dict | None = None,
    ) -> MemoryProgram | None:
        """
        进化程序
        
        Args:
            program_id: 原程序 ID
            mutation_type: 变异类型
            updated_data: 更新的数据
            
        Returns:
            新的子程序
        """
        parent = self.get(program_id)
        if not parent:
            return None
        
        # 创建子程序
        child = parent.evolve(program_id, mutation_type)
        
        # 应用更新
        if updated_data:
            for key, value in updated_data.items():
                if hasattr(child, key):
                    setattr(child, key, value)
        
        # 注册子程序
        self.register(child)
        
        # 记录谱系
        self._record_lineage(parent, child, mutation_type)
        
        return child
    
    def _record_lineage(self, parent: MemoryProgram, child: MemoryProgram, mutation_type: str):
        """记录谱系"""
        lineage_entry = {
            "timestamp": datetime.now().isoformat(),
            "parent_id": parent.program_id,
            "child_id": child.program_id,
            "mutation_type": mutation_type,
            "parent_fitness": parent.evolution.fitness_score,
            "child_initial_fitness": child.evolution.fitness_score,
        }
        
        with open(self.lineage_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(lineage_entry) + "\n")
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        total = 0
        by_domain = {}
        by_status = {}
        total_fitness = 0
        
        for program in self.list_programs():
            total += 1
            
            domain = program.schema.domain.value
            by_domain[domain] = by_domain.get(domain, 0) + 1
            
            status = program.status.value
            by_status[status] = by_status.get(status, 0) + 1
            
            total_fitness += program.evolution.fitness_score
        
        return {
            "total_programs": total,
            "by_domain": by_domain,
            "by_status": by_status,
            "avg_fitness": total_fitness / total if total > 0 else 0,
            "active_count": by_status.get("active", 0),
            "evaluating_count": by_status.get("evaluating", 0),
        }
    
    def __len__(self) -> int:
        """获取程序数量"""
        return sum(1 for _ in self.list_programs())
    
    def __repr__(self) -> str:
        stats = self.get_stats()
        return f"SchemaRegistry(programs={stats['total_programs']}, active={stats['active_count']})"


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_default_registry: SchemaRegistry | None = None


def get_registry() -> SchemaRegistry:
    """获取默认注册表"""
    global _default_registry
    if _default_registry is None:
        _default_registry = SchemaRegistry()
    return _default_registry


__all__ = ["SchemaRegistry", "get_registry"]

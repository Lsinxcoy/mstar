# Contributing to MSTAR

感谢你考虑为 MSTAR 贡献代码！

## 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/Lsinxcoy/mstar.git
cd mstar

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate  # Windows

# 安装依赖 (可选)
pip install -r requirements.txt
```

## 代码规范

- 使用 Python 3.10+ 语法
- 遵循 PEP 8 代码风格
- 所有公共方法需要 docstring
- 添加类型注解 (type hints)

## 分支管理

```bash
# 创建功能分支
git checkout -b feature/your-feature-name

# 提交代码
git commit -m "feat: add new feature"

# 推送
git push origin feature/your-feature-name
```

## 提交信息规范

```
feat: 新功能
fix: 修复 bug
docs: 文档更新
style: 代码格式（不影响功能）
refactor: 重构
test: 测试相关
chore: 构建/工具相关
```

## 测试

```bash
# 运行健康检查
python mstar_cli.py health

# 运行进化测试
python mstar_cli.py evolve
```

## Pull Request

1. Fork 仓库
2. 创建功能分支
3. 提交更改
4. 发起 Pull Request
5. 等待代码审查

## 问题反馈

请通过 GitHub Issues 反馈问题，包括：
- 问题描述
- 复现步骤
- 预期行为
- 实际行为
- 环境信息

---

感谢你的贡献！

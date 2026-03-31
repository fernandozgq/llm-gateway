# Contributing to llm-gateway

感谢你对 llm-gateway 感兴趣！欢迎各种形式的贡献。

## 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/llm-gateway.git
cd llm-gateway

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

## 运行测试

```bash
pytest tests/ -v --cov=app
```

## 代码规范

```bash
black app/ tests/
flake8 app/ tests/
```

## 提交 PR

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/amazing-feature`
3. 提交更改：`git commit -m 'Add some amazing feature'`
4. 推送到分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

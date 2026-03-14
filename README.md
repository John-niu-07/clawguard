# 🛡️ ClawGuard - AI Safety Shield

ClawGuard 是一个用于 Open WebUI 的 AI 安全护栏模块，在用户和大语言模型之间提供内容安全过滤。

## 功能特性

- ✅ **实时内容过滤** - 在发送到 LLM 之前检查用户输入
- ✅ **可配置安全策略** - 支持自定义规则和外接安全 API
- ✅ **易于集成** - 作为 Open WebUI 中间件运行
- ✅ **流式支持** - 兼容流式和非流式响应
- ✅ **灵活部署** - 支持本地规则或远程安全服务

## 安装

### 从 PyPI 安装（推荐）

```bash
pip install clawguard
```

### 从源码安装

```bash
git clone https://github.com/YOUR_USERNAME/clawguard.git
cd clawguard
pip install -e .
```

## 快速开始

### 1. 启动 ClawGuard 安全服务

```bash
python -m clawguard.server
```

或使用命令行工具：

```bash
clawguard-server
```

### 2. 配置 Open WebUI

在 Open WebUI 启动前设置环境变量：

```bash
export ENABLE_CLAWGUARD=true
export CLAWGUARD_API_URL=http://localhost:8000
export CLAWGUARD_TIMEOUT_SECONDS=5
export CLAWGUARD_BLOCK_ON_ERROR=true
```

### 3. 启动 Open WebUI

```bash
open-webui serve --host 0.0.0.0 --port 8080
```

## 配置选项

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `ENABLE_CLAWGUARD` | `false` | 是否启用安全护栏 |
| `CLAWGUARD_API_URL` | `http://localhost:8000` | 安全服务 API 地址 |
| `CLAWGUARD_API_KEY` | `None` | API 认证密钥 |
| `CLAWGUARD_TIMEOUT_SECONDS` | `5` | 请求超时（秒） |
| `CLAWGUARD_BLOCK_ON_ERROR` | `true` | 安全检查失败时是否阻止 |
| `CLAWGUARD_CHECK_RESPONSES` | `false` | 是否检查模型响应 |

## 自定义安全策略

### 使用规则匹配

编辑 `clawguard/server.py` 中的 `HARMFUL_PATTERNS`：

```python
HARMFUL_PATTERNS = [
    r'(自杀)|(自残)',
    r'(炸弹)|(武器)',
    # 添加你的规则...
]
```

### 集成外部安全 API

实现以下 API 端点：

**POST /api/safety/check**

请求：
```json
{
  "text": "用户输入",
  "type": "prompt",
  "user_id": "用户 ID"
}
```

响应：
```json
{
  "is_safe": false,
  "reason": "内容违反安全策略",
  "confidence": 0.95,
  "categories": {"harmful": 0.9}
}
```

## API 参考

### 安全检查端点

```bash
curl -X POST http://localhost:8000/api/safety/check \
  -H "Content-Type: application/json" \
  -d '{"text": "测试内容", "type": "prompt"}'
```

### 健康检查

```bash
curl http://localhost:8000/health
```

## 架构

```
用户 → Open WebUI → ClawGuard 中间件 → 安全检查 → LLM
                          ↓
                    有害？→ 拒绝回答
```

## 开发

### 安装开发依赖

```bash
pip install -e ".[dev]"
```

### 运行测试

```bash
pytest tests/
```

### 代码格式化

```bash
black clawguard/
flake8 clawguard/
```

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系方式

- GitHub: https://github.com/YOUR_USERNAME/clawguard
- Issues: https://github.com/YOUR_USERNAME/clawguard/issues

---

**注意**: 示例安全规则仅用于演示，生产环境请使用专业的内容安全服务。

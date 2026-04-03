# 小说剧本转换器 (Novel Script Converter)

将小说章节文本转换为 TTS-ready JSON 格式（role_list + juben），支持本地 Ollama 多模态模型。

## 功能描述

- **输入**: 单个小说章节文件（.txt）或包含多个章节的目录
- **处理**: 调用本地 Ollama 大模型（如 glm-4.7:cloud）分析文本，提取角色和对话
- **输出**: 同名 JSON 文件，包含角色列表和剧本结构
- **验证**: 自动计算准确度（覆盖率 ≥98% 标记为 PASS）

## 触发器

当用户提到以下关键词时激活：
- "小说剧本转换"
- "TTS-ready JSON"
- "有声小说剧本生成"
- "convert novel to JSON"
- 明确提供小说文件路径并要求转换

## 用法

### 快速开始

```bash
# 安装依赖（首次）
pip3 install -r requirements.txt

# 转换单个文件
python3 scripts/convert.py --input /path/to/novel_chapter.txt

# 转换整个目录
python3 scripts/convert.py --input /path/to/novel_dir --force

# 指定配置文件
python3 scripts/convert.py --input /path/to/novel_dir --config config/custom.yaml
```

### 参数说明

| 参数 | 说明 | 默认 |
|------|------|------|
| `--input` | 输入文件或目录路径 | `input` |
| `--config` | 配置文件路径 | `scripts/config.yaml` |
| `--force` | 强制覆盖已有输出 | 否 |
| `--only` | 仅转换指定文件（文件名） | 无 |

### 配置文件结构

```yaml
ollama:
  url: "http://localhost:11434"
  model: "glm-4.7:cloud"    # 支持本地或云模型
  temperature: 0.3
  top_p: 0.9
  num_predict: 48000
  timeout: 600              # 超时（秒）

paths:
  novels_dir: "input"
  logs_dir: "logs"

prompt:
  file: "scripts/prompt_generic.txt"

conversion:
  max_retries: 3
  batch_size: 1
  encoding: "utf-8"
```

## 输出格式

JSON 结构：
```json
{
  "role_list": [
    {
      "name": "旁白",
      "instruct": "一个30岁左右的男性声音，音色沉稳磁性...",
      "text": "代表性台词（5-10字）"
    },
    {
      "name": "角色名",
      "instruct": "音色描述...",
      "text": "该角色的台词示例"
    }
  ],
  "juben": "旁白:章节标题\n旁白:叙述内容...\n角色A:台词...\n角色B:台词..."
}
```

## 验证机制

- 自动对比原文与转换后的内容（去除空白和引号）
- 覆盖率 ≥98%：✅ PASS
- 覆盖率 94-97%：⚠️ CHECK（标记为 .needs_review）
- 覆盖率 <94%：❌ FAIL

## 注意事项

1. **Ollama 服务**: 确保 `ollama serve` 已启动，模型已下载
2. **云模型**: `glm-4.7:cloud` 需要网络连接，响应可能较慢
3. **长章节**: 超过 4000 字的章节可能需要 2-5 分钟
4. **超时处理**: 脚本自动重试（最多3次），失败章节跳过
5. **输出位置**: 默认与输入文件同目录，同名 .json

## 故障排除

- **JSON 解析失败**: 检查原始响应保存于 `/tmp/ollama_raw_*.txt`
- **持续超时**: 增大 `timeout` 配置或检查 Ollama 负载
- **准确度低**: 检查 prompt 模板，或对 CHECK 章节手动修正

## 依赖

- Python 3.10+
- `requests`, `pyyaml`, `difflib` (标准库外)
- Ollama 服务（本地或远程）

## License

MIT

## 版本信息

- **版本**: 1.0.0-ubuntu
- **适用平台**: Ubuntu 22.04+ (也适用于其他 Linux 发行版)
- **测试环境**: Ubuntu 22.04, Python 3.12, Ollama
- **注意事项**:
  - 使用 `ollama serve` 启动本地服务
  - 云模型 `glm-4.7:cloud` 需要网络连接
  - 建议使用 screen 或 tmux 运行长时间批量转换


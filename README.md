# 小说JSON转换项目

使用本地 Ollama 大模型将小说章节文本转换为 TTS-ready JSON 格式。

## 目录结构

```
小说JSON转换/
├── input/              # 输入：分章节的 txt 文件
├── output/             # 输出：生成的 json 文件
├── scripts/            # 脚本文件
│   ├── convert.py      # 主转换脚本
│   ├── prompt.txt      # 系统引导词
│   └── config.yaml     # 配置文件
├── logs/               # 运行日志
└── README.md           # 项目说明
```

## 快速开始

1. 将分章节的小说文件（`.txt`）放入 `input/` 目录
2. 确保 Ollama 服务运行在 `http://localhost:11434`  
   ```bash
   ollama serve  # 终端1
   ollama run qwen2.5:7b  # 可选，预加载模型
   ```
3. 执行转换：
   ```bash
   bash run.sh            # 自动检查和启动
   # 或
   python scripts/convert.py
   ```
4. 输出文件保存在 `output/` 目录

## 验证结果

转换完成后运行验证脚本：
```bash
python scripts/validate.py
```

检查 JSON 结构是否完整，包含 `role_list` 和 `juben` 字段。

## 使用示例

首次建议先用单章节测试：
```bash
# 准备一个测试文件：input/示例测试.txt（已提供）
python scripts/convert.py
# 查看输出：output/示例测试.json
```

## 配置说明

编辑 `scripts/config.yaml`：
- `ollama.model`: 模型名称（如 `qwen2.5:7b`, `llama3.1:8b`）
- `ollama.temperature`: 生成随机性（0.0-1.0）
- `paths.input_dir`: 输入目录相对路径
- `paths.output_dir`: 输出目录相对路径

## 提示词定制

系统prompt位于 `scripts/prompt.txt`，包含详细的角色instruct模板和输出格式要求。如需调整，直接编辑该文件。

## 配置

编辑 `scripts/config.yaml`：
- `ollama_url`: Ollama API 地址
- `model_name`: 使用的模型（默认: qwen2.5:7b）
- `temperature`: 生成参数（默认: 0.7）
- `max_retries`: 失败重试次数（默认: 3）

## 输出格式

严格遵循 JSON 结构：
```json
{
  "role_list": [
    {"name": "角色名", "instruct": "音色描述", "text": "台词样本"}
  ],
  "juben": "角色:台词\n角色:台词\n..."
}
```
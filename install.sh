#!/bin/bash
set -e

echo "=== 小说剧本转换器 安装 ==="

# 检查 Python
python3 --version || { echo "错误: 需要 Python 3.10+"; exit 1; }

# 安装依赖
echo "安装依赖..."
pip3 install -r requirements.txt

# 检查 Ollama
if ! command -v ollama &> /dev/null; then
    echo "警告: 未检测到 Ollama，请访问 https://ollama.ai 安装"
else
    echo "检测到 Ollama: $(ollama --version)"
    # 检查模型
    if ! ollama list | grep -q "glm-4.7:cloud"; then
        echo "提示: 未找到模型 glm-4.7:cloud"
        echo "请运行: ollama pull glm-4.7:cloud"
    else
        echo "✅ 模型 glm-4.7:cloud 已就绪"
    fi
fi

echo "安装完成！"
echo "使用方法: python3 scripts/convert.py --input <小说文件或目录>"

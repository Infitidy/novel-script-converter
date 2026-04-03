#!/usr/bin/env python3
"""
快速测试脚本：验证小说剧本转换器是否正常工作
"""

import os
import sys
import json
from pathlib import Path

# 添加技能根目录到路径
SKILL_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

def test_config_load():
    """测试配置文件加载"""
    import yaml
    config_path = SKILL_ROOT / "scripts" / "config.yaml"
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    assert 'ollama' in config
    assert 'model' in config['ollama']
    print("✅ 配置文件加载正常")

def test_prompt_load():
    """测试提示词加载"""
    prompt_path = SKILL_ROOT / "scripts" / "prompt_generic.txt"
    prompt = prompt_path.read_text(encoding='utf-8')
    assert len(prompt) > 100
    print("✅ 提示词加载正常")

def test_sample_conversion():
    """测试示例转换（如果输入目录有文件）"""
    input_dir = SKILL_ROOT / "input"
    if not input_dir.exists():
        input_dir.mkdir()
        print("⚠️  输入目录为空，跳过转换测试")
        return

    txt_files = list(input_dir.glob("*.txt"))
    if not txt_files:
        print("⚠️  输入目录无 txt 文件，跳过转换测试")
        return

    print(f"📝 发现 {len(txt_files)} 个章节，测试转换第一个文件...")
    # 这里不实际调用API，只检查文件读取
    sample = txt_files[0]
    text = sample.read_text(encoding='utf-8')
    assert len(text) > 0
    print(f"✅ 测试文件读取正常: {sample.name} ({len(text)} 字)")

if __name__ == "__main__":
    print("=== 小说剧本转换器 测试 ===\n")
    test_config_load()
    test_prompt_load()
    test_sample_conversion()
    print("\n✅ 全部基础检查通过")

#!/usr/bin/env python3
"""
JSON结果验证脚本
检查转换后的JSON文件结构是否正确。
"""

import json
import sys
from pathlib import Path

def validate_json_file(json_path):
    """验证单个JSON文件"""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ {json_path.name}: JSON语法错误 - {e}")
        return False
    except Exception as e:
        print(f"❌ {json_path.name}: 读取失败 - {e}")
        return False

    errors = []

    # 检查顶层字段
    if 'role_list' not in data:
        errors.append("缺少 role_list 字段")
    if 'juben' not in data:
        errors.append("缺少 juben 字段")

    if errors:
        print(f"❌ {json_path.name}: " + ", ".join(errors))
        return False

    # 检查 role_list
    role_list = data.get('role_list', [])
    if not isinstance(role_list, list):
        print(f"❌ {json_path.name}: role_list 必须是数组")
        return False

    for i, role in enumerate(role_list):
        if 'name' not in role:
            print(f"⚠️  {json_path.name}: role_list[{i}] 缺少 name")
        if 'instruct' not in role:
            print(f"⚠️  {json_path.name}: role_list[{i}] 缺少 instruct")
        if 'text' not in role:
            print(f"⚠️  {json_path.name}: role_list[{i}] 缺少 text")

    # 检查 juben 格式
    juben = data.get('juben', '')
    if not isinstance(juben, str):
        print(f"❌ {json_path.name}: juben 必须是字符串")
        return False

    lines = juben.split('\n')
    for i, line in enumerate(lines[:5]):  # 只检查前5行
        if ':' not in line:
            print(f"⚠️  {json_path.name}: juben 第 {i+1} 行格式错误，缺少 ':'")
        else:
            parts = line.split(':', 1)
            if not parts[0].strip():
                print(f"⚠️  {json_path.name}: juben 第 {i+1} 行角色名为空")

    print(f"✅ {json_path.name}: 结构正确 (role_list: {len(role_list)} 个角色)")
    return True

def main():
    output_dir = Path("output")
    if not output_dir.exists():
        print("❌ output 目录不存在")
        return 1

    json_files = list(output_dir.glob("*.json"))
    if not json_files:
        print("❌ output 目录中没有JSON文件")
        return 1

    print(f"发现 {len(json_files)} 个JSON文件，开始验证...\n")

    valid = 0
    invalid = 0

    for json_file in sorted(json_files):
        if validate_json_file(json_file):
            valid += 1
        else:
            invalid += 1

    print(f"\n验证完成: {valid} 正确, {invalid} 错误")
    return 0 if invalid == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
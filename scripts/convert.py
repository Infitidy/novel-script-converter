#!/usr/bin/env python3
"""
小说JSON转换脚本
读取input目录中的txt章节文件，调用本地Ollama模型转换为TTS-ready JSON，保存到output目录。
"""

import os
import sys
import json
import time
import logging
import yaml
import requests
import re
from pathlib import Path

# 配置日志
def setup_logging(logs_dir):
    log_file = Path(logs_dir) / f"convert_{int(time.time())}.log"
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

# 加载配置
def load_config(config_path):
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config

# 加载系统prompt
def load_prompt(prompt_path):
    with open(prompt_path, 'r', encoding='utf-8') as f:
        prompt = f.read().strip()
    return prompt

# 调用Ollama API
def call_ollama(prompt, text, config, logger, retries=3):
    ollama_url = config['ollama']['url'].rstrip('/')
    model = config['ollama']['model']
    temperature = config['ollama'].get('temperature', 0.7)
    top_p = config['ollama'].get('top_p', 0.9)
    timeout = config['ollama'].get('timeout', 120)

    # 构建消息：系统prompt + 用户输入文本
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": text}
    ]

    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
            "top_p": top_p
        }
    }

    # 如果配置中有 num_predict，添加到 options
    if 'num_predict' in config['ollama']:
        payload['options']['num_predict'] = config['ollama']['num_predict']

    api_endpoint = f"{ollama_url}/api/chat"

    for attempt in range(1, retries + 1):
        try:
            logger.info(f"调用Ollama API (尝试 {attempt}/{retries})...")
            response = requests.post(api_endpoint, json=payload, timeout=timeout)
            response.raise_for_status()
            result = response.json()
            content = result.get('message', {}).get('content', '').strip()
            logger.info("API调用成功，收到响应")
            return content
        except requests.exceptions.RequestException as e:
            logger.error(f"API请求失败: {e}")
            # 检查是否为 429 限流错误
            is_rate_limit = False
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 429:
                    is_rate_limit = True
                    # 尝试读取 Retry-After 头（秒）
                    retry_after = e.response.headers.get('Retry-After')
                    if retry_after:
                        try:
                            wait = int(retry_after) + 2  # 增加缓冲
                        except ValueError:
                            wait = 30
                    else:
                        wait = 30  # 限流时等待 30 秒
            if is_rate_limit:
                logger.warning(f"速率限制 (429)，等待 {wait} 秒后重试...")
                time.sleep(wait)
                # 限流情况下不计入重试次数限制，继续重试
                continue
            elif attempt < retries:
                sleep_time = 2 ** attempt
                logger.info(f"等待 {sleep_time} 秒后重试...")
                time.sleep(sleep_time)
            else:
                logger.error("达到最大重试次数，放弃")
                raise

# 上下文预热：仅发送系统prompt，不携带章节内容
def reset_context(prompt, config, logger, retries=3):
    """发送只包含系统prompt的请求，用于重置模型上下文"""
    ollama_url = config['ollama']['url'].rstrip('/')
    model = config['ollama']['model']
    temperature = 0.7
    top_p = 0.9
    timeout = config['ollama'].get('timeout', 120)

    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": "请准备好，接下来将发送小说章节进行转换。"}
    ]

    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
            "top_p": top_p
        }
    }

    # 如果配置中有 num_predict，添加到 options
    if 'num_predict' in config['ollama']:
        payload['options']['num_predict'] = config['ollama']['num_predict']

    api_endpoint = f"{ollama_url}/api/chat"

    for attempt in range(1, retries + 1):
        try:
            logger.info("正在重置模型上下文...")
            response = requests.post(api_endpoint, json=payload, timeout=timeout)
            response.raise_for_status()
            logger.info("上下文重置完成")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"上下文重置失败: {e}")
            if attempt < retries:
                time.sleep(2)
            else:
                logger.error("跳过本次重置，继续后续转换")
                return False

# 提取和验证JSON
def extract_json(content, logger):
    """
    从模型返回的文本中提取JSON对象。
    模型应直接输出纯JSON，但可能附带额外的说明文字。
    """
    content = content.strip()

    # 保存原始响应到临时文件用于调试
    debug_file = Path("/tmp") / f"ollama_raw_{int(time.time())}.txt"
    with open(debug_file, 'w', encoding='utf-8') as f:
        f.write(content)
    logger.debug(f"原始响应已保存到: {debug_file}")

    # 如果开头有```json或```，去除代码块标记
    if content.startswith('```json'):
        content = content[7:]
    elif content.startswith('```'):
        content = content[3:]
    if content.endswith('```'):
        content = content[:-3]

    content = content.strip()

    # 尝试解析JSON
    try:
        data = json.loads(content)
        logger.info("成功解析JSON")
        return data
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析失败: {e}")
        logger.debug(f"内容片断: {content[:500]}")
        # 尝试修复常见的转义问题：模型可能使用 \角色名: 而不是 \n角色名:
        # 将所有的 \后面跟非转义字符（不是 n,r,t,b,f,u 等）的情况修复为 \\ 加上那个字符
        import re
        # 匹配 \ 后面不是已知转义序列的情况（如 \n, \r, \t, \\", \\, \/, \b, \f, \uXXXX）
        # 这里简单处理：将 \X（X为任意非十六进制数字和字母的字符，或单独的 \）替换为 \\X
        def fix_invalid_escape(match):
            # match.group(0) 是整个匹配（如 \X），group(1) 是捕获的字符
            full = match.group(0)
            char = match.group(1) if match.group(1) is not None else ''
            # 如果 char 是空（匹配到行尾的 \），直接返回 \\\\
            if not char:
                return '\\\\'
            # 如果 char 是换行符，则改为 \\n
            if char == '\n':
                return '\\\\n'
            # 其他情况，都转为 \\ + char
            return '\\\\' + char

        # 匹配一个反斜杠，后面跟着任意单个字符（但不包括有效的转义序列首字符）
        # 这里简化：先保护已有的 \\ 和 \u 序列，然后处理其他
        # 第一步：将 \\ 替换为临时标记
        temp_marker = '\x00ESCAPED_BACKSLASH\x00'
        content_protected = content.replace('\\\\', temp_marker)

        # 第二步：修复 \n 为 \\n（确保换行符被正确转义）
        content_protected = content_protected.replace('\\n', '\\\\n')

        # 第三步：修复其他孤立的 \ 字符（如 \旁、\杨等）
        # 匹配 \ 后面跟着任意字符（除了 u，因为 \u 是 Unicode 转义）
        content_fixed = re.sub(r'\\(.?)', fix_invalid_escape, content_protected)

        # 第四步：恢复临时标记
        content_fixed = content_fixed.replace(temp_marker, '\\\\')

        try:
            data = json.loads(content_fixed)
            logger.info("JSON解析成功（修复转义问题后）")
            # 保存修复后的内容到日志以便验证
            with open(Path("/tmp") / f"fixed_{int(time.time())}.json", 'w', encoding='utf-8') as f:
                f.write(content_fixed)
            logger.debug(f"修复后的JSON已保存到: /tmp/fixed_{int(time.time())}.json")
            return data
        except Exception as e2:
            logger.error(f"修复后仍无法解析JSON: {e2}")
            logger.debug(f"修复后内容片断: {content_fixed[:500] if 'content_fixed' in locals() else 'N/A'}")
            raise

# 主转换流程

def validate_conversion(txt_path: Path, json_path: Path, logger) -> dict:
    """
    验证转换后的JSON准确度（基于覆盖率）。
    返回: {coverage, all_actions_preserved, passed}
    """
    try:
        txt_content = txt_path.read_text(encoding='utf-8')
        json_data = json.loads(json_path.read_text(encoding='utf-8'))
        juben = json_data.get('juben', '')
        # 提取 juben 中所有 ':' 后面的内容（去除角色名）
        parts = []
        for line in juben.split('\n'):
            if ':' in line:
                _, text = line.split(':', 1)
                parts.append(text.strip())
            else:
                parts.append(line.strip())
        combined = ''.join(parts)
        # 归一化：去除所有空白字符
        def normalize(s):
            # 去除所有空白字符，并去除引号（包括中文引号和英文引号）
            s = re.sub(r'\s+', '', s)
            s = s.replace('“', '').replace('”', '').replace('"', '').replace("'", '')
            return s
        orig_norm = normalize(txt_content)
        conv_norm = normalize(combined)
        if len(orig_norm) == 0:
            coverage = 1.0
        else:
            import difflib
            sm = difflib.SequenceMatcher(None, orig_norm, conv_norm)
            coverage = sm.ratio()
        passed = coverage >= 0.98
        logger.info(f"📊 准确度: {coverage:.2%} | 关键动作: 0/0 | 结果: {'PASS' if passed else 'CHECK'}")
        return {'coverage': coverage, 'all_actions_preserved': True, 'passed': passed}
    except Exception as e:
        logger.error(f"验证失败: {e}")
        return {'coverage': 0.0, 'all_actions_preserved': False, 'passed': False}

def main():
    import argparse
    parser = argparse.ArgumentParser(description='小说JSON转换')
    parser.add_argument('--input', default='input', help='输入目录')
    parser.add_argument('--force', action='store_true', help='强制覆盖已有输出')
    args = parser.parse_args()

    input_dir = Path(args.input)
    if not input_dir.exists():
        logging.error(f"输入目录不存在: {input_dir}")
        return 1

    logs_dir = Path('logs')
    logs_dir.mkdir(exist_ok=True)
    logger = setup_logging(logs_dir)
    config = load_config('scripts/config.yaml')
    prompt_path = config.get('prompt', {}).get('file', 'scripts/prompt.txt')
    prompt = load_prompt(prompt_path)
    logger.info("=== 小说JSON转换启动 ===")
    logger.info(f"Ollama: {config['ollama']['url']} | Model: {config['ollama']['model']}")
    logger.info(f"小说目录: {input_dir}")

    # 重置上下文
    logger.info("正在重置模型上下文...")
    reset_context(prompt, config, logger)

    txt_files = sorted(input_dir.glob('*.txt'))
    total = len(txt_files)
    logger.info(f"发现 {total} 个章节文件，开始转换...")

    processed = passed = checked = failed = 0

    for txt_path in txt_files:
        json_path = txt_path.with_suffix('.json')
        if json_path.exists() and not args.force:
            logger.info(f"输出文件已存在，跳过: {txt_path.name}")
            continue
        logger.info(f"处理文件: {txt_path.name}")
        try:
            text = txt_path.read_text(encoding='utf-8')
            logger.info(f"章节字数: {len(text)}")
            content = call_ollama(prompt, text, config, logger)
            data = extract_json(content, logger)
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存: {json_path.name}")
            # 验证
            result = validate_conversion(txt_path, json_path, logger)
            if result['passed']:
                passed += 1
            else:
                marker = json_path.with_suffix('.json.needs_review')
                marker.touch()
                logger.warning(f"准确度不足，标记为需审核: {txt_path.name}")
                checked += 1
            processed += 1
        except Exception as e:
            logger.exception(f"处理文件异常: {txt_path.name}")
            failed += 1

    logger.info(f"完成: {processed} 处理, {passed} 通过, {checked} 需审核, {failed} 失败")
    return 0

if __name__ == '__main__':
    import sys
    sys.exit(main())

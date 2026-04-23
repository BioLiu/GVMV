#!/usr/bin/env python3
import json
import re
import argparse
from typing import List, Dict, Any


def clean_html_class_name(name: str) -> str:
    """
    清理字符串使其符合HTML class名称规范
    只允许字母、数字、连字符和下划线，且不能以数字开头
    """
    # 将非字母数字字符替换为下划线
    cleaned = re.sub(r'[^a-zA-Z0-9]', '_', name)
    # 如果以数字开头，在前面添加下划线
    if cleaned and cleaned[0].isdigit():
        cleaned = '_' + cleaned
    # 确保不以连字符开头
    if cleaned.startswith('-'):
        cleaned = '_' + cleaned[1:]
    return cleaned


def parse_smart_results(file_path: str) -> Dict[str, Any]:
    """
    解析SMART批处理输出结果
    """
    with open(file_path, 'r') as f:
        content = f.read()

    # 检查CRC校验
    crc_match = re.search(r'CRC_PASSED=(\d+)', content)
    crc_passed = crc_match.group(1) == '1' if crc_match else False

    # 提取特征数量
    feature_count_match = re.search(r'NUMBER_OF_FEATURES_FOUND=(\d+)', content)
    feature_count = int(feature_count_match.group(1)) if feature_count_match else 0

    # 提取域信息
    domains = []
    domain_blocks = re.findall(
        r'DOMAIN=([^\n]+)\nSTART=(\d+)\nEND=(\d+)\nEVALUE=([^\n]+)\nTYPE=([^\n]+)\nSTATUS=([^\n]+)', content)

    for domain_block in domain_blocks:
        domain_name, start, end, evalue, domain_type, status = domain_block

        # 解析状态
        status_parts = status.split('|')
        visibility = status_parts[0] if len(status_parts) > 0 else 'visible'
        quality = status_parts[1] if len(status_parts) > 1 else 'OK'

        # 转换evalue为数值
        try:
            if evalue.lower() == 'null' or evalue == '0':
                score = 0.0
            else:
                score = float(evalue)
        except ValueError:
            score = 0.0


        # 生成融合database信息的sig_acc，确保同一种database不同的domain_name有区分
        database_clean = clean_html_class_name(domain_type)
        domain_clean = clean_html_class_name(domain_name)
        sig_acc = f"{database_clean}_{domain_clean}"

        domain_info = {
            "database": domain_type,
            "sig_acc": sig_acc,
            "sig_desc": domain_name,
            "start": int(start),
            "stop": int(end),
            "score": score,
            "status": visibility
        }

        domains.append(domain_info)

    return {
        "crc_passed": crc_passed,
        "feature_count": feature_count,
        "domains": domains
    }


def main():
    parser = argparse.ArgumentParser(description='Parse SMART batch results')
    parser.add_argument('-i', '--input', required=True, help='Input SMART results file')
    parser.add_argument('-o', '--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    try:
        results = parse_smart_results(args.input)

        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"Successfully parsed SMART results. Found {results['feature_count']} domains.")

    except Exception as e:
        print(f"Error parsing SMART results: {e}")
        raise


if __name__ == '__main__':
    main()
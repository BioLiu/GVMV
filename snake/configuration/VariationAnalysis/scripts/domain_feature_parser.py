#!/usr/bin/env python3
import json
import re
import argparse
from typing import List, Dict, Any


def parse_domain_feature_results(file_path: str) -> Dict[str, Any]:
    """
    解析SMART批处理输出结果
    """
    with open(file_path, 'r') as f:
        # 提取域信息
        domains = []
        feature_count = 0
        for line in f:
            li = line.strip().split('\t')
            sig_acc = li[0] + '-' + li[1] + '-' + li[2]

            domain_info = {
                "database": '',
                "sig_acc": sig_acc,
                "sig_desc": li[2],
                "start": int(li[0]),
                "stop": int(li[1]),
                "score": 0,
                "status": True
            }

            domains.append(domain_info)
            feature_count += 1

    return {
        "feature_count": feature_count,
        "domains": domains
    }


def main():
    parser = argparse.ArgumentParser(description='Parse domain features from the file')
    parser.add_argument('-i', '--input', required=True, help='Input SMART results file')
    parser.add_argument('-o', '--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    try:
        results = parse_domain_feature_results(args.input)

        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"Successfully parsed domain feature results. Found {results['feature_count']} domains.")

    except Exception as e:
        print(f"Error parsing domain feature results: {e}")
        raise


if __name__ == '__main__':
    main()
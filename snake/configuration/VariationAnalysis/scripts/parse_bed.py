#!/usr/bin/env python3
import json
import argparse
from typing import List, Dict, Any
import re


def parse_bed_file(file_path: str) -> Dict[str, Any]:
    """
    解析BED格式文件
    BED格式要求：The first base in a chromosome is numbered 0
    """
    with open(file_path, 'r') as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    # 存储不同特征类型
    genes = []
    mrnas = []
    utrs = []
    cds_regions = []

    for line in lines:
        parts = line.split('\t')
        if len(parts) < 6:
            continue

        chrom = parts[0]
        start = int(parts[1])  # BED格式是0-based
        end = int(parts[2])  # BED格式是1-based，所以实际位置是 [start, end)
        name = parts[3] if len(parts) > 3 else ''
        score = parts[4] if len(parts) > 4 and parts[4] != '.' else '0'
        strand = parts[5] if len(parts) > 5 else '+'

        # 解析特征类型
        feature_type = 'unknown'
        feature_id = name

        if 'gene' in name.lower():
            feature_type = 'gene'
            genes.append({
                'chrom': chrom,
                'start': start,
                'end': end,
                'strand': strand,
                'name': name
            })
        elif 'mrna' in name.lower():
            feature_type = 'mRNA'
            mrnas.append({
                'chrom': chrom,
                'start': start,
                'end': end,
                'strand': strand,
                'name': name
            })
        elif 'utr' in name.lower():
            feature_type = 'UTR'
            utrs.append({
                'chrom': chrom,
                'start': start,
                'end': end,
                'strand': strand,
                'name': name
            })
        elif 'cds' in name.lower():
            feature_type = 'CDS'
            cds_regions.append({
                'chrom': chrom,
                'start': start,
                'end': end,
                'strand': strand,
                'name': name
            })

    # 提取基因信息（假设第一个基因为主基因）
    main_gene = genes[0] if genes else {}
    main_mrna = mrnas[0] if mrnas else {}

    # 计算外显子和CDS区域
    exons = sorted([(utr['start'], utr['end']) for utr in utrs] +
                   [(cds['start'], cds['end']) for cds in cds_regions],
                   key=lambda x: x[0])

    coding_regions = sorted([(cds['start'], cds['end']) for cds in cds_regions],
                            key=lambda x: x[0])

    # 计算长度
    exon_length = sum(end - start for start, end in exons)
    cds_length = sum(end - start for start, end in coding_regions)

    result = {
        "gene": main_gene.get('name', '').split(':')[-1].replace('gene', ''),
        "isoform": {
            "id": main_mrna.get('name', '').split(':')[-1].replace('mRNA', ''),
            "mrnaAcc": main_mrna.get('name', '').split(':')[-1].replace('mRNA', ''),
            "length": cds_length // 3,  # 蛋白质长度
            "domains": []  # 将由SMART结果填充
        },
        "exon": exons,
        "coding": coding_regions,
        "exonLength": exon_length,
        "cdsLength": cds_length,
        "chrom": main_gene.get('chrom', ''),
        "strand": main_gene.get('strand', '+'),
        "txStart": main_gene.get('start', 0),
        "txEnd": main_gene.get('end', 0),
        "cdsStart": coding_regions[0][0] if coding_regions else main_gene.get('start', 0),
        "cdsEnd": coding_regions[-1][1] if coding_regions else main_gene.get('end', 0),
        "exonCount": len(exons)
    }

    return result


def main():
    parser = argparse.ArgumentParser(description='Parse BED format gene features')
    parser.add_argument('-i', '--input', required=True, help='Input BED file')
    parser.add_argument('-o', '--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    try:
        result = parse_bed_file(args.input)

        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)

        print(f"Successfully parsed BED file. Found gene: {result['gene']}")

    except Exception as e:
        print(f"Error parsing BED file: {e}")
        raise


if __name__ == '__main__':
    main()
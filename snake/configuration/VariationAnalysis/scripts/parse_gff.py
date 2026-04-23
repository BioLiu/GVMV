#!/usr/bin/env python3
import json
import argparse
from typing import List, Dict, Any, Optional, Set, Tuple
import re


def detect_format(lines: List[str]) -> str:
    """
    检测文件是GFF还是GTF格式
    """
    for line in lines:
        if line.startswith('#'):
            continue

        if 'gene_id "' in line and 'transcript_id "' in line:
            return 'gtf'
        elif 'ID=' in line:
            return 'gff'

    return 'gff'  # 默认GFF


def parse_attributes(attr_string: str, format_type: str) -> Dict[str, str]:
    """
    解析属性字段
    """
    attributes = {}

    if format_type == 'gff':
        # GFF格式: ID=ACADS;Parent=gene123
        # 或者 NCBI GFF3格式: ID=gene-ACADS;Dbxref=GeneID:35;Name=ACADS;gene=ACADS
        parts = attr_string.split(';')
        for part in parts:
            if '=' in part:
                key, value = part.split('=', 1)
                attributes[key.strip()] = value.strip()
    else:
        # GTF格式: gene_id "ACADS"; transcript_id "NM_000017.4"
        parts = re.findall(r'(\S+)\s+"([^"]+)"', attr_string)
        for key, value in parts:
            attributes[key] = value

    return attributes


def extract_gene_name(attributes: Dict[str, str], format_type: str, feature_type: str = '') -> str:
    """
    从属性中提取基因名称
    """
    if format_type == 'gtf':
        return attributes.get('gene_id', '')

    # GFF格式 - 尝试多种可能的键
    # 1. 首先尝试gene属性（NCBI GFF3常用）
    if 'gene' in attributes:
        return attributes['gene']

    # 2. 尝试Name属性
    if 'Name' in attributes:
        name = attributes['Name']
        if name.startswith('gene-'):
            return name[5:]
        return name

    # 3. 尝试从ID中提取
    if 'ID' in attributes:
        id_value = attributes['ID']
        if feature_type == 'gene':
            if id_value.startswith('gene-'):
                return id_value[5:]
            elif id_value.startswith('gene:'):
                return id_value[5:]
        return id_value

    # 4. 尝试其他可能的键
    for key in ['gene_name', 'gene_id', 'geneID']:
        if key in attributes:
            return attributes[key]

    return ''


def extract_transcript_id(attributes: Dict[str, str], format_type: str) -> str:
    """
    从属性中提取转录本ID
    """
    if format_type == 'gtf':
        return attributes.get('transcript_id', '')

    # GFF格式
    # 1. 尝试transcript_id属性
    if 'transcript_id' in attributes:
        return attributes['transcript_id']

    # 2. 尝试从ID中提取
    if 'ID' in attributes:
        id_value = attributes['ID']
        if id_value.startswith('rna-'):
            return id_value[4:]
        elif id_value.startswith('transcript:'):
            return id_value[11:]
        elif ':' in id_value and not id_value.startswith('gene-'):
            # 尝试从类似 "NM_000017.4:1..1859" 中提取
            if '..' in id_value:
                return id_value.split(':')[0]
        return id_value

    # 3. 尝试从Name属性中提取
    if 'Name' in attributes:
        name = attributes['Name']
        if name.startswith('NM_') or name.startswith('NR_') or name.startswith('XM_') or name.startswith('XR_'):
            return name

    return ''


def find_transcript_features(lines: List[str], target_transcript: str, format_type: str) -> List[str]:
    """
    查找与目标转录本相关的所有特征行

    步骤：
    1. 找到目标转录本行
    2. 找到该转录本的所有子特征（通过Parent属性）
    3. 找到转录本对应的基因特征
    4. 返回所有相关行
    """
    # 存储所有相关的行
    relevant_lines = []

    # 第一步：找到目标转录本行和相关信息
    transcript_id = None  # 转录本的ID（如rna-NM_000017.4）
    gene_id = None  # 基因的ID（如gene-ACADS）
    transcript_line = None

    for line in lines:
        if not line.strip() or line.startswith('#'):
            continue

        parts = line.split('\t')
        if len(parts) < 9:
            continue

        feature_type = parts[2].lower()
        attributes = parse_attributes(parts[8], format_type)

        # 检查是否是目标转录本
        is_target = False

        # 检查transcript_id属性
        attr_transcript_id = extract_transcript_id(attributes, format_type)
        if attr_transcript_id == target_transcript:
            is_target = True

        # 检查ID属性（可能带有rna-前缀）
        if 'ID' in attributes:
            id_value = attributes['ID']
            if (id_value == target_transcript or
                    id_value == f"rna-{target_transcript}" or
                    (id_value.startswith("rna-") and id_value[4:] == target_transcript)):
                is_target = True

        # 检查Name属性
        if 'Name' in attributes and attributes['Name'] == target_transcript:
            is_target = True

        if is_target and feature_type in ['mrna', 'transcript', 'primary_transcript']:
            transcript_line = line
            transcript_id = attributes.get('ID')
            gene_id = attributes.get('Parent')
            relevant_lines.append(line)
            break

    if not transcript_line:
        raise ValueError(f"Target transcript '{target_transcript}' not found in the file")

    print(f"Found transcript line: {transcript_line[:100]}...")
    print(f"Transcript ID: {transcript_id}")
    print(f"Gene ID: {gene_id}")

    # 第二步：找到所有子特征（Parent指向转录本ID）
    for line in lines:
        if not line.strip() or line.startswith('#'):
            continue

        parts = line.split('\t')
        if len(parts) < 9:
            continue

        attributes = parse_attributes(parts[8], format_type)
        parent = attributes.get('Parent')

        # 如果Parent指向转录本ID，则包含该行
        if parent and (parent == transcript_id or
                       parent == f"rna-{target_transcript}" or
                       parent == target_transcript):
            relevant_lines.append(line)

    # 第三步：找到基因特征（ID等于转录本的Parent）
    if gene_id:
        for line in lines:
            if not line.strip() or line.startswith('#'):
                continue

            parts = line.split('\t')
            if len(parts) < 9:
                continue

            attributes = parse_attributes(parts[8], format_type)
            feature_id = attributes.get('ID')

            if feature_id == gene_id and parts[2].lower() == 'gene':
                relevant_lines.append(line)
                break

    # 去除重复的行
    unique_lines = []
    seen = set()
    for line in relevant_lines:
        if line not in seen:
            seen.add(line)
            unique_lines.append(line)

    print(f"Found {len(unique_lines)} relevant lines for transcript '{target_transcript}'")

    return unique_lines


def calculate_cds_from_exons(exons: List[Tuple[int, int]], cds_start: int, cds_end: int) -> List[Tuple[int, int]]:
    """
    根据外显子和CDS的起止位置计算CDS区间

    参数:
    - exons: 外显子列表，每个元素为(start, end)元组
    - cds_start: CDS起始位置
    - cds_end: CDS结束位置

    返回:
    - CDS区间列表，每个元素为(start, end)元组
    """
    cds_segments = []

    for exon_start, exon_end in exons:
        # 计算外显子与CDS的重叠部分
        overlap_start = max(exon_start, cds_start)
        overlap_end = min(exon_end, cds_end)

        # 如果有重叠部分，则添加到CDS片段中
        if overlap_start <= overlap_end:
            cds_segments.append((overlap_start, overlap_end))

    return cds_segments


def parse_gff_file(file_path: str, target_transcript: Optional[str] = None, feature: str = 'gff') -> Dict[str, Any]:
    """
    解析GFF/GTF格式文件，兼容NCBI GFF3格式
    可指定目标转录本进行解析

    Parameters:
    -----------
    file_path : str
        输入文件路径
    target_transcript : Optional[str]
        目标转录本ID（当feature='gff'时需要）
    feature : str
        文件类型，'gff'表示基因组GFF文件，'accession'表示NCBI转录本GFF文件
    """
    # 读取所有行
    with open(file_path, 'r') as f:
        all_lines = [line.rstrip('\n') for line in f]

    # 检测格式
    format_type = detect_format(all_lines)
    print(f"Detected format: {format_type}")
    print(f"Feature type: {feature}")

    # 根据feature类型选择解析策略
    if feature == 'accession':
        # 对于accession文件，直接解析整个文件，不需要指定目标转录本
        # 过滤掉注释行和空行
        lines_to_parse = [line for line in all_lines if line.strip() and not line.startswith('#')]
        print(f"Parsing accession file directly, found {len(lines_to_parse)} features")
    else:
        # 对于gff文件，保持原有逻辑
        # 如果指定了目标转录本，只获取相关行
        if target_transcript:
            lines_to_parse = find_transcript_features(all_lines, target_transcript, format_type)
        else:
            # 过滤掉注释行和空行
            lines_to_parse = [line for line in all_lines if line.strip() and not line.startswith('#')]

    features = []

    for line in lines_to_parse:
        parts = line.split('\t')
        if len(parts) < 9:
            continue

        chrom = parts[0]
        source = parts[1]
        feature_type = parts[2].lower()
        start = int(parts[3])  # GFF是1-based，保持原样，不移除-1
        end = int(parts[4])
        score = parts[5]
        strand = parts[6]
        phase = parts[7] if len(parts) > 7 else '.'
        attributes = parse_attributes(parts[8], format_type)

        # 提取基因名和转录本ID
        gene_name = extract_gene_name(attributes, format_type, feature_type)
        transcript_id = extract_transcript_id(attributes, format_type)

        features.append({
            'type': feature_type,
            'chrom': chrom,
            'source': source,
            'start': start,
            'end': end,
            'strand': strand,
            'phase': phase,
            'attributes': attributes,
            'gene_name': gene_name,
            'transcript_id': transcript_id
        })

    # 提取基因和转录本信息
    genes = [f for f in features if f['type'] == 'gene']
    mrnas = [f for f in features if f['type'] in ['mrna', 'transcript', 'primary_transcript']]
    utrs = [f for f in features if f['type'] in ['utr', 'five_prime_utr', 'three_prime_utr']]
    cds_regions = [f for f in features if f['type'] == 'cds']
    exons = [f for f in features if f['type'] == 'exon']

    # 对于accession文件，如果没有mRNA特征，但有一个CDS特征，则从CDS和exon构建转录本信息
    if feature == 'accession' and not mrnas and cds_regions and exons:
        # 创建一个虚拟的mRNA特征
        if genes:
            main_gene = genes[0]
            # 从基因创建mRNA特征
            mrna_feature = {
                'type': 'mrna',
                'chrom': main_gene.get('chrom', ''),
                'source': main_gene.get('source', ''),
                'start': main_gene.get('start', 0),
                'end': main_gene.get('end', 0),
                'strand': main_gene.get('strand', '+'),
                'phase': '.',
                'attributes': main_gene.get('attributes', {}),
                'gene_name': main_gene.get('gene_name', ''),
                'transcript_id': extract_transcript_id(main_gene.get('attributes', {}), format_type)
            }
            # 尝试从region行获取转录本ID
            for line in all_lines:
                if line.startswith('#'):
                    continue
                parts = line.split('\t')
                if len(parts) >= 9 and parts[2].lower() == 'region':
                    region_attrs = parse_attributes(parts[8], format_type)
                    if 'ID' in region_attrs:
                        id_value = region_attrs['ID']
                        if ':' in id_value:
                            mrna_feature['transcript_id'] = id_value.split(':')[0]
                        else:
                            mrna_feature['transcript_id'] = id_value
                    break
            mrnas.append(mrna_feature)
            features.append(mrna_feature)

    # 使用第一个基因和第一个mRNA
    main_gene = genes[0] if genes else {}
    main_mrna = mrnas[0] if mrnas else {}

    # 如果没有显式的外显子，从UTR和CDS构建
    if not exons:
        exon_candidates = utrs + cds_regions
        # 合并重叠的区域
        if exon_candidates:
            sorted_candidates = sorted(exon_candidates, key=lambda x: x['start'])
            merged = []
            current = sorted_candidates[0].copy()

            for candidate in sorted_candidates[1:]:
                if candidate['start'] <= current['end']:
                    current['end'] = max(current['end'], candidate['end'])
                else:
                    merged.append(current)
                    current = candidate.copy()

            merged.append(current)
            exons = merged

    # 排序外显子和CDS区域
    exons = sorted(exons, key=lambda x: x['start'])
    coding_regions = sorted(cds_regions, key=lambda x: x['start'])

    # 对于accession文件，根据Exon计算CDS区间
    if feature == 'accession' and cds_regions and exons:
        # 获取CDS的起始和结束位置
        cds_start = coding_regions[0]['start']
        cds_end = coding_regions[-1]['end']

        # 将exon转换为(start, end)元组列表
        exon_tuples = [(exon['start'], exon['end']) for exon in exons]

        # 计算CDS区间
        cds_segments = calculate_cds_from_exons(exon_tuples, cds_start, cds_end)

        # 更新coding_regions为计算得到的CDS片段
        coding_regions = []
        for i, (seg_start, seg_end) in enumerate(cds_segments):
            coding_regions.append({
                'type': 'cds',
                'start': seg_start,
                'end': seg_end,
                'strand': exons[0].get('strand', '+') if exons else '+',
                'phase': '0' if i == 0 else '.',
                'attributes': {}
            })

        print(f"Calculated {len(coding_regions)} CDS segments from exons for accession file")

    # 计算长度
    exon_length = sum(exon['end'] - exon['start'] + 1 for exon in exons) if exons else 0
    cds_length = sum(cds['end'] - cds['start'] + 1 for cds in coding_regions) if coding_regions else 0

    # 提取基因名称
    gene_name = ''
    if main_gene:
        gene_name = main_gene.get('gene_name', '')
        if not gene_name and 'attributes' in main_gene:
            gene_name = extract_gene_name(main_gene['attributes'], format_type, 'gene')

    # 如果还没有基因名，尝试从mRNA中提取
    if not gene_name and main_mrna:
        gene_name = main_mrna.get('gene_name', '')

    # 提取转录本ID
    mrna_id = ''
    if main_mrna:
        mrna_id = main_mrna.get('transcript_id', '')
        if not mrna_id and 'attributes' in main_mrna:
            mrna_id = extract_transcript_id(main_mrna['attributes'], format_type)

    # 对于accession文件，如果没有找到转录本ID，尝试从文件名或第一行region获取
    if feature == 'accession' and not mrna_id:
        # 尝试从region行获取
        for line in all_lines:
            if line.startswith('#'):
                continue
            parts = line.split('\t')
            if len(parts) >= 9 and parts[2].lower() == 'region':
                region_attrs = parse_attributes(parts[8], format_type)
                if 'ID' in region_attrs:
                    id_value = region_attrs['ID']
                    if ':' in id_value:
                        mrna_id = id_value.split(':')[0]
                    else:
                        mrna_id = id_value
                break

        # 如果还没有，使用第一列作为转录本ID
        if not mrna_id and features:
            mrna_id = features[0].get('chrom', '')

    # 确定坐标范围
    if main_gene:
        tx_start = main_gene.get('start', 0)
        tx_end = main_gene.get('end', 0)
        chrom = main_gene.get('chrom', '')
        strand = main_gene.get('strand', '+')
    elif main_mrna:
        tx_start = main_mrna.get('start', 0)
        tx_end = main_mrna.get('end', 0)
        chrom = main_mrna.get('chrom', '')
        strand = main_mrna.get('strand', '+')
    elif exons:
        tx_start = exons[0]['start']
        tx_end = exons[-1]['end']
        chrom = exons[0]['chrom']
        strand = exons[0].get('strand', '+')
    else:
        tx_start = 0
        tx_end = 0
        chrom = ''
        strand = '+'

    # 确定CDS起始和结束
    if coding_regions:
        cds_start = coding_regions[0]['start']
        cds_end = coding_regions[-1]['end']
    elif main_mrna:
        cds_start = main_mrna.get('start', 0)
        cds_end = main_mrna.get('end', 0)
    else:
        cds_start = tx_start
        cds_end = tx_end

    result = {
        "gene": gene_name,
        "isoform": {
            "id": mrna_id,
            "mrnaAcc": mrna_id,
            "length": cds_length // 3 if cds_length > 0 else 0,
            "domains": []
        },
        "exon": [(exon['start'], exon['end']) for exon in exons],
        "coding": [(cds['start'], cds['end']) for cds in coding_regions],
        "exonLength": exon_length,
        "cdsLength": cds_length,
        "chrom": chrom,
        "strand": strand,
        "txStart": tx_start,
        "txEnd": tx_end,
        "cdsStart": cds_start,
        "cdsEnd": cds_end,
        "exonCount": len(exons) if exons else 0
    }

    return result


def main():
    parser = argparse.ArgumentParser(description='Parse GFF/GTF format gene features, compatible with NCBI GFF3')
    parser.add_argument('-i', '--input', required=True, help='Input GFF/GTF file')
    parser.add_argument('-o', '--output', required=True, help='Output JSON file')
    parser.add_argument('-t', '--transcript',
                        help='Target transcript to parse (e.g., NM_000017.4) - required for feature=gff')
    parser.add_argument('-f', '--feature', choices=['gff', 'fasta', 'accession'], default='gff',
                        help='Type of GFF file: "gff" for genomic GFF (default), "accession" for NCBI transcript GFF')

    args = parser.parse_args()

    try:
        # 对于gff类型，如果指定了transcript参数，则传递它；对于accession类型，忽略transcript参数
        if args.feature == 'gff':
            result = parse_gff_file(args.input, args.transcript, args.feature)
        else:
            # 对于accession类型，不需要transcript参数
            result = parse_gff_file(args.input, feature=args.feature)

        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)

        print(f"Successfully parsed {args.feature.upper()} file.")
        print(f"Gene: {result['gene']}")
        print(f"Transcript: {result['isoform']['id']}")
        print(f"Exon count: {result['exonCount']}")
        print(f"CDS length: {result['cdsLength']}")
        print(f"Exon length: {result['exonLength']}")

    except Exception as e:
        print(f"Error parsing GFF/GTF file: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""
整合exonerate的protein2genome和est2genome预测结果
生成符合GFF3格式的基因结构注释文件

修改说明：
1. est2genome中的gene特征作为gene和mRNA的坐标
2. est2genome中的exon作为exon的坐标
3. protein2genome中的cds作为CDS坐标
"""

import sys
import os
import re


def parse_exonerate_output(input_file, model_type):
    """
    解析exonerate原始输出文件，提取GFF特征

    Args:
        input_file: 输入文件路径
        model_type: 模型类型 ('protein2genome' 或 'est2genome')

    Returns:
        list: 特征字典列表
    """
    features = []
    in_gff_section = False

    with open(input_file, 'r') as f:
        for line in f:
            line = line.strip()

            # 跳过注释行和空行
            if not line or line.startswith('#'):
                if line.startswith('##gff-version'):
                    in_gff_section = True
                continue

            # 检测GFF部分开始和结束
            if 'START OF GFF DUMP' in line:
                in_gff_section = True
                continue
            elif 'END OF GFF DUMP' in line:
                in_gff_section = False
                continue
            elif line.startswith('>'):
                break

            # 只处理GFF部分的数据行
            if in_gff_section:
                parts = line.split('\t')
                if len(parts) >= 9:
                    # 清理属性字段
                    attrs = parts[8].rstrip(';')

                    feature = {
                        'seqid': parts[0],
                        'source': 'exonerate',
                        'type': parts[2],
                        'start': int(parts[3]),
                        'end': int(parts[4]),
                        'score': parts[5],
                        'strand': parts[6],
                        'phase': parts[7],
                        'attributes': attrs,
                        'model': model_type
                    }
                    features.append(feature)
                else:
                    attrs = '.'

                    feature = {
                        'seqid': parts[0],
                        'source': 'exonerate',
                        'type': parts[2],
                        'start': int(parts[3]),
                        'end': int(parts[4]),
                        'score': parts[5],
                        'strand': parts[6],
                        'phase': parts[7],
                        'attributes': attrs,
                        'model': model_type
                    }
                    features.append(feature)

    return features


def extract_gene_feature(features):
    """
    从特征列表中提取gene特征

    Args:
        features: 特征列表

    Returns:
        dict: gene特征，如果没有则返回None
    """
    for feat in features:
        if feat['type'].lower() == 'gene':
            return feat
    return None


def extract_exons_from_features(features):
    """
    从特征列表中提取外显子

    Args:
        features: 特征列表

    Returns:
        list: 外显子特征列表
    """
    exons = []

    for feat in features:
        feat_type = feat['type'].lower()

        # 提取exon特征
        if feat_type == 'exon':
            # 清理属性，只保留基本信息
            clean_attrs = re.sub(r'insertions \d+ ; deletions \d+ ; identity [\d.]+ ; similarity [\d.]+',
                                 '', feat['attributes']).strip(' ;')
            if not clean_attrs:
                clean_attrs = '.'

            exon_feat = feat.copy()
            exon_feat['attributes'] = clean_attrs
            exons.append(exon_feat)

    # 按起始位置排序
    exons.sort(key=lambda x: x['start'])
    return exons


def extract_cds_from_features(features):
    """
    从特征列表中提取CDS

    Args:
        features: 特征列表

    Returns:
        list: CDS特征列表
    """
    cds_features = []

    for feat in features:
        feat_type = feat['type'].lower()

        if feat_type == 'cds':
            # 确保CDS有正确的phase信息，如果没有则设置为0
            if feat['phase'] == '.':
                feat['phase'] = '0'
            cds_features.append(feat)

    # 按起始位置排序
    cds_features.sort(key=lambda x: x['start'])
    return cds_features


def calculate_cds_phases(cds_features):
    """
    计算CDS的正确相位
    根据前一个CDS的结束相位和长度计算当前CDS的相位

    Args:
        cds_features: CDS特征列表

    Returns:
        list: 带有正确相位的CDS特征列表
    """
    if not cds_features:
        return cds_features

    # 按起始位置排序
    cds_features.sort(key=lambda x: x['start'])

    # 第一个CDS的相位应该是0
    current_phase = 0
    for i, cds in enumerate(cds_features):
        # 设置当前CDS的相位
        cds['phase'] = str(current_phase)

        # 计算下一个CDS的相位
        cds_length = cds['end'] - cds['start'] + 1
        remainder = cds_length % 3

        if remainder == 0:
            # 如果CDS长度是3的倍数，下一个CDS相位不变
            next_phase = current_phase
        else:
            # 如果CDS长度不是3的倍数，计算下一个相位
            next_phase = (3 - remainder) % 3

        current_phase = next_phase

    return cds_features


def generate_gff3_output(seqid, gene_id, gene_feature, exons, cds_features, output_file):
    """
    生成GFF3格式的输出

    Args:
        seqid: 序列ID
        gene_id: 基因ID
        gene_feature: gene特征字典
        exons: 外显子列表（来自est2genome）
        cds_features: CDS特征列表（来自protein2genome）
        output_file: 输出文件路径
    """
    if not gene_feature:
        print("Error: No gene feature found in est2genome output!")
        return False

    gene_start = gene_feature['start']
    gene_end = gene_feature['end']
    strand = gene_feature['strand']

    with open(output_file, 'w') as f:
        # 写入GFF3头部
        f.write("##gff-version 3\n")
        f.write(f"# Generated by exonerate integration script\n")
        f.write(f"# Sequence: {seqid}\n")
        f.write(f"# Gene: {gene_id}\n")
        f.write(f"# Gene coordinates from est2genome: {gene_start}-{gene_end} ({strand})\n")

        # 写入gene特征
        gene_line = f"{seqid}\texonerate\tgene\t{gene_start}\t{gene_end}\t.\t{strand}\t.\tID=gene-{gene_id}"
        f.write(gene_line + "\n")

        # 写入mRNA特征（使用与gene相同的坐标）
        mrna_id = f"rna-{gene_id}"
        mrna_line = f"{seqid}\texonerate\tmRNA\t{gene_start}\t{gene_end}\t.\t{strand}\t.\tID={mrna_id};Parent=gene-{gene_id}"
        f.write(mrna_line + "\n")

        # 写入exon特征（来自est2genome）
        for i, exon in enumerate(exons, 1):
            exon_id = f"exon-{gene_id}-{i}"
            exon_line = f"{exon['seqid']}\texonerate\texon\t{exon['start']}\t{exon['end']}\t.\t{exon['strand']}\t.\tID={exon_id};Parent={mrna_id}"
            f.write(exon_line + "\n")

        # 写入CDS特征（来自protein2genome）
        if cds_features:
            # 计算正确的CDS相位
            cds_features = calculate_cds_phases(cds_features)

            # 写入CDS特征
            for i, cds in enumerate(cds_features, 1):
                cds_id = f"cds-{gene_id}"
                # 注意：所有CDS共享同一个ID，这是GFF3标准做法
                cds_line = f"{cds['seqid']}\texonerate\tCDS\t{cds['start']}\t{cds['end']}\t.\t{cds['strand']}\t{cds['phase']}\tID={cds_id};Parent={mrna_id}"
                f.write(cds_line + "\n")

    print(f"Generated GFF3 file: {output_file}")
    return True


def main():
    """主函数"""
    if len(sys.argv) < 4:
        print(
            "Usage: python integrate_exonerate.py <protein2genome_output> <est2genome_output> <gene_id> [output_file]")
        print("  protein2genome_output: exonerate protein2genome输出文件")
        print("  est2genome_output: exonerate est2genome输出文件")
        print("  gene_id: 基因ID (如: ACADS)")
        print("  output_file: 可选，输出GFF文件路径 (默认: {gene_id}_features.gff)")
        sys.exit(1)

    # 获取参数
    protein_file = sys.argv[1]
    est_file = sys.argv[2]
    gene_id = sys.argv[3]

    if len(sys.argv) > 4:
        output_file = sys.argv[4]
    else:
        output_file = f"{gene_id}_features.gff"

    # 检查输入文件是否存在
    if not os.path.exists(protein_file):
        print(f"Error: Protein2genome file not found: {protein_file}")
        sys.exit(1)

    if not os.path.exists(est_file):
        print(f"Error: EST2genome file not found: {est_file}")
        sys.exit(1)

    print(f"Processing exonerate results for gene: {gene_id}")
    print(f"  Protein2genome file: {protein_file}")
    print(f"  EST2genome file: {est_file}")
    print(f"  Output file: {output_file}")

    # 解析输入文件
    print("\nParsing exonerate output files...")
    protein_features = parse_exonerate_output(protein_file, 'protein2genome')
    est_features = parse_exonerate_output(est_file, 'est2genome')

    print(f"  Found {len(protein_features)} features in protein2genome")
    print(f"  Found {len(est_features)} features in est2genome")

    # 提取特征
    print("\nExtracting features...")

    # 1. 从est2genome中提取gene特征（用于gene和mRNA坐标）
    est_gene_feature = extract_gene_feature(est_features)
    if not est_gene_feature:
        print("Warning: No gene feature found in est2genome output!")
        # 尝试从protein2genome中找gene特征作为备选
        protein_gene_feature = extract_gene_feature(protein_features)
        if protein_gene_feature:
            print("  Using gene feature from protein2genome as fallback")
            est_gene_feature = protein_gene_feature
        else:
            print("Error: No gene feature found in either input file!")
            sys.exit(1)

    print(
        f"  Gene coordinates from est2genome: {est_gene_feature['start']}-{est_gene_feature['end']} ({est_gene_feature['strand']})")

    # 2. 从est2genome中提取exon特征（作为exon坐标）
    est_exons = extract_exons_from_features(est_features)
    print(f"  Exons from est2genome: {len(est_exons)}")

    if not est_exons:
        print("Warning: No exon features found in est2genome!")
        # 尝试从protein2genome中找exon特征作为备选
        protein_exons = extract_exons_from_features(protein_features)
        if protein_exons:
            print("  Using exon features from protein2genome as fallback")
            est_exons = protein_exons

    # 3. 从protein2genome中提取cds特征（作为CDS坐标）
    cds_features = extract_cds_from_features(protein_features)
    print(f"  CDS features from protein2genome: {len(cds_features)}")

    # 确定序列ID
    seqid = gene_id  # 默认使用基因ID作为序列ID
    if est_gene_feature:
        seqid = est_gene_feature['seqid']

    print(f"\nGene information:")
    print(f"  Sequence ID: {seqid}")
    print(
        f"  Gene region: {est_gene_feature['start']} - {est_gene_feature['end']} ({est_gene_feature['strand']} strand)")
    print(f"  Exon count: {len(est_exons)}")
    print(f"  CDS count: {len(cds_features)}")

    # 检查CDS是否完全包含在gene区域内
    if cds_features:
        cds_start = min(cds['start'] for cds in cds_features)
        cds_end = max(cds['end'] for cds in cds_features)
        if cds_start < est_gene_feature['start'] or cds_end > est_gene_feature['end']:
            print(f"  Warning: CDS region ({cds_start}-{cds_end}) extends beyond gene region!")

    # 检查exon是否完全包含在gene区域内
    if est_exons:
        exon_start = min(exon['start'] for exon in est_exons)
        exon_end = max(exon['end'] for exon in est_exons)
        if exon_start < est_gene_feature['start'] or exon_end > est_gene_feature['end']:
            print(f"  Warning: Exon region ({exon_start}-{exon_end}) extends beyond gene region!")

    # 生成输出
    print("\nGenerating GFF3 output...")
    success = generate_gff3_output(seqid, gene_id, est_gene_feature,
                                   est_exons, cds_features, output_file)

    if success:
        print(f"\nDone! Output saved to {output_file}")

        # 显示输出文件的前几行
        print("\nFirst few lines of output:")
        try:
            with open(output_file, 'r') as f:
                lines = []
                for i, line in enumerate(f):
                    if i < 15:  # 显示前15行
                        lines.append(line.rstrip())
                    else:
                        break
                for line in lines:
                    print(line)
        except Exception as e:
            print(f"Could not read output file: {e}")
    else:
        print("\nFailed to generate output!")


if __name__ == "__main__":
    main()
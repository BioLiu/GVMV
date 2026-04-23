#!/usr/bin/env python3
"""
变异数据转换脚本
将HGVS格式的变异数据转换为基因组坐标格式，输出JSON格式
支持c.开头、Exon开头、Intron开头的HGVS格式
"""

import json
import re
import sys
import pandas as pd
import argparse
import io
from collections import defaultdict


def parse_hgvs_cdna(hgvs_cdna, gene_info=None):
    """
    解析HGVS cDNA格式，支持多种格式：
    1. c.开头：c.2132T>C, c.1978-29A>G, c.1874_1877del
    2. Exon开头：Exon11-13del, Exon15del
    3. Intron开头：Intron10-12del, Intron5del

    返回解析结果字典
    """
    result = {
        'type': None,
        'location_info': None,
        'intron_exon_info': None,
        'ref': '',
        'alt': '',
        'variant_type': ''
    }

    hgvs_str = str(hgvs_cdna).strip()

    # 判断HGVS类型
    if hgvs_str.startswith('c.'):
        # c.开头的HGVS
        result['type'] = 'c'

        # 提取位置信息
        # 匹配c.后跟着的数字（可能包含小数点、加减号、下划线）
        match = re.search(r'c\.(\d+[+-]?\d*)(?:[_-](\d+[+-]?\d*))?', hgvs_str)
        if match:
            if match.group(2):  # 有范围，如c.1874_1877
                pos1 = match.group(1)
                pos2 = match.group(2)
                result['location_info'] = (pos1, pos2)
            else:  # 单个位置
                pos = match.group(1)
                result['location_info'] = (pos,)

        # 智能识别内含子变异
        if match and match.group(1):
            # 检查位置信息中是否包含+或-（内含子变异）
            pos_str = match.group(1)
            if '+' in pos_str or '-' in pos_str:
                # 解析位置，如"1978-29"或"1977+9"
                if '-' in pos_str:
                    base_pos, offset = pos_str.split('-')
                    base_pos = int(base_pos)
                    offset = -int(offset)  # 负值表示在外显子之前
                elif '+' in pos_str:
                    base_pos, offset = pos_str.split('+')
                    base_pos = int(base_pos)
                    offset = int(offset)  # 正值表示在外显子之后

                # 根据base_pos确定外显子编号
                # 这里简化处理：假设base_pos就是cDNA位置
                # 在实际应用中，需要根据基因结构确定base_pos所在的外显子
                # 这里我们根据cDNA位置做一个简单的估算
                # 注意：这只是一个简化的实现，实际应用可能需要更精确的计算
                if offset > 0:
                    # +表示在外显子之后，属于当前外显子的下一个内含子
                    result['intron_exon_info'] = f"intron"
                elif offset < 0:
                    # -表示在外显子之前，属于当前外显子的前一个内含子
                    result['intron_exon_info'] = f"intron"

        # 提取变异类型和碱基变化
        # 查找变异类型：del, dup, ins, >等
        if 'del' in hgvs_str:
            result['variant_type'] = 'del'
            # 尝试提取具体的删除内容
            del_match = re.search(r'del([ACGT]+)?', hgvs_str)
            if del_match and del_match.group(1):
                result['ref'] = del_match.group(1)
                result['alt'] = ''
        elif 'dup' in hgvs_str:
            result['variant_type'] = 'dup'
        elif 'ins' in hgvs_str:
            result['variant_type'] = 'ins'
        elif '>' in hgvs_str:
            result['variant_type'] = 'snv'
            # 提取碱基变化
            snv_match = re.search(r'([ACGT])>([ACGT])', hgvs_str)
            if snv_match:
                result['ref'] = snv_match.group(1)
                result['alt'] = snv_match.group(2)

    elif hgvs_str.startswith('Exon'):
        # Exon开头的HGVS
        result['type'] = 'exon'

        # 匹配Exon后的数字和可能的下划线范围
        # 如：Exon11-13del, Exon15del, Exon1del
        match = re.search(r'Exon(\d+)(?:-(\d+))?(del|dup)?', hgvs_str)
        if match:
            start_exon = int(match.group(1))
            if match.group(2):  # 有范围
                end_exon = int(match.group(2))
                result['location_info'] = (start_exon, end_exon)
                # 较小的外显子编号前的一个内含子
                intron_num = max(1, start_exon - 1)
                result['intron_exon_info'] = f"Intron{intron_num}"
            else:  # 单个外显子
                result['location_info'] = (start_exon,)
                intron_num = max(1, start_exon - 1)
                result['intron_exon_info'] = f"Intron{intron_num}"

            if match.group(3):
                result['variant_type'] = match.group(3)

    elif hgvs_str.startswith('Intron'):
        # Intron开头的HGVS
        result['type'] = 'intron'

        # 匹配Intron后的数字和可能的下划线范围
        match = re.search(r'Intron(\d+)(?:-(\d+))?(del|dup)?', hgvs_str)
        if match:
            start_intron = int(match.group(1))
            if match.group(2):  # 有范围
                end_intron = int(match.group(2))
                result['location_info'] = (start_intron, end_intron)
                # 使用较小的内含子编号
                result['intron_exon_info'] = f"Intron{start_intron}"
            else:  # 单个内含子
                result['location_info'] = (start_intron,)
                result['intron_exon_info'] = f"Intron{start_intron}"

            if match.group(3):
                result['variant_type'] = match.group(3)

    return result


def calculate_genomic_position_from_cdna(cdna_pos, gene_info):
    """
    根据cDNA位置计算基因组位置
    支持格式：2132, 1978-29, 1977+9等

    返回: (基因组位置, 区域类型, 区域编号)
    区域类型: 'exon' 或 'intron'
    区域编号: 外显子编号或内含子编号
    """
    # 解析cDNA位置
    if '-' in cdna_pos:
        main_pos, offset = cdna_pos.split('-')
        offset = -int(offset)  # 负值表示在外显子之前
        offset_sign = '-'
        offset_value = int(offset)
    elif '+' in cdna_pos:
        main_pos, offset = cdna_pos.split('+')
        offset = int(offset)  # 正值表示在外显子之后
        offset_sign = '+'
        offset_value = int(offset)
    else:
        main_pos = cdna_pos
        offset = 0
        offset_sign = None

    main_pos = int(main_pos)

    # 获取基因的编码区域和外显子信息
    coding_regions = gene_info['coding']
    exons = gene_info['exon']
    strand = gene_info['strand']

    # 计算每个外显子的CDS长度和累积长度
    cds_lengths = []
    cumulative_length = 0

    for i, (cds_start, cds_end) in enumerate(coding_regions):
        cds_length = cds_end - cds_start + 1
        cds_lengths.append({
            'exon_index': i,
            'start': cds_start,
            'end': cds_end,
            'length': cds_length,
            'cumulative_start': cumulative_length + 1,
            'cumulative_end': cumulative_length + cds_length
        })
        cumulative_length += cds_length

    # 查找cDNA位置对应的外显子
    for cds_info in cds_lengths:
        if main_pos >= cds_info['cumulative_start'] and main_pos <= cds_info['cumulative_end']:
            # 计算在CDS区域内的偏移
            offset_in_cds = main_pos - cds_info['cumulative_start']

            # 确定外显子编号
            exon_number = cds_info['exon_index'] + 1

            # 计算基因组位置
            if strand == '+':
                genomic_pos = cds_info['start'] + offset_in_cds
            else:
                genomic_pos = cds_info['end'] - offset_in_cds

            # 考虑内含子偏移
            if offset != 0:
                # 这是内含子变异
                if strand == '+':
                    if offset > 0:  # 在外显子之后
                        genomic_pos = cds_info['end'] + offset
                        # 属于当前外显子之后的内含子
                        intron_number = exon_number
                    else:  # 在外显子之前，offset为负
                        genomic_pos = cds_info['start'] + offset
                        # 属于当前外显子之前的内含子
                        intron_number = exon_number - 1
                else:
                    if offset > 0:  # 在外显子之后
                        genomic_pos = cds_info['start'] - offset
                        # 属于当前外显子之后的内含子（负链方向）
                        intron_number = exon_number
                    else:  # 在外显子之前
                        genomic_pos = cds_info['end'] - offset
                        # 属于当前外显子之前的内含子
                        intron_number = exon_number - 1

                # 确保内含子编号有效
                if intron_number < 1:
                    intron_number = 1
                elif intron_number >= len(exons):
                    intron_number = len(exons) - 1

                return f"{gene_info['chrom']}:{genomic_pos}", "intron", intron_number
            else:
                # 外显子内的变异
                return f"{gene_info['chrom']}:{genomic_pos}", "exon", exon_number

    return None, None, None


def calculate_exon_location(exon_nums, gene_info):
    """
    根据外显子编号计算基因组位置
    """
    exons = gene_info['exon']
    strand = gene_info['strand']

    if len(exon_nums) == 1:
        # 单个外显子
        exon_num = exon_nums[0]
        if exon_num <= len(exons):
            exon_start, exon_end = exons[exon_num - 1]
            return f"{gene_info['chrom']}:{exon_start}-{exon_end}"
    else:
        # 多个外显子
        start_exon = min(exon_nums)
        end_exon = max(exon_nums)

        if start_exon <= len(exons) and end_exon <= len(exons):
            start_pos = exons[start_exon - 1][0]
            end_pos = exons[end_exon - 1][1]
            return f"{gene_info['chrom']}:{start_pos}-{end_pos}"

    return None


def calculate_intron_location(intron_nums, gene_info):
    """
    根据内含子编号计算基因组位置
    内含子位于外显子之间
    """
    exons = gene_info['exon']
    strand = gene_info['strand']

    if len(intron_nums) == 1:
        # 单个内含子
        intron_num = intron_nums[0]
        # 内含子位于外显子intron_num和intron_num+1之间
        if intron_num < len(exons):  # 内含子编号从1开始，最后一个内含子编号为len(exons)-1
            # 获取相邻外显子的位置
            if strand == '+':
                # 内含子起点为上一个外显子的终点+1
                # 内含子终点为下一个外显子的起点-1
                prev_exon_end = exons[intron_num - 1][1] + 1
                next_exon_start = exons[intron_num][0] - 1
                return f"{gene_info['chrom']}:{prev_exon_end}-{next_exon_start}"
            else:
                # 负链：需要反转
                prev_exon_start = exons[intron_num][0] - 1
                next_exon_end = exons[intron_num - 1][1] + 1
                return f"{gene_info['chrom']}:{prev_exon_start}-{next_exon_end}"
    else:
        # 多个内含子
        start_intron = min(intron_nums)
        end_intron = max(intron_nums)

        if end_intron < len(exons):
            if strand == '+':
                # 第一个内含子的起点
                start_pos = exons[start_intron - 1][1] + 1
                # 最后一个内含子的终点
                end_pos = exons[end_intron][0] - 1
                return f"{gene_info['chrom']}:{start_pos}-{end_pos}"
            else:
                # 负链
                start_pos = exons[end_intron][0] - 1
                end_pos = exons[start_intron - 1][1] + 1
                return f"{gene_info['chrom']}:{start_pos}-{end_pos}"

    return None


def load_gene_structure(json_file):
    """加载基因结构信息"""
    with open(json_file, 'r') as f:
        return json.load(f)


def process_variation_data(input_file, json_file, output_file):
    """处理变异数据"""

    # 加载基因结构信息
    gene_info = load_gene_structure(json_file)

    # 读取输入JSON文件
    with open(input_file, 'r') as f:
        input_data = json.load(f)

    # 使用defaultdict来合并相同变异的记录
    # 键: (Gene, HGVS_cDNA, HGVS_protein)
    # 值: 包含所有标签的字典
    merged_records = defaultdict(dict)

    # 处理每个数据项
    all_labels = set()  # 收集所有的标签类型

    for data_item in input_data:
        key = data_item.get('key')
        label = data_item.get('label')
        content = data_item.get('content', '')

        all_labels.add(label)

        # 将content转换为DataFrame
        lines = content.strip().split('\n')
        if not lines:
            continue

        # 检查列数
        first_line = lines[0]
        num_columns = len(first_line.split('\t'))

        if num_columns == 8:
            # 8列格式：Location, REF, ALT, Gene, Intron_Exon, HGVS_cDNA, HGVS_protein, label
            df = pd.read_csv(io.StringIO(content), sep='\t', header=None,
                             names=['Location', 'REF', 'ALT', 'Gene', 'Intron_Exon',
                                    'HGVS_cDNA', 'HGVS_protein', label])

            for index, row in df.iterrows():
                # 创建变异标识键
                record_key = (row['Gene'], row['HGVS_cDNA'], row['HGVS_protein'])

                # 如果这是该变异的第一个记录，初始化基础信息
                if not merged_records[record_key]:
                    merged_records[record_key] = {
                        'Location': row['Location'],
                        'REF': row['REF'],
                        'ALT': row['ALT'],
                        'Gene': row['Gene'],
                        'Intron_Exon': row['Intron_Exon'],
                        'HGVS_cDNA': row['HGVS_cDNA'],
                        'HGVS_protein': row['HGVS_protein']
                    }

                # 添加当前标签信息
                merged_records[record_key][label] = row[label]

        elif num_columns == 4:
            # 4列格式：Gene, HGVS_cDNA, HGVS_protein, label
            df = pd.read_csv(io.StringIO(content), sep='\t', header=None,
                             names=['Gene', 'HGVS_cDNA', 'HGVS_protein', label])

            for index, row in df.iterrows():
                gene = row['Gene']
                hgvs_cdna = row['HGVS_cDNA']
                hgvs_protein = row['HGVS_protein']
                label_value = row[label]

                # 创建变异标识键
                record_key = (gene, hgvs_cdna, hgvs_protein)

                # 如果这是该变异的第一个记录，需要解析HGVS获取基础信息
                if record_key not in merged_records or not merged_records[record_key]:
                    # 解析HGVS
                    hgvs_info = parse_hgvs_cdna(hgvs_cdna, gene_info)

                    if hgvs_info['type'] is None:
                        print(f"警告: 无法解析HGVS格式: {hgvs_cdna}")
                        # 仍然创建记录，但使用默认值
                        merged_records[record_key] = {
                            'Location': 'N/A',
                            'REF': '',
                            'ALT': '',
                            'Gene': gene,
                            'Intron_Exon': 'N/A',
                            'HGVS_cDNA': hgvs_cdna,
                            'HGVS_protein': hgvs_protein
                        }
                    else:
                        # 根据HGVS类型处理
                        location = 'N/A'
                        intron_exon = 'N/A'
                        ref = ''
                        alt = ''

                        if hgvs_info['type'] == 'c':
                            # c.开头的HGVS
                            if hgvs_info['location_info']:
                                if len(hgvs_info['location_info']) == 2:
                                    # 有范围的情况，如c.1874_1877
                                    cdna_pos1, cdna_pos2 = hgvs_info['location_info']
                                    location1, region_type1, region_num1 = calculate_genomic_position_from_cdna(
                                        cdna_pos1, gene_info)
                                    location2, region_type2, region_num2 = calculate_genomic_position_from_cdna(
                                        cdna_pos2, gene_info)

                                    if location1 and location2:
                                        # 提取基因组位置数字
                                        pos1 = int(location1.split(':')[1])
                                        pos2 = int(location2.split(':')[1])
                                        start_pos = min(pos1, pos2)
                                        end_pos = max(pos1, pos2)
                                        location = f"{gene_info['chrom']}:{start_pos}-{end_pos}"

                                        # 确定区域信息
                                        if region_type1 == region_type2:
                                            if region_num1 == region_num2:
                                                intron_exon = f"{region_type1}{region_num1}"
                                            else:
                                                intron_exon = f"{region_type1}{min(region_num1, region_num2)}-{max(region_num1, region_num2)}"
                                        else:
                                            intron_exon = f"{region_type1}{region_num1}-{region_type2}{region_num2}"
                                else:
                                    # 单个位置
                                    cdna_pos = hgvs_info['location_info'][0]
                                    location, region_type, region_num = calculate_genomic_position_from_cdna(cdna_pos,
                                                                                                             gene_info)
                                    if location:
                                        intron_exon = f"{region_type}{region_num}" if region_num else 'N/A'
                                    else:
                                        intron_exon = 'N/A'

                            ref = hgvs_info['ref']
                            alt = hgvs_info['alt']

                        elif hgvs_info['type'] == 'exon':
                            # Exon开头的HGVS
                            if hgvs_info['location_info']:
                                if len(hgvs_info['location_info']) == 2:
                                    # 多个外显子
                                    start_exon, end_exon = hgvs_info['location_info']
                                    exon_nums = list(range(start_exon, end_exon + 1))
                                else:
                                    # 单个外显子
                                    exon_num = hgvs_info['location_info'][0]
                                    exon_nums = [exon_num]

                                location = calculate_exon_location(exon_nums, gene_info)
                                intron_exon = hgvs_info['intron_exon_info']

                            # Exon缺失/重复通常没有具体的REF/ALT
                            ref = ''
                            alt = hgvs_info['variant_type'].upper() if hgvs_info['variant_type'] else ''

                        elif hgvs_info['type'] == 'intron':
                            # Intron开头的HGVS
                            if hgvs_info['location_info']:
                                if len(hgvs_info['location_info']) == 2:
                                    # 多个内含子
                                    start_intron, end_intron = hgvs_info['location_info']
                                    intron_nums = list(range(start_intron, end_intron + 1))
                                else:
                                    # 单个内含子
                                    intron_num = hgvs_info['location_info'][0]
                                    intron_nums = [intron_num]

                                location = calculate_intron_location(intron_nums, gene_info)
                                intron_exon = hgvs_info['intron_exon_info']

                            # Intron缺失/重复通常没有具体的REF/ALT
                            ref = ''
                            alt = hgvs_info['variant_type'].upper() if hgvs_info['variant_type'] else ''

                        else:
                            print(f"警告: 未知的HGVS类型: {hgvs_cdna}")
                            # 使用默认值
                            location = 'N/A'
                            intron_exon = 'N/A'

                        # 创建基础记录
                        merged_records[record_key] = {
                            'Location': location if location else 'N/A',
                            'REF': ref,
                            'ALT': alt,
                            'Gene': gene,
                            'Intron_Exon': intron_exon if intron_exon else 'N/A',
                            'HGVS_cDNA': hgvs_cdna,
                            'HGVS_protein': hgvs_protein
                        }

                # 添加当前标签信息
                merged_records[record_key][label] = label_value

        else:
            print(f"警告: 不支持的列数: {num_columns}")
            continue

    # 将merged_records转换为列表
    final_results = list(merged_records.values())

    # 确保所有记录都有所有标签字段（对于没有某个标签的变异，设为空值）
    for record in final_results:
        for label in all_labels:
            if label not in record:
                record[label] = ''

    # 保存结果为JSON格式
    with open(output_file, 'w') as f:
        json.dump(final_results, f, indent=2, ensure_ascii=False)

    print(f"处理完成! 结果已保存到: {output_file}")
    print(f"处理了 {len(final_results)} 条变异记录")
    print(f"输入数据项: {len(input_data)} 个")
    print(f"发现标签类型: {', '.join(all_labels)}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Process HGVS format variation')
    parser.add_argument('-i', '--input', required=True, help='Input HGVS file')
    parser.add_argument('-g', '--gene', required=True, help='Input gene structure JSON')
    parser.add_argument('-o', '--output', required=True, help='Output HGVS JSON file')

    args = parser.parse_args()
    try:
        process_variation_data(args.input, args.gene, args.output)
    except Exception as e:
        print(f"处理过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
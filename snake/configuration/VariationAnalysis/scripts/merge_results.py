#!/usr/bin/env python3
import json
import argparse


def merge_results(smart_file: str, structure_file: str, variation_file: str, numerical_feature: str, character_feature: str, optional_numerical_feature: str, optional_text_feature: str, output_file: str):
    """
    合并SMART注释和基因结构结果
    """
    with open(smart_file, 'r') as f:
        smart_data = json.load(f)

    with open(variation_file, 'r') as f:
        variation_data = json.load(f)

    with open(structure_file, 'r') as f:
        structure_data = json.load(f)



    # 合并域信息
    if 'domains' in smart_data:
        structure_data['isoform']['domains'] = smart_data['domains']

    # 添加SMART特定信息
    structure_data['smart_analysis'] = {
        'crc_passed': smart_data.get('crc_passed', False),
        'domain_count': smart_data.get('feature_count', 0)
    }
    # region 初始化variation_features
    structure_data['variation_feature'] = {
        'numericalVariationFeatureBasic': 'Number',
        'textVariationFeatureBasic': 'Consequence',
        'optionalNumericalVariationFeature': [],
        'optionalTextVariationFeature': []
    }
    # 判断是否存在基本数值型数据
    if numerical_feature == '@':
        # 若没有基本数值型数据，则初始化基本数值型数据，其feature的标题为，认值为1
        for v in variation_data:
            v['Number'] = 1
    else:
        structure_data['variation_feature']['numericalVariationFeatureBasic'] = numerical_feature

    # 判断是否存在基本文本类型数据
    if character_feature == '@':
        # 若没有字符串类型数据，则初始化文本类型数据，其feature的标题为Consequence，值为basic
       for v in variation_data:
            v['Consequence'] = 'basic'
    else:
        structure_data['variation_feature']['textVariationFeatureBasic'] = character_feature
    # endregion

    if optional_numerical_feature == '@':
        structure_data['variation_feature']['optionalNumericalVariationFeature'] = []
    else:
        structure_data['variation_feature']['optionalNumericalVariationFeature'] = optional_numerical_feature.strip().split('|')

    if optional_text_feature == '@':
        structure_data['variation_feature']['optionalTextVariationFeature'] = []
    else:
        structure_data['variation_feature']['optionalTextVariationFeature'] = optional_text_feature.strip().split('|')

    # 添加变异特征信息
    structure_data['variation'] = variation_data

    with open(output_file, 'w') as f:
        json.dump(structure_data, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description='合并SMART注释和基因结构结果')
    parser.add_argument('-s', '--smart', required=True,
                        help='SMART注释结果JSON文件')
    parser.add_argument('-g', '--gene_structure', required=True,
                        help='基因结构JSON文件')
    parser.add_argument('-v', '--variation_structure', required=True,
                        help='变异结构JSON文件')
    parser.add_argument('-bn', '--basic_numerical_feature', required=True,
                        help='数值类型基本变异特征')
    parser.add_argument('-bc', '--basic_character_feature', required=True,
                        help='字符串类型基本变异特征')
    parser.add_argument('-n', '--optional_numerical_feature', required=True,
                        help='可选数值类型变异特征')
    parser.add_argument('-t', '--optional_text_feature', required=True,
                        help='可选字符串类型变异特征')
    parser.add_argument('-o', '--output', required=True,
                        help='合并后的输出JSON文件')

    args = parser.parse_args()

    try:
        merge_results(args.smart, args.gene_structure, args.variation_structure, args.basic_numerical_feature, args.basic_character_feature, args.optional_numerical_feature, args.optional_text_feature, args.output)
        print(f"Final results merged and saved to: {args.output}")

    except Exception as e:
        print(f"Error merging results: {e}")
        raise


if __name__ == '__main__':
    main()
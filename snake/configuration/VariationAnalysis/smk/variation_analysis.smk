import logging
import os
from django.conf import settings

# 配置参数
configfile: "config.yaml"
# 全局变量
# 1. 任务所在根目录
tasks = config["tasks"]
smart_batch = config["scripts"]["smart_batch"]
smart_parser = config["scripts"]["smart_parser"]
domain_feature_parser = config['scripts']['domain_feature_parser']
integrate_exonerate_gff = config['scripts']['integrate_exonerate_gff']
parse_bed = config["scripts"]["parse_bed"]
parse_gff = config["scripts"]["parse_gff"]
parse_fasta = config["scripts"]["parse_fasta"]
merge_results = config["scripts"]["merge_results"]
process_variation_data = config["scripts"]["process_variation_data"]
# 1. 基因ID
gene_accession = config['gene_feature_id']
# 2. 基本变异特征
basic_numerical = config['basic_numerical']
basic_text = config['basic_text']
optional_numerical_features = config['optional_numerical_features']
optional_text_features = config['optional_text_features']
exonerate_params=config.get("exonerate_params",{
                "protein2genome": "--percent 90",
                "est2genome": "--percent 90"
            })
# 3. 蛋白质功能域
is_domain_feature = config['is_domain_feature']
# 4. 动态获取脚本路径
SMK_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SMK_DIR)
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")
# 5. conda环境名称
conda_env_name = os.environ.get('CONDA_ENV_NAME', 'varview')

# 主规则：分析流程
rule all:
    input:
        expand("{tasks}{task_id}/final_result.json",task_id=config["task_id"], tasks = config["tasks"])

if is_domain_feature:
    # SMART批处理注释
    rule Domain_Feature_Parser:
        input:
            "{tasks}{task_id}/domain.txt"
        output:
            "{tasks}{task_id}/smart_annotation.json"
        params:
            # 将任务目录定义为参数，避免在shell命令中多次拼接字符串
            task_dir="{tasks}{task_id}"
        shell:
            """
            python {domain_feature_parser} -i {input} -o {output}
            """

else:
    # SMART批处理注释
    rule SMART_batch:
        input:
            protein_fasta="{tasks}{task_id}/protein.fasta"
        output:
            smart_raw="{tasks}{task_id}/smart_results.txt",
            smart_json="{tasks}{task_id}/smart_annotation.json"
        params:
            # 将任务目录定义为参数，避免在shell命令中多次拼接字符串
            task_dir="{tasks}{task_id}"
        shell:
            """
            perl {smart_batch} --inputFile {input.protein_fasta} --outputDirectory {params.task_dir} \
                --includePfam --includeSignalP --includeRepeats --includeSchnipsel
            # 找到生成的文件并重命名
            GEN_FILE=$(ls {params.task_dir}/*SMART_results.txt)
            cp $GEN_FILE {output.smart_raw}
            python {smart_parser} -i {output.smart_raw} -o {output.smart_json}
            """



# 根据基因特征类型选择处理路径
feature_type = config["gene_features"]["type"]
if feature_type == "bed" or feature_type == "gff" or feature_type == "accession":
    rule process_gene_features:
        input:
            smart_json="{tasks}{task_id}/smart_annotation.json"
        output:
            gene_structure="{tasks}{task_id}/gene_structure.json"
        params:
            task_dir="{tasks}{task_id}"
        run:
            if feature_type == "bed":
                # BED格式处理
                shell("python {parse_bed} -i {params.task_dir}/gene_features.bed -o {output.gene_structure}")

            elif feature_type == "gff" or feature_type == "accession":
                # GFF/GTF格式处理
                shell("python {parse_gff} -i {params.task_dir}/gene_features.gff -t {gene_accession} -f {feature_type} -o {output.gene_structure}")
else:
    rule process_gene_features_fasta:
        input:
            smart_json="{tasks}{task_id}/smart_annotation.json"
        output:
            gene_structure="{tasks}{task_id}/gene_structure.json"
        conda:
            conda_env_name
        params:
            task_dir="{tasks}{task_id}",
            protein2genome=exonerate_params['protein2genome'],
            est2genome=exonerate_params['est2genome']

        shell:
            """
            # 1. 运行 protein2genome 模型
                exonerate \
                    --model protein2genome \
                    --target {params.task_dir}/genomic.fasta \
                    --query {params.task_dir}/protein.fasta \
                    --showalignment false \
                    --showvulgar false \
                    --showtargetgff true \
                    --ryo ">%ti\\n" \
                    --verbose 0 \
                    {params.protein2genome} \
                    > {params.task_dir}/protein2genome.raw 2>{params.task_dir}/exonerate_protein.log
            # 2. 运行 est2genome 模型
                exonerate \
                    --model est2genome \
                    --target {params.task_dir}/genomic.fasta \
                    --query {params.task_dir}/cdna.fasta \
                    --showalignment false \
                    --showvulgar false \
                    --showtargetgff true \
                    --ryo ">%ti\\n" \
                    --verbose 0 \
                    {params.est2genome} \
                    > {params.task_dir}/est2genome.raw 2>{params.task_dir}/exonerate_cdna.log
            # 3. 整合结果
                python {integrate_exonerate_gff} \
                    {params.task_dir}/protein2genome.raw \
                    {params.task_dir}/est2genome.raw \
                    {gene_accession} \
                    {params.task_dir}/gene_features.gff
            # 4. 使用现有的parse_gff脚本解析
                python {parse_gff} -i {params.task_dir}/gene_features.gff -t {gene_accession} -f {feature_type} -o {output.gene_structure}
            """


# 处理变异特征
rule process_variation_features:
    input:
        variation_input = "{tasks}{task_id}/variation.json",
        gene_structure="{tasks}{task_id}/gene_structure.json"
    output:
        variation_output = "{tasks}{task_id}/variation_feature.json"
    shell:
        """
        python {process_variation_data} -i {input.variation_input} -g {input.gene_structure} -o {output.variation_output}
        """

# 合并最终结果
rule merge_results:
    input:
        smart_json="{tasks}{task_id}/smart_annotation.json",
        gene_structure="{tasks}{task_id}/gene_structure.json",
        variation_structure="{tasks}{task_id}/variation_feature.json"
    output:
        final_result="{tasks}{task_id}/final_result.json"

    params:
        basic_text = basic_text,
        basic_numerical = basic_numerical,
        optional_numerical_features = optional_numerical_features,
        optional_text_features = optional_text_features

    shell:
        """
        python {merge_results} -s {input.smart_json} -g {input.gene_structure} -v {input.variation_structure} -bn {params.basic_numerical} -bc {params.basic_text} -n {params.optional_numerical_features} -t {params.optional_text_features}  -o {output.final_result}
        """

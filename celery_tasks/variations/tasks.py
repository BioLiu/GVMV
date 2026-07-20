import os
import yaml
import json
import logging
from celery_tasks.main import celery_app
from snakemake import snakemake
from django.conf import settings
from django.utils import timezone
from variations.models import CeleryTaskRecord
from VarViewDjango.utils.file import create_workdir, read_json_file
from VarViewDjango.utils.biopython import fetch_transcript_biopython
# Snakemake配置根目录
SNAKEMAKE_CONFIG_ROOT = settings.SNAKEMAKE_CONFIG_ROOT
# NCBI_EMAIL
NCBI_EMAIL = settings.NCBI_EMAIL
# 变异分析任务根目录
VARIATION_ROOT = settings.VARIATION_ROOT
logger = logging.getLogger(__name__)


@celery_app.task(name='variation_analysis')
def variation_analysis(submission_data, task_id):
    """
    分析变异数据的 Celery 任务
    """
    # 根据task_id获取任务记录
    task_record = CeleryTaskRecord.objects.get(task_id=task_id)
    try:
        # 更新任务状态为 STARTED
        task_record.status = 'STARTED'
        task_record.started_at = timezone.now()
        task_record.save()
        logger.info(f"Starting variation analysis for task {task_id}")
        # 在这里实现你的变异分析逻辑
        # 解析 gene_features 和 variation_features
        gene_features = submission_data['gene_features']
        variation_features = submission_data['variation_features']
        domain_features = submission_data['domain_features']
        basic_numerical_feature: str = gene_features['numericalVariationFeatureBasic']
        basic_text_feature: str = gene_features['textVariationFeatureBasic']
        numerical_variation_feature = gene_features['numericalVariationFeature']
        text_variation_feature = gene_features['textVariationFeature']
        if basic_numerical_feature == '':
            basic_numerical_feature = '@'
        if basic_text_feature == '':
            basic_text_feature = '@'
        # 通过计算total_variation_feature与[basic_numerical_feature, text_numerical_feature]的差，获得可选的特征
        optional_numerical_variation_feature_li = list(set(numerical_variation_feature) - set([basic_numerical_feature]))
        if len(optional_numerical_variation_feature_li) == 0:
            optional_numerical_variation_feature = '@'
        else:
            optional_numerical_variation_feature = '\\|'.join(optional_numerical_variation_feature_li)

        optional_text_variation_feature_li = list(set(text_variation_feature) - set([basic_text_feature]))
        if len(optional_text_variation_feature_li) == 0:
            optional_text_variation_feature = '@'
        else:
            optional_text_variation_feature = '\\|'.join(optional_text_variation_feature_li)
        # 根据task_id构建变异分析任务的目录
        workdir = f"{VARIATION_ROOT}/{task_id}"
        create_workdir(workdir)

        # 将variation_features写入JSON文件
        with open(f"{workdir}/variation.json", 'w') as f:
            json.dump(variation_features, f, indent=2)
        # 获取基因的feature ID
        variation_feature_item_li = variation_features[0]['content'].split('\n')[0].split('\t')
        # 当variation的一行只有4列时，第一列为gene id
        if len(variation_feature_item_li) == 4:
            gene_feature_id = variation_feature_item_li[0]
        else:
            gene_feature_id = variation_feature_item_li[3]
        # region 根据gene_feature['type']类型，将结果写入文件
        # 写入输入文件
        if gene_features['type'] == 'bed':
            with open(f"{workdir}/gene_features.bed", 'w') as f:
                f.write(gene_features.get('geneFeatureBed', ''))

        elif gene_features['type'] == 'gff':
            with open(f"{workdir}/gene_features.gff", 'w') as f:
                f.write(gene_features.get('geneFeatureGFF', ''))

        elif gene_features['type'] == 'fasta':
            with open(f"{workdir}/genomic.fasta", 'w') as f:
                f.write(gene_features.get('genomic', ''))
            with open(f"{workdir}/cdna.fasta", 'w') as f:
                f.write(gene_features.get('cDNA', ''))

        # 若为transcript, 则调用BioPython，从NCBI提取转录本的GFF和蛋白质序列
        if gene_features['type'] == 'accession':
            transcript_id = gene_features.get('accession', '')
            try:
                fetch_transcript_biopython(accession=transcript_id, email=NCBI_EMAIL, workdir=workdir)
            except Exception as e:
                logger.error(f"Failed to fetch transcript for task {task_id}: {str(e)}")
                # 更新任务状态为 FAILURE
                task_record.status = 'FAILURE'
                task_record.error_message = (f"Failed to fetch transcript for task {task_id}. Please verify the "
                                             f"transcript entry on NCBI. If the transcript is not available, "
                                             f"you may create the job using pre-prepared gene feature files (GFF/BED) "
                                             f"or gene sequences.")
                task_record.completed_at = timezone.now()
                task_record.save()
                raise e
        else:
            # 写入蛋白质序列
            with open(f"{workdir}/protein.fasta", 'w') as f:
                f.write(gene_features.get('protein', ''))
        # 用户是否递交Domain Features
        is_domain_feature = False
        if len(domain_features.strip()) > 2:
            is_domain_feature = True
            # 写入蛋白质功能域
            with open(f"{workdir}/domain.txt", 'w') as f:
                f.write(domain_features)
        # endregion
        # region Snakemake任务
        # 创建配置文件
        # Snakemake任务流相关处理脚本
        snakemake_file_variation_analysis_scripts = os.path.join(SNAKEMAKE_CONFIG_ROOT, 'VariationAnalysis', 'scripts')
        config = {
            'task_id': task_id,
            'gene_features': gene_features,
            'basic_numerical': basic_numerical_feature,
            'basic_text': basic_text_feature,
            'optional_numerical_features': optional_numerical_variation_feature,
            'optional_text_features': optional_text_variation_feature,
            'gene_feature_id': gene_feature_id,
            'is_domain_feature': is_domain_feature,
            'tasks': VARIATION_ROOT,
            'scripts': {
                'smart_batch': f"{snakemake_file_variation_analysis_scripts}/SMART_batch.pl",
                'smart_parser': f"{snakemake_file_variation_analysis_scripts}/smart_parser.py",
                'domain_feature_parser': f"{snakemake_file_variation_analysis_scripts}/domain_feature_parser.py",
                'integrate_exonerate_gff': f"{snakemake_file_variation_analysis_scripts}/integrate_exonerate_gff.py",
                'parse_bed': f"{snakemake_file_variation_analysis_scripts}/parse_bed.py",
                'parse_gff': f"{snakemake_file_variation_analysis_scripts}/parse_gff.py",
                'parse_fasta': f"{snakemake_file_variation_analysis_scripts}/parse_fasta.py",
                'merge_results': f"{snakemake_file_variation_analysis_scripts}/merge_results.py",
                'process_variation_data': f"{snakemake_file_variation_analysis_scripts}/process_variation_data.py"
            }
        }

        with open(f'{workdir}/config.yaml', 'w') as f:
            yaml.dump(config, f)
        # 启动Snakemake任务
        snakemake_file_variation_analysis = os.path.join(SNAKEMAKE_CONFIG_ROOT, 'VariationAnalysis/smk/variation_analysis.smk')
        conda_prefix = os.environ.get('CONDA_PREFIX', '/opt/conda/envs')
        try:
            success = snakemake(
                snakefile=snakemake_file_variation_analysis,
                config=config,
                workdir=workdir,
                quiet=False,
                use_conda=True,
                conda_prefix=conda_prefix
            )
            if not success:
                raise RuntimeError("Snakemake execution returned failure status")

            print(f"Analysis completed successfully. Results in: {workdir}/final_result.json")
            task_record.status = 'SUCCESS'
            final_result_file = f"{VARIATION_ROOT}{task_id}/final_result.json"
            task_record.task_output = read_json_file(final_result_file)
            task_record.completed_at = timezone.now()
            task_record.save()
            logger.info(f"Variation analysis completed for task {task_id}")

        except Exception as e:
            logger.error(f"Variation analysis failed for task {task_id}: {str(e)}")
            task_record.status = 'FAILURE'
            task_record.error_message = f"Failed to combine features for task {task_id}. Please verify the gene and variant features, then retry later."
            task_record.completed_at = timezone.now()
            task_record.save()
            raise e

    except Exception as e:
        logger.error(f"Variation analysis failed for task {task_id}: {str(e)}")
        # 更新任务状态为 FAILURE
        task_record.status = 'FAILURE'
        task_record.error_message = (f"Failed to combine features for task {task_id}. Please verify the gene and "
                                     f"variant features, then retry later.")
        task_record.completed_at = timezone.now()
        task_record.save()
        raise e
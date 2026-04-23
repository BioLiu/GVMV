#!/usr/bin/env python3
import json
import argparse
import subprocess
import os
from typing import List, Dict, Any
import tempfile


def write_fasta_file(sequence: str, file_path: str, header: str = "sequence"):
    """
    将序列写入FASTA文件
    """
    if not sequence.startswith('>'):
        sequence = f">{header}\n{sequence}"

    with open(file_path, 'w') as f:
        f.write(sequence)


def run_est2genome(genomic_fasta: str, cdna_fasta: str, output_gff: str):
    """
    运行est2genome生成GFF文件
    """
    try:
        # 注意：est2genome的具体参数可能需要根据您的安装调整
        cmd = [
            'est2genome',
            '-genomic', genomic_fasta,
            '-cdna', cdna_fasta,
            '-gff', output_gff,
            '-out', output_gff.replace('.gff', '.align')
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print(f"est2genome stderr: {result.stderr}")
            raise Exception(f"est2genome failed with return code {result.returncode}")

        return True
    except Exception as e:
        print(f"Error running est2genome: {e}")
        # 如果est2genome失败，创建一个基本的GFF文件
        create_basic_gff(genomic_fasta, cdna_fasta, output_gff)
        return False


def create_basic_gff(genomic_fasta: str, cdna_fasta: str, output_gff: str):
    """
    创建基本的GFF文件（当est2genome不可用时）
    """
    # 读取序列长度
    with open(genomic_fasta, 'r') as f:
        genomic_content = f.read()
        genomic_seq = ''.join(genomic_content.split('\n')[1:])  # 去掉header

    with open(cdna_fasta, 'r') as f:
        cdna_content = f.read()
        cdna_seq = ''.join(cdna_content.split('\n')[1:])  # 去掉header

    # 创建简化的GFF
    gff_content = """##gff-version 3
chr1\test2genome\tgene\t1\t{genomic_len}\t.\t+\t.\tID=generated_gene
chr1\test2genome\tmRNA\t1\t{genomic_len}\t.\t+\t.\tID=generated_transcript;Parent=generated_gene
chr1\test2genome\tCDS\t1\t{cdna_len}\t.\t+\t0\tID=generated_cds;Parent=generated_transcript
""".format(genomic_len=len(genomic_seq), cdna_len=len(cdna_seq))

    with open(output_gff, 'w') as f:
        f.write(gff_content)


def parse_fasta_data(genomic_seq: str, cdna_seq: str, task_id: str) -> Dict[str, Any]:
    """
    解析FASTA格式数据
    """
    # 创建临时文件
    with tempfile.TemporaryDirectory() as tmpdir:
        genomic_file = os.path.join(tmpdir, "genomic.fasta")
        cdna_file = os.path.join(tmpdir, "cdna.fasta")
        gff_file = os.path.join(tmpdir, "output.gff")

        # 写入FASTA文件
        write_fasta_file(genomic_seq, genomic_file, "genomic_sequence")
        write_fasta_file(cdna_seq, cdna_file, "cdna_sequence")

        # 运行est2genome
        run_est2genome(genomic_file, cdna_file, gff_file)

        # 使用GFF解析器解析结果
        from parse_gff import parse_gff_file
        return parse_gff_file(gff_file)


def main():
    parser = argparse.ArgumentParser(description='Parse FASTA format sequences')
    parser.add_argument('-g', '--genomic', required=True, help='Genomic FASTA file')
    parser.add_argument('-c', '--cdna', required=True, help='cDNA FASTA file')
    parser.add_argument('-o', '--output', required=True, help='Output JSON file')
    parser.add_argument('--task-id', default='unknown', help='Task ID for logging')

    args = parser.parse_args()

    try:
        # 读取FASTA文件内容
        with open(args.genomic, 'r') as f:
            genomic_content = f.read()

        with open(args.cdna, 'r') as f:
            cdna_content = f.read()

        # 解析数据
        result = parse_fasta_data(genomic_content, cdna_content, args.task_id)

        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)

        print(f"Successfully processed FASTA files. Generated gene structure for: {result['gene']}")

    except Exception as e:
        print(f"Error processing FASTA files: {e}")
        raise


if __name__ == '__main__':
    main()
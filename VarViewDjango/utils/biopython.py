from Bio import Entrez, SeqIO
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord


# 根据转录本，提取GFF及蛋白质序列信息
def fetch_transcript_biopython(accession, workdir, email="example@example.com"):
    """
    使用BioPython的Entrez模块获取GFF
    """
    Entrez.email = email

    try:
        # 搜索基因的GFF格式文件
        handle = Entrez.efetch(db="nucleotide", id=accession, rettype="gff3", retmode="text")
        gff_content = handle.read()
        handle.close()

        with open(f"{workdir}/gene_features.gff", "w") as f:
            f.write(gff_content)
        try:
            # 获取GenBank格式数据
            print(f"正在从NCBI获取 {accession} 的GenBank记录...")
            handle = Entrez.efetch(db="nucleotide", id=accession,
                                   rettype="gb", retmode="text")

            # 解析GenBank记录
            record = SeqIO.read(handle, "genbank")
            handle.close()

            print(f"获取成功: {record.description}")
            print(f"序列长度: {len(record)} bp")

            # 提取蛋白质序列
            protein_records = []

            for feature in record.features:
                if feature.type == "CDS":  # 编码序列
                    if "translation" in feature.qualifiers:
                        protein_seq = feature.qualifiers["translation"][0]
                        protein_id = None

                        # 获取蛋白质ID
                        if "protein_id" in feature.qualifiers:
                            protein_id = feature.qualifiers["protein_id"][0]
                        elif "gene" in feature.qualifiers:
                            protein_id = feature.qualifiers["gene"][0] + "_protein"
                        else:
                            protein_id = f"{accession}_protein_{len(protein_records) + 1}"

                        # 获取蛋白质名称
                        protein_name = protein_id
                        if "product" in feature.qualifiers:
                            protein_name = feature.qualifiers["product"][0]

                        # 创建蛋白质序列记录
                        protein_record = SeqRecord(
                            Seq(protein_seq),
                            id=protein_id,
                            name=protein_name,
                            description=f"{record.description} | {protein_name}"
                        )

                        protein_records.append(protein_record)
                        print(f"  ✓ 找到蛋白质: {protein_id} ({len(protein_seq)} aa)")

            if protein_records:
                # 保存为FASTA文件
                fasta_filename = f"{workdir}/protein.fasta"
                SeqIO.write(protein_records, fasta_filename, "fasta")
            else:
                print("未找到蛋白质序列")
                return None

        except Exception as e:
            print(f"错误: {e}")
            return None
    except Exception as e:
        print(f"获取失败: {e}")
        return None
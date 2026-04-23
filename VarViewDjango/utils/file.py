# 文件相关的函数
import os
import json


# 检验文件/路径是否存在
def check_file(p):
    """
    输入路径，判断是否存在
    :param p: 文件路径
    :return: Boolean（TRUE｜FALSE）
    """
    return os.path.exists(p)


# 创建项目目录
def create_workdir(workdir):
    os.makedirs(workdir,exist_ok=True)
    return workdir


def read_json_file(file_path):
    """
    读取指定路径的JSON文件并解析为Python对象[2,4](@ref)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:  # 注意指定编码
            data = json.load(file)  # 使用json.load直接解析文件对象[2,5](@ref)
        return data
    except FileNotFoundError:
        print(f"错误：文件 {file_path} 未找到。")
        return None
    except json.JSONDecodeError as e:
        print(f"解析JSON文件时出错：{e}")
        return None
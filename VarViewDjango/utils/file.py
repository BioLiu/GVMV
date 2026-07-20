# 文件相关的函数
import os
import json
import shutil
import stat
import subprocess
import sys
import time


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
    os.makedirs(workdir, exist_ok=True)
    return workdir


def delete_directory(
    path: str,
    ignore_errors: bool = False,
    retries: int = 3,
    delay: float = 1.0,
) -> bool:
    if not os.path.exists(path):
        # 目录不存在视为已删除
        return True

    # 首先尝试使用 shutil.rmtree，并处理只读文件
    def _rmtree_with_permission_handling():
        def _onerror(func, path, exc_info):
            # 如果错误是因为权限不足，尝试赋予写权限并重试
            if not os.access(path, os.W_OK):
                try:
                    os.chmod(path, stat.S_IWUSR | stat.S_IREAD)
                    func(path)
                except Exception as e:
                    # 若仍失败，交由上层处理
                    raise e
            else:
                raise exc_info[1]

        shutil.rmtree(path, onerror=_onerror)

    # 如果 shutil 失败，使用系统命令强制删除
    def _force_delete_with_system_command():
        if sys.platform.startswith('win'):
            # Windows
            cmd = ['cmd', '/c', 'rd', '/s', '/q', path]
        else:
            # Linux / macOS / Unix
            cmd = ['rm', '-rf', path]
        # 使用 subprocess 执行，忽略输出
        subprocess.run(cmd, check=True, capture_output=True)

    # 主删除逻辑，带重试
    for attempt in range(1, retries + 1):
        try:
            # 第一步：尝试 Python 原生删除
            _rmtree_with_permission_handling()
            # 检查是否真的删除成功
            if not os.path.exists(path):
                return True
            else:
                # 理论上不应发生，但以防万一
                raise RuntimeError(f"目录 {path} 在删除后依然存在")
        except Exception as e:
            # 原生删除失败，尝试系统命令
            try:
                _force_delete_with_system_command()
                if not os.path.exists(path):
                    return True
                else:
                    raise RuntimeError(f"系统命令删除后目录依然存在: {path}")
            except Exception as cmd_e:
                # 若失败且还有重试机会，等待后继续
                if attempt < retries:
                    time.sleep(delay)
                    continue
                else:
                    # 所有重试均失败
                    if ignore_errors:
                        return False
                    else:
                        # 抛出包含详细信息的异常
                        raise RuntimeError(
                            f"无法删除目录 {path}，尝试了 {retries} 次。"
                            f"最后一次错误: shutil: {e}, system: {cmd_e}"
                        ) from cmd_e
    # 如果循环结束未返回，说明所有重试失败（理论上不会到这里）
    if ignore_errors:
        return False
    raise RuntimeError(f"无法删除目录 {path}，重试次数已用完")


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
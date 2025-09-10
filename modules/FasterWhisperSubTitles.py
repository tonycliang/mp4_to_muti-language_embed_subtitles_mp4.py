#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""语音识别处理模块（后置语言识别版）
1. 同时输出SRT和JSON格式
2. 完成后从JSON文件中提取语言信息
3. 根据语言信息重命名SRT文件
4. 删除临时JSON文件
"""

"""================= 引入模块区 ================="""
import os
import sys
import subprocess
import json
import shutil
# import configparser

"""================= 全局变量 ================="""
# 语言映射表
LANGUAGE_MAP = {
    "ja": "日语", "en": "英语", "zh": "中文",
    "zh-cmn": "普通话", "zh-yue": "粤语", "th": "泰语",
    "ko": "韩语", "id": "印尼语", "ms": "马来语",
    "vi": "越南语", "tl": "他加禄语", "hi": "印地语",
    "ta": "泰米尔语", "fr": "法语", "es": "西班牙语",
    "my": "缅甸语", "km": "高棉语", "lo": "老挝语",
    "mul": "多语言", "und": "未知"
}

"""================= 核心功能函数 ================"""


def build_whisper_command(whisper_exe, whisper_model, input_file, whisper_lang, use_vad, use_enhance):
    """构建执行命令"""
    # 处理输入文件路径（添加引号）
    input_path = os.path.abspath(input_file)
    if ' ' in input_path and not input_path.startswith('"'):
        input_path = f'"{input_path}"'

    # 移除模型名称中的 "faster-whisper-" 前缀
    if whisper_model.startswith("faster-whisper-"):
        short_model = whisper_model[len("faster-whisper-"):]
    else:
        short_model = whisper_model

    # 构建命令
    command = [
        whisper_exe,
        input_path,  # 输入文件路径（已处理引号）
        "--model", short_model,  # 使用简写模型名
        "-f", "json", "srt",  # 同时输出JSON和SRT格式
        "-o", "source"  # 使用 -o source 参数确保输出在视频旁边
    ]

    # 增加语言选项
    if not whisper_lang in ("AUTO", "auto", None, ""):
        print(f"人工指定的语言标签：{whisper_lang}")
        command.extend(["--language", whisper_lang])
    else:
        print(f"按前30秒语音自动识别语言")

    # VAD过滤器：默认开启，只有用户选择关闭时才添加参数
    if not use_vad:
        command.extend(["--vad_filter", "false"])

    # 语音增强：默认关闭，只有用户选择开启时才添加参数
    if use_enhance:
        command.append("--ff_lowhighpass")
        command.extend(["--ff_silence_suppress", "-50", "5"])

    return command


def execute_whisper_command(command):
    """执行命令并返回退出码"""
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        # 实时输出
        for line in process.stdout:
            print(line, end='')

        process.wait()
        return process.returncode
    except Exception as e:
        print(f"命令执行错误: {str(e)}")
        return 1


def extract_language_from_json(json_file):
    """从JSON文件中提取语言信息"""
    if not os.path.isfile(json_file):
        print(f"警告: JSON文件不存在 - {json_file}")
        return "None"

    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 查找语言字段
        if 'language' in data:
            return data['language']

        # 兼容不同结构
        if 'segments' in data and data['segments']:
            first_segment = data['segments'][0]
            if 'language' in first_segment:
                return first_segment['language']

        print("警告: JSON文件中未找到语言字段")
        return "None"
    except Exception as e:
        print(f"解析JSON文件错误: {str(e)}")
        return "None"


def rename_srt_with_language(srt_file, lang_code, language_map):
    """根据语言代码重命名SRT文件（同名覆盖）"""
    if not os.path.isfile(srt_file):
        return srt_file

    base_name, ext = os.path.splitext(srt_file)

    # 创建新文件名
    new_name = f"{base_name}.{lang_code}{ext}"

    # 如果目标文件已存在，删除它
    if os.path.exists(new_name):
        os.remove(new_name)
        # print(f"已删除同名文件: {new_name}")

    # 重命名文件
    shutil.move(srt_file, new_name)
    return new_name


def locate_whisper_executable():
    """定位faster-whisper-xxl.exe"""
    # 方法1: 通过系统路径查找
    if sys.platform == 'win32':
        try:
            result = subprocess.run(
                ['where', 'faster-whisper-xxl.exe'],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.splitlines()[0].strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    # 方法2: 用户手动输入
    while True:
        user_path = input("请输入faster-whisper-xxl.exe完整路径: ").strip()
        if os.path.isfile(user_path):
            return os.path.abspath(user_path)
        print("错误: 文件不存在，请重新输入")


def list_available_models(model_dir):
    """列出可用模型"""
    if not os.path.isdir(model_dir):
        return []

    # 获取所有有效的模型目录
    return [d for d in os.listdir(model_dir)
            if os.path.isdir(os.path.join(model_dir, d))]


def post_process_results(video_file, language_map):
    """后置处理：语言识别、文件重命名和清理"""
    # 1. 获取基础文件名
    base_name = os.path.splitext(video_file)[0]
    json_output = f"{base_name}.json"
    srt_output = f"{base_name}.srt"

    # 2. 从JSON文件中提取语言信息
    detected_lang = extract_language_from_json(json_output)
    print(f"\n检测到语言代码: {detected_lang}")

    # 3. 获取语言名称（用于显示）
    lang_name = language_map.get(detected_lang, "未知")
    print(f"语言名称: {lang_name}")

    # 4. 重命名SRT文件（使用语言代码）
    final_srt = rename_srt_with_language(srt_output, detected_lang, language_map)
    # print(f"字幕文件重命名为: {final_srt}")

    # 5. 删除临时JSON文件
    if os.path.exists(json_output):
        os.remove(json_output)
        print(f"已删除临时文件")

    return final_srt


"""================= 主程序入口 ================="""


def main():
    """主用户交互界面"""
    print("=" * 50)
    print("faster-whisper 语音识别工具 (后置语言识别版)")

    # 1. 获取视频文件路径
    video_file = input("\n请输入视频文件路径: ").strip('"')
    if not os.path.isfile(video_file):
        print(f"错误: 文件不存在 - {video_file}")
        return 1

    # 2. 查找faster-whisper-xxl.exe
    whisper_exe = locate_whisper_executable()
    if not whisper_exe:
        print("错误: 无法找到 faster-whisper-xxl.exe")
        return 1

    # 3. 获取模型列表并选择
    model_dir = os.path.join(os.path.dirname(whisper_exe), "_models")
    whisper_models = list_available_models(model_dir)

    if not whisper_models:
        print(f"错误: 模型目录中无可用模型 - {model_dir}")
        return 1

    print("\n可用模型列表:")
    for i, model in enumerate(whisper_models, 1):
        print(f"{i}. {model}")

    # 4. 模型选择（带验证）
    selected_model = None
    while selected_model is None:
        model_choice = input(f"\n选择模型 (1-{len(whisper_models)}): ")
        try:
            selected_idx = int(model_choice) - 1
            if 0 <= selected_idx < len(whisper_models):
                selected_model = whisper_models[selected_idx]
            else:
                print(f"错误: 请输入1-{len(whisper_models)}之间的数字")
        except ValueError:
            print("错误: 请输入有效的数字")

    # 5. 获取处理选项
    use_vad = input("\n启用VAD过滤器? [Y/n]: ").strip().lower() in ('', 'y')
    use_enhance = input("启用语音增强? [y/N]: ").strip().lower() in ('y', 'yes')

    # 6. 构建并执行命令
    command = build_whisper_command(
        whisper_exe=whisper_exe,
        whisper_model=selected_model,
        input_file=video_file,
        use_vad=use_vad,
        use_enhance=use_enhance
    )

    print(f"\n执行命令: {' '.join(command)}")
    exit_code = execute_whisper_command(command)

    if exit_code != 0:
        print(f"\n错误: 处理带错误 (错误码 {exit_code})")
        # return 1                                      # 允许程序带错误完成

    # 7. 后置处理
    final_srt = post_process_results(video_file, LANGUAGE_MAP)

    print(f"\n处理完成! 字幕文件保存为: {final_srt}")
    return 0

# ==========================用于导入的模块==============================
def process_video_with_faster_whisper(whisper_exe, video_file, whisper_model,
                                      language_map_main, lang="AUTO",
                                      use_vad=True, use_enhance=False, ):
    """
    使用faster-whisper处理视频文件，生成字幕并返回处理后的字幕文件路径和语言代码

    参数:
        whisper_exe (str): faster-whisper-xxl.exe的完整路径
        video_file (str): 视频文件的完整路径
        whisper_model (str): 选择的模型名称
        use_vad (bool): 是否使用VAD过滤器
        use_enhance (bool): 是否使用语音增强

    返回:
        tuple: (字幕文件路径, 语言代码) 例如: ("D:/videos/sample.zh.srt", "zh")
    """
    # 判断手动语言
    if lang == "AUTO":
        whisper_lang = "AUTO"
    else:
        if lang in language_map_main:
            whisper_lang = language_map_main.get(lang)[0]
            print(f"人工指定的识别语言：{lang}")
        else:
            whisper_lang = "AUTO"

    # 构建命令
    command = build_whisper_command(
        whisper_exe=whisper_exe,
        whisper_model=whisper_model,
        input_file=video_file,
        whisper_lang=whisper_lang,
        use_vad=use_vad,
        use_enhance=use_enhance
    )
    # print(f"执行命令: {' '.join(command)}")

    # 执行命令
    exit_code = execute_whisper_command(command)
    if exit_code != 0:
        print(f"语音识别带错误，错误码: {exit_code}")
        # raise RuntimeError(f"语音识别失败，退出码: {exit_code}")

    LANGUAGE_MAP = {value[0]: key for key, value in language_map_main.items()}

    # 后置处理
    final_srt = post_process_results(video_file, LANGUAGE_MAP)

    # 从最终字幕文件名中提取语言代码
    base_name = os.path.splitext(video_file)[0]
    srt_file = f"{base_name}.srt"

    # 解析语言代码
    lang_code = None
    if os.path.exists(final_srt):
        filename = os.path.basename(final_srt)
        parts = filename.split(".")
        if len(parts) > 2:
            lang_code = parts[-2]  # 假设格式为 视频名.语言代码.srt

    return final_srt, lang_code

"""================= 实际执行起点 ================"""
if __name__ == "__main__":
    sys.exit(main())
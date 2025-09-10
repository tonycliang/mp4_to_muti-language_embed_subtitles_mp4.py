import os
# import sys
import subprocess
# import logging
# from datetime import datetime

def embed_subtitles(ffmpeg_dir, video_path, ollama_srt, whisper_srt, language_name):
    """合并字幕到视频文件"""
    # 创建输出目录
    output_dir = os.path.join(os.path.dirname(video_path), "OUTPUT")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        print(f"创建输出目录: {output_dir}")
    else:
        print(f"输出目录为: {output_dir}")

    # 输出文件名（保持原文件名）
    output_file = os.path.join(output_dir, os.path.basename(video_path))

    # 构建基础命令
    cmd = [
        ffmpeg_dir, '-y',
        '-i', video_path,
    ]

    # 添加双语字幕输入（如果存在）
    if ollama_srt:
        cmd.extend(['-i', ollama_srt])

    # 添加原始语言字幕输入
    cmd.extend(['-i', whisper_srt])

    # 映射流
    cmd.extend([
        '-map', '0:v',
        '-map', '0:a?',
        '-map', '0:s?',
        '-map', '0:t?',
        '-map', '0:d?',
    ])

    # 添加字幕流映射
    if ollama_srt:
        cmd.extend(['-map', '1', '-map', '2'])
        # 添加字幕元数据
        cmd.extend([
            '-metadata:s:s:0', 'language=mul',
            '-disposition:s:0', 'default',
            '-metadata:s:s:1', f'language={language_name}',
        ])
    else:
        # cmd.extend(['-map', '2'])
        cmd.extend(['-map', '1'])
        # 添加单字幕元数据
        cmd.extend([
            '-metadata:s:s:0', f'language={language_name}',
            '-disposition:s:0', 'default',
        ])

    # 添加编解码和其他参数
    cmd.extend([
        '-c:v', 'copy',
        '-c:a', 'copy',
        '-c:s', 'mov_text',
        '-ignore_unknown',
        output_file
    ])

    # 执行命令
    try:
        print("开始合并字幕...")
        #print("执行命令:", ' '.join(cmd))  # 调试用
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode == 0:
            print("合并成功！输出文件为：")
            print(output_file)
            return True, output_file
        else:
            print(f"合并失败，FFmpeg返回码: {result.returncode}")
            print(f"FFmpeg错误输出:\n{result.stderr}")
            return False, None
    except Exception as e:
        print(f"执行FFmpeg命令时发生异常: {str(e)}")
        return False, None

def main():
    """主函数"""


if __name__ == "__main__":
    main()

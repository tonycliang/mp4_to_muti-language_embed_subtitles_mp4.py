import os


def generate_output_filename(input_file, output_lang, language_map):
    """
    根据输入文件和输出语言生成输出文件名

    参数:
        input_file (str): 输入文件路径
        output_lang (str): 输出语言名称
        language_map (dict): 语言映射字典

    返回:
        str: 输出文件路径
    """
    # 分离目录和文件名
    dir_path, file_name = os.path.split(input_file)

    # 分离文件名和扩展名
    base_name, ext = os.path.splitext(file_name)

    # 分离主文件名和可能的语言标签
    main_name, _ = os.path.splitext(base_name)

    # 获取输出语言的第一个标签
    lang_tags = language_map.get(output_lang, ["mul"])
    output_tag = lang_tags[0] if lang_tags else "mul"

    # 构建新文件名：主文件名 + .输出标签 + 扩展名
    new_file_name = f"{main_name}.{output_tag}{ext}"

    # 组合完整路径
    return os.path.join(dir_path, new_file_name)


def parse_srt(file_path):
    """
    解析SRT文件，返回字幕块列表

    参数:
        file_path (str): SRT文件路径

    返回:
        list: 字幕块列表，每个块是包含索引、时间码和内容的字典
    """
    subtitles = []
    current_block = {"index": "", "timecode": "", "content": []}

    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()

                if not line:
                    # 空行表示一个块结束
                    if current_block["index"]:
                        subtitles.append(current_block)
                        current_block = {"index": "", "timecode": "", "content": []}
                    continue

                if not current_block["index"]:
                    current_block["index"] = line
                elif not current_block["timecode"]:
                    current_block["timecode"] = line
                else:
                    current_block["content"].append(line)

        # 添加最后一个块
        if current_block["index"]:
            subtitles.append(current_block)

    except Exception as e:
        raise RuntimeError(f"解析SRT文件失败: {str(e)}") from e

    return subtitles


def write_bilingual_srt(output_file, subtitles, translations):
    """
    生成双语SRT文件

    参数:
        output_file (str): 输出文件路径
        subtitles (list): 原始字幕块列表
        translations (list): 翻译文本列表
    """
    try:
        with open(output_file, 'w', encoding='utf-8') as fout:
            for i, block in enumerate(subtitles):
                # 写入序号
                fout.write(f"{block['index']}\n")

                # 写入时间码
                fout.write(f"{block['timecode']}\n")

                # 原始字幕内容
                original_text = "\n".join(block['content'])
                fout.write(f"{original_text}\n")

                # 翻译字幕
                if i < len(translations):
                    fout.write(f"{translations[i]}\n\n")
                else:
                    fout.write("\n\n")

    except Exception as e:
        raise RuntimeError(f"写入双语SRT失败: {str(e)}") from e
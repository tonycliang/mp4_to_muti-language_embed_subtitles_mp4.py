import time
import logging
from .ollama_utils import translate_text
from .srt_utils import parse_srt


def translate_subtitles(
        input_file,
        output_file,
        lang,
        model_name,
        host,
        config,
        progress_callback=None):
    """翻译字幕文件并生成双语字幕"""
    try:
        subtitles = parse_srt(input_file)
        total_blocks = len(subtitles)

        with open(output_file, 'w', encoding='utf-8') as fout:
            for i, block in enumerate(subtitles):
                # 写入原始字幕
                fout.write(f"{block['index']}\n{block['timecode']}\n")
                original_text = "\n".join(block['content'])
                fout.write(f"{original_text}\n")

                # 翻译并写入
                translated_text = translate_text(
                    original_text, lang, model_name, host,
                    max_try=config.get('MAX_TRY', 3),
                    max_timeout=config.get('MAX_TIMEOUT', 10)
                )
                fout.write(f"{translated_text}\n\n")

                # 更新进度
                if progress_callback:
                    progress_callback(i + 1, total_blocks)

                # 添加延迟避免API过载
                time.sleep(0.1)

        return True
    except Exception as e:
        logging.error(f"字幕翻译失败: {str(e)}")
        return False
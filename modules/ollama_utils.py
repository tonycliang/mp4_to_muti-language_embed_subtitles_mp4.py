import ollama
import time
import logging
from wcwidth import wcswidth
import shutil
import os
import shutil


def list_ollama_models(host):
    """使用Ollama Python库列出模型名称"""
    try:
        client = ollama.Client(host=host)
        model_list_response = client.list()
        model_names = [model_info.get("model") for model_info in model_list_response.get("models", [])]
        return [name for name in model_names if name]  # 过滤掉空值
    except Exception as e:
        logging.error(f"获取模型列表失败: {str(e)}")
        return []


def translate_text(text, source_lang, model_name, host, max_try=3, max_timeout=10):
    """使用Ollama API翻译文本"""
    attempts = 0
    while attempts < max_try:
        attempts += 1
        try:
            prompt = f"请将以下{source_lang}翻译成中文(Zh-hans-cmn)输出，保留标点符号，不修改内容，仅输出结果：{text}"
            client = ollama.Client(host=host, timeout=max_timeout)
            response = client.generate(model=model_name, prompt=prompt)
            translated = response.get('response', '').strip()
            print(fmt_width("原文---->：" + f"{text}",79))
            print(fmt_width("---->译文：" + f"{translated}",79))

            if not translated:
                logging.warning(f"翻译结果为空 (尝试 {attempts}/{max_try})")
                continue

            return translated
        except Exception as e:
            logging.warning(f"翻译失败 (尝试 {attempts}/{max_try}): {str(e)}")
            time.sleep(1)

    logging.error(f"翻译失败，超过最大重试次数 ({max_try})")
    return "error"


def fmt_width(text, max_width):
    """根据字符宽度格式化文本"""
    result = []
    current_width = 0

    for char in text:
        char_width = wcswidth(char)
        if char_width < 1: char_width = 1
        if char_width == 1: char_width = 0.85

        if current_width + char_width > max_width:
            result.append('…')
            break
        result.append(char)
        current_width += char_width

    return ''.join(result)
import configparser
import os
import logging
# import ast


def load_ollama_config(config_path='ollamaConfig.ini'):
    """加载Ollama主配置文件"""
    config = configparser.ConfigParser()
    if not os.path.exists(config_path):
        logging.error(f"配置文件不存在: {config_path}")
        return {}

    try:
        # 使用UTF-8编码打开配置文件
        with open(config_path, 'r', encoding='utf-8') as f:
            config.read_file(f)

        # 获取配置
        need_log = config.getboolean('General', 'need_log', fallback=True)
        debug_mode = config.getboolean('General', 'debug_mode', fallback=False)
        max_try = config.getint('General', 'max_try', fallback=3)
        max_timeout = config.getint('General', 'max_timeout', fallback=10)
        save_subs = config.getboolean('General', 'save_subs', fallback=False)

        # 获取默认模型列表
        default_models_str = config.get('Models', 'default_models', fallback='')
        default_models = [m.strip() for m in default_models_str.split(',') if m.strip()]

        # 获取最佳模型映射
        best_model_in_lang = {}
        if 'BestModels' in config:
            for lang in config['BestModels']:
                best_model_in_lang[lang] = config['BestModels'][lang]

        return {
            'NEED_LOG': need_log,
            'DEBUG_MODE': debug_mode,
            'DEFAULT_OLLAMA_MODELS': default_models,
            'BEST_MODEL_IN_LANG': best_model_in_lang,
            'MAX_TRY': max_try,
            'MAX_TIMEOUT': max_timeout,
            'SAVE_SUBS': save_subs
        }
    except Exception as e:
        logging.error(f"配置文件加载失败: {str(e)}")
        return {}


def load_language_config(config_path='Languages.ini'):
    """加载语言映射配置文件"""
    config = configparser.ConfigParser()
    if not os.path.exists(config_path):
        logging.error(f"语言配置文件不存在: {config_path}")
        return {}, {}

    try:
        # 使用UTF-8编码打开配置文件
        with open(config_path, 'r', encoding='utf-8') as f:
            config.read_file(f)

        language_map = {}
        tag_to_language = {}

        # 遍历Languages部分
        for lang in config['Languages']:
            tags = [t.strip() for t in config.get('Languages', lang).split(',') if t.strip()]
            language_map[lang] = tags
            for tag in tags:
                tag_to_language[tag] = lang

        return language_map, tag_to_language
    except Exception as e:
        logging.error(f"语言配置文件加载失败: {str(e)}")
        return {}, {}
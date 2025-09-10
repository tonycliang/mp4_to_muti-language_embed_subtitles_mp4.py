#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Faster-Whisper 语音识别工具主界面"""

import os
import sys
import threading
import time
# import datetime # 临时调试
import PySimpleGUI as sg
from modules.FasterWhisperSubTitles import (
    locate_whisper_executable,
    list_available_models,
    process_video_with_faster_whisper
)
from modules import ollama_utils  # 导入Ollama工具模块
from modules import config_loader # INI模块
from modules import srt_utils     # srt模块
from modules import translation_engine # 翻译工具
from modules.EmbeSubtitlesToVedio import embed_subtitles # 视频合并工具

# 全局变量
PROGRAM_NAME = "AI一站式字幕生成工具(WINDOWS)"
active_processing = False
exit_flag = False
NEED_LOG = True
DEBUG_MODE = False
SAVE_SUBS = True
DEFAULT_OLLAMA_MODELS = []
BEST_MODEL_IN_LANG = {}
MAX_TRY = 3
MAX_TIMEOUT = 10
LANGUAGE_MAP =[]
TAG_TO_LANGUAGE = []
active_translation = False
exit_flag_translation = False
translation_progress_active = False
translation_progress_counter = 0

def main():
    global NEED_LOG, DEBUG_MODE,  MAX_TRY, MAX_TIMEOUT, SAVE_SUBS
    global DEFAULT_OLLAMA_MODELS, BEST_MODEL_IN_LANG, LANGUAGE_MAP, TAG_TO_LANGUAGE
    global active_translation, exit_flag_translation
    # 设置UI主题
    sg.theme('GrayGrayGray')

    # 尝试自动定位faster-whisper-xxl.exe
    whisper_exe = locate_whisper_executable()
    whisper_models = []
    default_whisper_model = ""
    # 读取ollamaConfig.ini =====================================================
    main_config = config_loader.load_ollama_config()
    NEED_LOG = main_config.get('NEED_LOG')
    DEBUG_MODE = main_config.get('DEBUG_MODE')
    DEFAULT_OLLAMA_MODELS = main_config.get('DEFAULT_OLLAMA_MODELS')
    BEST_MODEL_IN_LANG = main_config.get('BEST_MODEL_IN_LANG')
    MAX_TRY = main_config.get('MAX_TRY')
    MAX_TIMEOUT = main_config.get('MAX_TIMEOUT')
    SAVE_SUBS = main_config.get('SAVE_SUBS')
    # 读取语言映射配置 ==========================================================
    LANGUAGE_MAP, TAG_TO_LANGUAGE = config_loader.load_language_config()

    # 读取参数1文件 ==========================================================
    silent_input_file = ""
    if len(sys.argv) > 1:
        silent_input_file = sys.argv[1]
        if os.path.isfile(silent_input_file):
            print(f"检测到拖放的文件: {silent_input_file}")
        else:
            silent_input_file = ""


    if whisper_exe:
        model_dir = os.path.join(os.path.dirname(whisper_exe), "_models")
        whisper_models = list_available_models(model_dir)
        ffmpeg_dir = os.path.join(os.path.dirname(whisper_exe), "ffmpeg.exe")
        if whisper_models:
            default_whisper_model = whisper_models[0]  # 默认选中第一个模型

    ollama_host = "http://localhost:11434"
    ollama_models = ollama_utils.list_ollama_models(ollama_host)



    def sleletc_def_mode(ollama_models = ollama_models, DEFAULT_OLLAMA_MODELS = DEFAULT_OLLAMA_MODELS,
                         BEST_MODEL_IN_LANG = BEST_MODEL_IN_LANG, ollama_lang = None):
        if ollama_models and DEFAULT_OLLAMA_MODELS:
            # 尝试选择第一个模型
            for selected_model in DEFAULT_OLLAMA_MODELS:
                if selected_model in ollama_models:
                    break
            else:
                selected_model = ollama_models[0] if ollama_models else ""

        if ollama_lang:
            for lang, model in BEST_MODEL_IN_LANG.items():
                if lang == ollama_lang:
                    if model in ollama_model:
                        selected_model = model
                        break
        return selected_model

    selected_model = sleletc_def_mode(ollama_models, DEFAULT_OLLAMA_MODELS)


    # 布局
    layout = [
        [sg.Text("Faster-Whisper 路径:"),
         sg.InputText(default_text=whisper_exe if whisper_exe else "", key="-WHISPER_EXE-", size=(50, 1)),
         sg.FileBrowse("浏览", file_types=(("可执行文件", "*.exe"),))],

        # 模型选择、VAD和增强选项放在同一行
        [
            sg.Text("模型选择:", pad=(0, 0)),
            sg.Combo(
                whisper_models,
                default_value=default_whisper_model,
                key="-MODEL-",
                size=(25, 1),
                readonly=True,
                enable_events=True,
                pad=(0, 0)
            ),
            sg.Text("语言:", pad=(0, 0)),
            sg.Combo(
                ["AUTO", *LANGUAGE_MAP.keys()],
                default_value = "AUTO",
                key="-WHISPER_LANG-",
                size=(8,1),
                readonly=True,
                enable_events=True,
                pad=(5,0)
            ),
            sg.Checkbox("VAD过滤器", default=True, key="-USE_VAD-", pad=(5, 0)),
            sg.Checkbox("语音增强", default=False, key="-USE_ENHANCE-", pad=(5, 0))
        ],

        # 分割线
        [sg.HSeparator(color='lightgray', pad=(0, 10))],

        # Ollama相关控件（更新）
        [
            sg.Text("Ollama:", pad=(0, 0)),
            sg.InputText(ollama_host, key="-OLLAMA_HOST-", size=(23, 1), pad=(0, 0)),
            sg.Button("列出模型", key="-LIST_MODELS-", pad=(5, 0)),
            sg.Combo(ollama_models, key='-OLLAMA_MODEL-',
                     default_value = selected_model, size=(24, 1), pad=(5, 0)),
            sg.Checkbox("自动模型", default=True, key="-AUTO_MODEL-")
        ],

        # 分割线
        [sg.HSeparator(color='lightgray', pad=(0, 10))],

        # 视频文件选择
        [sg.Text("视频文件:"),
         sg.InputText(silent_input_file, key="-VIDEO_FILE-", size=(38, 1)),
         sg.FileBrowse("浏览", button_color=("white", "#4CAF88"),
                       file_types=(("视频文件", ("*.mp4", "*.MP4")), ("所有文件", "*.*"))),
         sg.Checkbox("合成视频",key="-EMBED_SUB_TO_VDO-", default=True, enable_events= True),
         sg.Checkbox("保留字幕",key="-SAVE_SUBS-", default=SAVE_SUBS, enable_events= True)
         ],


        # 输出区域
        [sg.Output(size=(80, 20), key="-OUTPUT-")],

        # 按钮区域
        [
            sg.Push(),  # 左侧填充
            sg.Button("开始处理", key="-START-", button_color=("white", "#4CAF88"), size=(20, 0)),
            sg.Button("退出", key="-EXIT-")
        ]
    ]

    window = sg.Window(PROGRAM_NAME, layout)


    # 定义线程函数
    def run_faster_whisper(window, whisper_exe, video_file, model, whisper_lang, use_vad, use_enhance):
        """在单独线程中运行语音识别任务"""
        global active_processing, exit_flag

        try:
            # 设置活动标志
            active_processing = True
            exit_flag = False

            # 调用处理函数
            whisper_srt, lang_code = process_video_with_faster_whisper(
                whisper_exe, video_file, model, LANGUAGE_MAP, whisper_lang, use_vad, use_enhance
            )

            # 计算耗时
            elapsed_time = time.time() - start_time

            # 发送完成事件
            window.write_event_value("-PROCESSING_DONE-", (whisper_srt, lang_code, elapsed_time))
        except Exception as e:
            # 计算耗时
            elapsed_time = time.time() - start_time

            # 发送错误事件
            window.write_event_value("-PROCESSING_ERROR-", (str(e), elapsed_time))
        finally:
            # 重置活动标志
            active_processing = False
            exit_flag = False

# ===================================================================================================
    def run_translation(window, input_srt, output_srt, lang_code, model_name, host):
        """在单独线程中运行翻译任务"""
        global active_translation, exit_flag_translation, translation_progress_active

        try:
            # 设置活动标志
            active_translation = True
            exit_flag_translation = False
            translation_progress_active = True

            # 启动进度指示器线程
            progress_thread = threading.Thread(
                target=translation_progress_indicator,
                args=(window,),
                daemon=True
            )
            progress_thread.start()

            # 记录开始时间
            start_time_translation = time.time()

            # 调用翻译引擎
            success = translation_engine.translate_subtitles(
                input_srt,
                output_srt,
                lang_code,
                model_name,
                host,
                config={
                    'MAX_TRY': MAX_TRY,
                    'MAX_TIMEOUT': MAX_TIMEOUT
                }
            )

            # 计算耗时
            elapsed_time = time.time() - start_time_translation

            # 停止进度指示器
            translation_progress_active = False

            # 发送完成事件
            if success:
                window.write_event_value("-TRANSLATION_DONE-", (output_srt, elapsed_time))
            else:
                window.write_event_value("-TRANSLATION_ERROR-", ("翻译失败", elapsed_time))
        except Exception as e:
            # 停止进度指示器
            translation_progress_active = False

            # 计算耗时
            elapsed_time = time.time() - start_time_translation
            window.write_event_value("-TRANSLATION_ERROR-", (str(e), elapsed_time))
        finally:
            # 重置活动标志
            active_translation = False
            exit_flag_translation = False
# ======================================================================================
    def translation_progress_indicator(window):
        """在翻译过程中显示进度指示器"""
        global translation_progress_active, translation_progress_counter

        # 重置计数器
        translation_progress_counter = 0

        # 进度符号序列
        progress_symbols = ["|", "/", "-", "\\"]

        while translation_progress_active:
            window["-START-"].update(disabled=True)
            time.sleep(60)
# =====================================================================
    def format_time(seconds):
        """将秒数格式化为最合适的可读格式（包含日级别）"""
        seconds = max(0, round(seconds))

        # 计算时间分量
        days = seconds // 86400  # 86400 = 24 * 3600
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60

        parts = []

        # 添加天部分（如果有）
        if days > 0:
            parts.append(f"{days}天")

        # 添加小时部分（如果有天或小时不为0）
        if hours > 0 or (days > 0 and (minutes > 0 or seconds > 0)):
            parts.append(f"{hours}时")

        # 添加分钟部分（如果有天、小时或分钟不为0）
        if minutes > 0 or (days > 0 or hours > 0) and seconds > 0:
            parts.append(f"{minutes}分")

        # 添加秒数部分（如果天、小时和分钟都为0，或者秒数不为0）
        if seconds > 0 or (days == 0 and hours == 0 and minutes == 0):
            parts.append(f"{seconds}秒")

        # 如果所有部分都是0，则返回"0秒"
        if not parts:
            return "0秒"

        return "".join(parts)
#===================================================================================================
    while True:
        event, values = window.read()

        if event in (sg.WIN_CLOSED, "-EXIT-"):
            # 如果处理正在进行中，设置退出标志
            if active_processing:
                exit_flag = True
                print("正在终止语音识别任务...")
                window.refresh()

                # 等待最多5秒
                for _ in range(50):
                    if not active_processing:
                        break
                    time.sleep(0.1)

                if active_processing:
                    print("无法终止语音识别任务，强制退出")
                else:
                    print("语音识别任务已终止")

            # 如果翻译正在进行中，设置退出标志
            if active_translation:
                exit_flag_translation = True
                print("正在终止翻译任务...")
                window.refresh()

                # 等待最多5秒
                for _ in range(50):
                    if not active_translation:
                        break
                    time.sleep(0.1)

                if active_translation:
                    print("无法终止翻译任务，强制退出")
                else:
                    print("翻译任务已终止")

            break

        # 新增：列出Ollama模型事件
        if event == "-LIST_MODELS-":
            ollama_host = values["-OLLAMA_HOST-"]

            # 显示加载状态
            window["-LIST_MODELS-"].update("加载中...", disabled=True)
            window.refresh()

            # 调用ollama_utils模块列出模型
            ollama_models = ollama_utils.list_ollama_models(ollama_host)

            # 恢复按钮状态
            window["-LIST_MODELS-"].update("列出模型", disabled=False)

            if ollama_models:
                # 尝试选择第一个模型
                selected_model = sleletc_def_mode(ollama_models, DEFAULT_OLLAMA_MODELS)

                # 更新下拉列表
                window["-OLLAMA_MODEL-"].update(values=ollama_models, value=selected_model)

                print(f"找到 {len(ollama_models)} 个可用模型")
                if selected_model:
                    print(f"已选择模型: {selected_model}")
            else:
                print("无法获取模型列表，请检查Ollama服务")

        if event == "-EMBED_SUB_TO_VDO-":
            embed_sub = values["-EMBED_SUB_TO_VDO-"]
            save_subs = values["-SAVE_SUBS-"]
            if not embed_sub:
                window["-SAVE_SUBS-"].update(value = True)
                window["-SAVE_SUBS-"].update(disabled = True)
            else:
                window["-SAVE_SUBS-"].update(disabled = False)

        if event == "-START-":
            # 获取输入值
            # add2log("="*50)
            whisper_exe = values["-WHISPER_EXE-"]
            video_file = values["-VIDEO_FILE-"]
            model = values["-MODEL-"]
            use_vad = values["-USE_VAD-"]
            auto_model=values["-AUTO_MODEL-"]
            use_enhance = values["-USE_ENHANCE-"]
            embed_sub = values["-EMBED_SUB_TO_VDO-"]
            save_subs = values["-SAVE_SUBS-"]
            whisper_lang = values["-WHISPER_LANG-"]

            # 验证输入
            if not all([whisper_exe, video_file, model]):
                sg.popup_error("请填写所有必填字段！")
                continue

            if not os.path.isfile(whisper_exe):
                sg.popup_error(f"找不到 whisper: {whisper_exe}")
                continue

            if not os.path.isfile(video_file):
                sg.popup_error(f"找不到视频文件: {video_file}")
                continue

            # 开始处理
            try:
                window["-START-"].update(disabled=True)

                print("开始处语音识别...")
                window.refresh()

                # 记录开始时间
                global start_time
                start_time = time.time()

                # 创建并启动处理线程
                processing_thread = threading.Thread(
                    target=run_faster_whisper,
                    args=(window, whisper_exe, video_file, model, whisper_lang, use_vad, use_enhance),
                    daemon=True
                )
                processing_thread.start()

            except Exception as e:
                print(f"启动处理线程失败: {str(e)}")
                window["-START-"].update(disabled=False)

        # 处理完成事件
        if event == "-PROCESSING_DONE-":
            whisper_srt, lang_code, elapsed_time = values["-PROCESSING_DONE-"]

            print(f"语音识别完成！原音字幕: {os.path.basename(whisper_srt)}")
            # print(f"检测到的语言代码: {lang_code}")

            print(f"语音识别耗时: {format_time(elapsed_time)}")
            print("-" * 69)

            # 反查tag到语言名
            ollama_lang = TAG_TO_LANGUAGE.get(lang_code)

            # 检查是否为中文（zh开头的语言代码）
            if lang_code.startswith(("zh", "chi", "ch")):
                print(f"检测到中文内容({lang_code})，跳过翻译流程")
                # add2log("进入-检测到中文内容-")
                window.write_event_value("-TRANSLATION_DONE-", ("", 0))
                # add2log("已发送-TRANSLATION_DONE-")
                continue  # 跳过后续翻译流程

            # 启动翻译流程
            window["-START-"].update(disabled=True)
            try:
                # 获取Ollama参数
                ollama_host = values["-OLLAMA_HOST-"]
                ollama_model = window["-OLLAMA_MODEL-"].Values

                #判断自动模型
                if auto_model:
                    # 选定最佳模型
                    selected_model = sleletc_def_mode(ollama_models, DEFAULT_OLLAMA_MODELS, BEST_MODEL_IN_LANG, ollama_lang)
                    # 更新下拉列表
                    window["-OLLAMA_MODEL-"].update(values=ollama_models, value=selected_model)

                # 生成输出文件名
                output_lang = "多语言"
                ollama_srt = srt_utils.generate_output_filename(
                    whisper_srt,
                    output_lang,
                    LANGUAGE_MAP
                )

                print(f"开始翻译字幕: {os.path.basename(whisper_srt)} -> {os.path.basename(ollama_srt)}")
                print(f"使用翻译模型：{selected_model}")
                print("翻译中...")

                # 启动翻译线程
                translation_thread = threading.Thread(
                    target=run_translation,
                    args=(window,
                          whisper_srt,
                          ollama_srt,
                          ollama_lang,
                          selected_model,
                          ollama_host),
                    daemon=True
                )
                translation_thread.start()

            except Exception as e:
                print(f"启动翻译失败: {str(e)}")
                window["-START-"].update(disabled=False)



        # 处理错误事件
        if event == "-PROCESSING_ERROR-":
            error_msg, elapsed_time = values["-PROCESSING_ERROR-"]

            print(f"语音识别失败: {error_msg}")
            print(f"耗时: {format_time(elapsed_time)}")

            window["-START-"].update(disabled=False)

# ===================================================================
        # 翻译完成事件
        if event == "-TRANSLATION_DONE-":
            ollama_srt, elapsed_time = values["-TRANSLATION_DONE-"]
            # 清除进度指示器
            print("\r", end="", flush=True)
            print("")
            print(f"翻译完成！")
            print(f"视频文件: {os.path.basename(video_file)}")
            print(f"原音字幕: {os.path.basename(whisper_srt)}")
            print(f"双语字幕: {os.path.basename(ollama_srt)}")
            print(f"翻译耗时: {format_time(elapsed_time)}")
            print("-" * 69)

            #合成字幕到output内视频文件
            mp4_tag = LANGUAGE_MAP.get(ollama_lang, [None, None])[1] #反查MP4语言标记

            if embed_sub:
                print("合成字幕到新文件")
                if ollama_srt=="": ollama_srt = False
                embed_success,embed_file = embed_subtitles(ffmpeg_dir,
                                                           video_file,
                                                           ollama_srt,
                                                           whisper_srt,
                                                           mp4_tag)
                if not save_subs: # 移除自动生成的字幕
                    if ollama_srt: # 判断中文模型下只有单字幕的情况
                        os.remove(ollama_srt)
                        temp_output_text = f"{os.path.basename(ollama_srt)}、"
                    else:
                        temp_output_text = ""
                    os.remove(whisper_srt)
                    print(f"移除生成字幕：{temp_output_text}{os.path.basename(whisper_srt)}")
            else:
                print("不合成视频文件，操作结束！")

            total_time_elapsed = time.time()-start_time
            print(f"总耗时：{format_time(total_time_elapsed)}")
            print("="*69)
            window["-START-"].update(disabled=False)


        # 翻译错误事件
        if event == "-TRANSLATION_ERROR-":
            error_msg, elapsed_time = values["-TRANSLATION_ERROR-"]
            # 清除进度指示器
            print("\r", end="", flush=True)
            print(f"翻译失败: {error_msg}")
            print(f"耗时: {format_time(elapsed_time)}")
            sg.popup_error("翻译错误", f"错误信息: {error_msg}")
            window["-START-"].update(disabled=False)

        # 在输出区域显示进度指示器
        if event == "-TRANSLATION_PROGRESS-":
            symbol = values["-TRANSLATION_PROGRESS-"]
            print(f"\r{symbol}", end="", flush=True)

    window.close()


if __name__ == "__main__":
    main()
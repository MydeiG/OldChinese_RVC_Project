import os
import glob
from pathlib import Path
from mutagen.oggvorbis import OggVorbis

# 定义目标语言及其显示名称
LANGUAGES = {
    'cn': '中文',
    'en': '英文',
    'jp': '日文',
    'kr': '韩文'
}

def format_time(total_seconds):
    """将秒数格式化为紧凑的 时:分:秒 格式"""
    mins, secs = divmod(total_seconds, 60)
    hours, mins = divmod(mins, 60)
    return f"{int(hours):02d}h {int(mins):02d}m {secs:05.2f}s ({total_seconds:.2f}s)"

def analyze_folder(folder_path):
    """分析单个文件夹内的 OGG 时长分布"""
    folder_name = os.path.basename(folder_path)
    if not folder_name:
        folder_name = folder_path
        
    print(f"📁 目录: {folder_name}/")
    
    total_files = 0
    total_duration = 0.0
    
    # 统计四国语言
    for lang_code, lang_name in LANGUAGES.items():
        pattern = os.path.join(folder_path, f"*_{lang_code}.ogg")
        files = glob.glob(pattern)
        
        lang_files = len(files)
        lang_duration = 0.0
        
        for f in files:
            try:
                lang_duration += OggVorbis(f).info.length
            except Exception:
                pass
        
        if lang_files > 0:
            print(f"  ├─ {lang_name} ({lang_code}):  {lang_files:^4} 文件 | 时长: {format_time(lang_duration)}")
        
        total_files += lang_files
        total_duration += lang_duration
        
    # 统计未分类的 OGG 文件（防止有不带 cn/en/jp/kr 后缀的文件被漏掉）
    all_ogg_files = glob.glob(os.path.join(folder_path, "*.ogg"))
    other_files = len(all_ogg_files) - total_files
    
    if other_files > 0:
        actual_total_duration = 0.0
        for f in all_ogg_files:
            try:
                actual_total_duration += OggVorbis(f).info.length
            except Exception:
                pass
        other_duration = actual_total_duration - total_duration
        print(f"  ├─ 其他 (未知): {other_files:^4} 文件 | 时长: {format_time(other_duration)}")
        
        total_files = len(all_ogg_files)
        total_duration = actual_total_duration

    # 打印汇总
    if total_files > 0:
        print(f"  └─ 汇总 (All): {total_files:^4} 文件 | 时长: {format_time(total_duration)}\n")
    else:
        print("  └─ (无 OGG 文件)\n")
        
    return total_files, total_duration

def main():
    try:
        # 针对 .py 脚本：获取当前脚本所在的绝对目录
        current_dir = Path(__file__).resolve().parent
    except NameError:
        # 针对 .ipynb 笔记本：__file__ 不存在时触发，利用 Path() 获取当前环境目录
        current_dir = Path().resolve()
    
    base_dir = current_dir / "audio_downloads"
    if not os.path.exists(base_dir):
        print(f"❌ 找不到基础文件夹: {base_dir}")
        return

    global_files = 0
    global_duration = 0.0

    # 1. 先统计主目录（防止你还有未分类的文件直接丢在外面）
    root_files, root_dur = analyze_folder(base_dir)
    global_files += root_files
    global_duration += root_dur

    # 2. 遍历所有子分类目录 (如 normal, harsh, sorrow 等)
    for item in sorted(os.listdir(base_dir)):
        item_path = os.path.join(base_dir, item)
        if os.path.isdir(item_path):
            sub_files, sub_dur = analyze_folder(item_path)
            global_files += sub_files
            global_duration += sub_dur

    # 3. 输出全局总计
    print("=" * 45)
    print(f"📊 全局总计: {global_files} 文件 | 总时长: {format_time(global_duration)}")
    print("=" * 45)

if __name__ == "__main__":
    main()
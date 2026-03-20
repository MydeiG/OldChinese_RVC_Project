import os

FOLDERS = "./audio_downloads"
TYPE = ".ogg"

def rearrange(old_name: str) -> str:
    # 1. 剥离后缀
    name_without_ext = old_name.replace(TYPE, "")
    # 2. 分割字符串
    parts = name_without_ext.split("_")
    
    # 3. 处理编号自带下划线 (如 cn_357_01_兹白_char)
    if len(parts) == 5:
        parts = [parts[0], f"{parts[1]}_{parts[2]}", parts[3], parts[4]]
    elif len(parts) > 5 or len(parts) < 4:
        print(f"⚠️ 跳过格式异常的文件: {old_name}")
        return old_name
        
    # 4. 变量映射 (原: 语言缩写_编号_发言人_场景)
    lang, code, speaker, scene = parts
    
    # 5. 重组为新格式 (目标: 场景_编号_发言人_语言缩写)
    new_name = f"{scene}_{code}_{speaker}_{lang}{TYPE}"
    return new_name

def main():
    if not os.path.exists(FOLDERS):
        print(f"❌ 找不到文件夹: {FOLDERS}")
        return

    for filename in os.listdir(FOLDERS):
        if filename.endswith(TYPE):
            old_path = os.path.join(FOLDERS, filename)
            new_filename = rearrange(filename)
            
            # 如果名字有变化则执行重命名
            if filename != new_filename:
                new_path = os.path.join(FOLDERS, new_filename)
                os.rename(old_path, new_path)
                print(f"✅ 重命名: {filename} -> {new_filename}")

if __name__ == "__main__":
    main()
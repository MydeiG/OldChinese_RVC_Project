import os
import json
import hashlib
import argparse

def verify_files(manifest_path, audio_folder):
    print(f"开始校验文件...\n读取清单: {manifest_path}\n音频目录: {audio_folder}\n")
    
    stats = {"passed": 0, "missing": 0, "size_error": 0, "md5_error": 0}

    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    print(f"⚠️ [跳过] 无法解析的 JSON 行: {line}")
                    continue
                
                # 提取文件名
                filename = os.path.basename(record['remoteName'])
                filepath = os.path.join(audio_folder, filename)
                
                expected_size = record['fileSize']
                expected_md5 = record['md5']

                # 1. 检查缺失
                if not os.path.exists(filepath):
                    print(f"❌ [缺失] 找不到文件: {filename}")
                    stats["missing"] += 1
                    continue

                # 2. 检查大小
                actual_size = os.path.getsize(filepath)
                if actual_size != expected_size:
                    print(f"❌ [大小错误] {filename} (预期: {expected_size}, 实际: {actual_size})")
                    stats["size_error"] += 1
                    continue

                # 3. 检查 MD5
                md5_hash = hashlib.md5()
                with open(filepath, "rb") as audio_file:
                    for chunk in iter(lambda: audio_file.read(4096 * 1024), b""):
                        md5_hash.update(chunk)
                
                actual_md5 = md5_hash.hexdigest()
                if actual_md5 != expected_md5:
                    print(f"❌ [损坏] {filename} MD5校验失败 (预期: {expected_md5}, 实际: {actual_md5})")
                    stats["md5_error"] += 1
                else:
                    print(f"✅ [通过] {filename} 校验完美无瑕！")
                    stats["passed"] += 1

    except FileNotFoundError:
        print(f"🚨 [严重错误] 找不到清单文件: {manifest_path}")
        return

    print("\n" + "="*30)
    print("校验完成汇总:")
    print(f"通过: {stats['passed']} | 缺失: {stats['missing']} | 大小错误: {stats['size_error']} | MD5错误: {stats['md5_error']}")
    print("="*30)

if __name__ == "__main__":
    # 设置命令行参数解析
    parser = argparse.ArgumentParser(
        description="校验 Genshin Impact 音频包的完整性 (大小与 MD5)",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    # 添加 -m / --manifest 参数 (必须提供)
    parser.add_argument(
        "-m", "--manifest", 
        required=True, 
        help="包含校验信息的 JSONL 清单文件路径 (例如: manifest.txt)"
    )
    
    # 添加 -d / --dir 参数 (可选，默认当前目录)
    parser.add_argument(
        "-d", "--dir", 
        default=".", 
        help="音频 .pck 文件所在的文件夹路径 (默认: 当前运行目录 '.')"
    )
    
    # 解析你在终端输入的参数
    args = parser.parse_args()
    
    # 将解析到的路径传给校验函数
    verify_files(args.manifest, args.dir)
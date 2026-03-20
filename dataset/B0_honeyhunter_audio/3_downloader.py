import csv
import os
import time
import random
import requests

LANGUAGES = ['cn', 'jp', 'en', 'kr']

CSV_FILE = 'zi_bai_dialogues_final_full.csv'
SAVE_DIR = 'audio_downloads'

if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

session = requests.Session()
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "audio/webm,audio/ogg,audio/wav,audio/*;q=0.9,application/ogg;q=0.7,video/*;q=0.8,*/*;q=0.5",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://gensh.honeyhunterworld.com/",
    "Connection": "keep-alive"
}
session.headers.update(headers)

def download_audio():
    success_count = 0
    fail_count = 0
    fake_404_count = 0
    request_counter = 0
    
    with open(CSV_FILE, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader)  # 跳过表头
        
        rows = list(reader)
        total_files = len(rows) * len(LANGUAGES)
        print(f"🚀 开始精准分流下载，预计共需下载 {total_files} 个音频文件...\n")
        
        for row in rows:
            if len(row) < 3:
                continue
            
            code, speaker, scene = row[0].strip(), row[1].strip(), row[2].strip()
            
            for lang_suffix in LANGUAGES:
                # filename = f"{lang_suffix}_{code}_{speaker}_{scene}.ogg"
                filename = f"{scene}_{code}_{speaker}_{lang_suffix}.ogg"
                filepath = os.path.join(SAVE_DIR, filename)
                
                if os.path.exists(filepath):
                    print(f"⏭️ 已存在，跳过: {filename}")
                    continue
                
                # 【核心逻辑】根据场景动态切换 URL 目录结构
                if scene == 'char':
                    download_url = f"https://gensh.honeyhunterworld.com/audio/quotes/zibai/{code}_{lang_suffix}.ogg"
                else:
                    download_url = f"https://gensh.honeyhunterworld.com/audio/dialogue/wav/{code}_{lang_suffix}.ogg"
                
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        response = session.get(download_url, stream=True, timeout=15)
                        
                        if response.status_code == 200:
                            # 【核心防御】检查 Content-Type，识破 431KB 的 HTML 伪装
                            content_type = response.headers.get('Content-Type', '').lower()
                            if 'html' in content_type:
                                print(f"👻 拦截到假 404 (HTML页面): {filename} -> {download_url}")
                                fake_404_count += 1
                                break # 不再重试，直接放弃这个伪装文件
                            
                            # 确认是真实音频后，再保存
                            with open(filepath, 'wb') as audio_file:
                                for chunk in response.iter_content(chunk_size=4096):
                                    if chunk:
                                        audio_file.write(chunk)
                            success_count += 1
                            print(f"✅ 成功: {filename}")
                            break
                            
                        elif response.status_code in [403, 429]:
                            wait_time = (2 ** attempt) + random.uniform(1, 3)
                            print(f"⚠️ 触发风控 ({response.status_code})，等待 {wait_time:.1f} 秒... ({attempt+1}/{max_retries})")
                            time.sleep(wait_time)
                        else:
                            print(f"❌ 失败 ({response.status_code}): {filename}")
                            fail_count += 1
                            break
                            
                    except requests.exceptions.RequestException as e:
                        print(f"⚠️ 网络异常: {filename} ({str(e)})")
                        time.sleep(random.uniform(2, 4))
                
                time.sleep(random.uniform(0.8, 2.5))
                
                request_counter += 1
                if request_counter % 25 == 0:
                    long_sleep = random.uniform(10, 15)
                    print(f"\n☕ 已完成 {request_counter} 次请求，休息 {long_sleep:.1f} 秒...\n")
                    time.sleep(long_sleep)

    print("\n=== 🏁 下载任务完成 ===")
    print(f"成功: {success_count} | 彻底失败: {fail_count} | 拦截假文件: {fake_404_count}")

if __name__ == "__main__":
    if not os.path.exists(CSV_FILE):
        print(f"找不到文件 {CSV_FILE}。")
    else:
        download_audio()
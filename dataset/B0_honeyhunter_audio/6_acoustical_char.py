import glob
import os
import warnings
from pathlib import Path

import librosa
import numpy as np
import pandas as pd
import parselmouth
from tqdm import tqdm

# 忽略 librosa 读取非标准 ogg 时可能
# 产生的普通警告
warnings.filterwarnings("ignore", category=UserWarning)



CURRENT_DIR = Path(__file__).resolve().parent
BASE_FOLDER = CURRENT_DIR / "audio_downloads/"
OUTPUT_CSV = CURRENT_DIR / "dataset_acoustic_features.csv"
# 填入野马尘埃切片存放的文件夹路径
TARGET_DRY_DIR = CURRENT_DIR / "../30_processed_dry/"
ASIDE_DRY_DIR = CURRENT_DIR / "../31_processed_dry_aside/"
# print(current_dir, base_folder, output_csv)



def extract_acoustic_features(audio_path, pitch_ceil=600):
    # 1. 统一使用 librosa 读取音频（解决 Praat 对 OGG 的挑剔问题）
    # sr=None 保证使用音频原始采样率，不进行重采样，保证共振峰提取准确
    y, sr = librosa.load(audio_path, sr=None)

    # 将 numpy 数组直接喂给 parselmouth，完全绕过它的文件读取器
    sound = parselmouth.Sound(y, sr)

    # 2. 提取基频 (F0)
    pitch = sound.to_pitch(pitch_floor=75, pitch_ceiling=pitch_ceil)
    pitch_values = pitch.selected_array['frequency']
    pitch_values = pitch_values[pitch_values > 0]

    f0_mean = np.mean(pitch_values) if len(pitch_values) > 0 else 0
    f0_max = np.max(pitch_values) if len(pitch_values) > 0 else 0
    f0_p95 = np.percentile(pitch_values, 95) if len(pitch_values) > 0 else 0

    # 3. 提取共振峰 (F1, F2)
    formant = sound.to_formant_burg(
        max_number_of_formants=5, maximum_formant=5500)

    f1_list, f2_list, f3_list = [], [], []
    for t in formant.ts():
        f1 = formant.get_value_at_time(1, t)
        f2 = formant.get_value_at_time(2, t)
        f3 = formant.get_value_at_time(3, t)
        if not np.isnan(f1): f1_list.append(f1)
        if not np.isnan(f2): f2_list.append(f2)
        if not np.isnan(f3): f3_list.append(f3)
            
    f1_mean = np.mean(f1_list) if f1_list else 0
    f2_mean = np.mean(f2_list) if f2_list else 0
    f3_mean = np.mean(f3_list) if f3_list else 0

    f1_mean = np.mean(f1_list) if f1_list else 0
    f2_mean = np.mean(f2_list) if f2_list else 0
    f3_mean = np.mean(f3_list) if f3_list else 0

    # 4. 提取 RMS 能量方差
    # 直接复用上面加载好的 y，节省一次 I/O 操作
    rms = librosa.feature.rms(y=y)[0]
    rms_var = np.var(rms)
    
    # 5. 利用 librosa 提取频谱质心
    cent = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    cent_mean = np.mean(cent)

    return {
        "F0_Mean": f0_mean,
        "F0_Max": f0_max,
        "F0_P95": f0_p95,
        "RMS_Var": rms_var,
        "F1_Mean": f1_mean,
        "F2_Mean": f2_mean,
        "F3_Mean": f3_mean,
        "Centroid_Mean": cent_mean
    }


def build_acoustic_database(base_folder, output_csv):
    # 根据你的实际目录结构修改，这里假设音频以 .ogg 或 .wav 结尾
    audio_files = glob.glob(os.path.join(
        base_folder, "**", "*.ogg"), recursive=True)
    audio_files.extend(glob.glob(os.path.join(
        base_folder, "**", "*.wav"), recursive=True))

    data_records = []
    total_files = len(audio_files)

    print(f"🚀 开始扫描 {total_files} 个音频文件...")

    for idx, filepath in enumerate(tqdm(audio_files)):
        filename = os.path.basename(filepath)
        folder_name = os.path.basename(os.path.dirname(filepath))

        # 尝试从文件名提取语言标签 (假设格式依然是 场景_编号_发言人_语言.ogg)
        try:
            lang_tag = filename.replace(".ogg", "").replace(
                ".wav", "").split("_")[-1]
            if len(lang_tag) > 4:  # 如果分割出来的不是 cn/en/jp/kr，设为 unknown
                lang_tag = "unknown"
        except:
            lang_tag = "unknown"

        try:
            # 调用核心引擎提取特征
            features = extract_acoustic_features(filepath)

            # 合并元数据与特征
            record = {
                "Filename": filename,
                "Folder": folder_name,
                "Language": lang_tag,
                # "Path": filepath
            }
            record.update(features)
            data_records.append(record)

        except Exception as e:
            print(f"⚠️ 跳过无法解析的文件 {filename}: {e}")

        # if (idx + 1) % 50 == 0:
        #     print(f"⏳ 进度: {idx + 1} / {total_files} ...")

    # 转换为 DataFrame 并导出
    df = pd.DataFrame(data_records)
    df.to_csv(output_csv, index=False)
    print(f"✅ 扫描完成！数据库已保存至: {output_csv}")



# --- 任务 1：打印第一阶段全量统计 ---
def print_phase1_statistics(csv_path):
    if not os.path.exists(csv_path):
        print(f"❌ 找不到 CSV 文件: {csv_path}")
        return None
        
    df = pd.read_csv(csv_path)
    
    # 筛选出我们需要计算的数值列
    # num_cols = ['F0_Mean', 'F0_Max', 'F0_P95', 'RMS_Var', 'F1_Mean', 'F2_Mean']
    num_cols = df.columns[3:]
    
    print("\n" + "="*50)
    print("📊 第一阶段：全量声学特征统计分析")
    print("="*50)
    
    # 1. 总体统计
    print("\n【 1. 总体平均基准线 (Global Baseline) 】")
    global_mean = df[num_cols].mean().to_frame().T
    print(global_mean.to_markdown(index=False))
    
    # 2. 按文件夹(语气)统计
    print("\n【 2a. 按文件夹 (语气) 统计 】")
    folder_stats = df.groupby('Folder')[num_cols].mean().reset_index()
    print(folder_stats.to_markdown(index=False))

    print("\n【 2b. 按文件夹 (语气) 内各语言统计 】")
    folder_stats = df.groupby(['Folder','Language'])[num_cols].mean().reset_index()
    print(folder_stats.to_markdown(index=False))
    
    # 3. 按语言统计
    print("\n【 3. 按语言统计 】")
    lang_stats = df.groupby('Language')[num_cols].mean().reset_index()
    print(lang_stats.to_markdown(index=False))
    
    return df

# --- 任务 2：计算双锚点 ---
def calculate_anchors(df, target_dry_folder):
    print("\n" + "="*50)
    print("🎯 第二阶段：确立声学双锚点")
    print("="*50)
    
    # 锚点 A：音色与咬字锚点 (Timbre & Articulation Anchor)
    # 取 voice_normal 且为 cn 的语料作为标准发音腔体坐标
    base_df = df[(df['Folder'] == 'voice_normal') & (df['Language'] == 'cn')]
    if not base_df.empty:
        anchor_f1 = base_df['F1_Mean'].mean()
        anchor_f2 = base_df['F2_Mean'].mean()
        print("\n【 锚点 A：基准音色与咬字坐标 (voice_normal - cn) 】")
        print(f"  📍 F1_Mean: {anchor_f1:.2f} Hz (决定开口度)")
        print(f"  📍 F2_Mean: {anchor_f2:.2f} Hz (决定舌位靠前/靠后)")
    else:
        print("\n⚠️ 未在 CSV 中找到 Folder='voice_normal' 且 Language='cn' 的数据！")

    # 锚点 B：演唱目标锚点 (Singing Target Anchor)
    print("\n【 锚点 B：演唱机能目标天花板 (《野马尘埃》干声) 】")
    target_files = glob.glob(os.path.join(target_dry_folder, "*.wav"))
    if not target_files:
        print(f"⚠️ 在 {target_dry_folder} 中未找到任何 .wav 干声文件！")
        return
        
    target_records = []
    for f in target_files:
        target_records.append(extract_acoustic_features(f, pitch_ceil=800))
    
    target_df = pd.DataFrame(target_records)
    
    target_f0_p95 = target_df['F0_P95'].mean()
    target_f0_max = target_df['F0_Max'].mean()
    target_rms_var = target_df['RMS_Var'].mean()
    target_f1 = target_df['F1_Mean'].mean()
    target_f2 = target_df['F2_Mean'].mean()
    
    print(f"  🎤 扫描了 {len(target_files)} 个野马尘埃干声切片")
    print(f"  📍 F0_P95 (高音稳定天花板): {target_f0_p95:.2f} Hz")
    print(f"  📍 F0_Max (极限高音): {target_f0_max:.2f} Hz")
    print(f"  📍 RMS_Var (动态起伏): {target_rms_var:.6f}")
    print(f"  📍 目标演唱腔体 (F1/F2): {target_f1:.2f} Hz / {target_f2:.2f} Hz")

    print("\n💡 分析提示：")
    print("1. 稍后过滤同源歌曲时，我们要保留那些 F0_P95 能够接近或达到目标锚点的歌曲。")
    print("2. 过滤外语时，我们要淘汰那些 F1/F2 与锚点 A (voice_normal) 偏离太远的数据。")


def process_directory(directory_path):
    """批量处理目录内的音频并返回 DataFrame"""
    files = glob.glob(os.path.join(directory_path, "**", "*.wav"), recursive=True)
    files.extend(glob.glob(os.path.join(directory_path, "**", "*.ogg"), recursive=True))
    
    records = []
    for f in files:
        records.append(extract_acoustic_features(f))
    return pd.DataFrame(records)


def print_info():
    num_cols = ['F0_Mean', 'F0_Max', 'F0_P95', 'RMS_Var', 'F1_Mean', 'F2_Mean', 'F3_Mean', 'Centroid_Mean']
    
    print("\n" + "="*80)
    print("Table 1: Phase 1 - Speech Corpus Statistical Analysis")
    print("="*80)
    
    if os.path.exists(OUTPUT_CSV):
        df_speech = pd.read_csv(OUTPUT_CSV)
        
        print("\n[1.1] Global Baseline")
        print(df_speech[num_cols].mean().to_frame().T.to_markdown(index=False))
        
        print("\n[1.2a] Statistics by Category (Folder)")
        print(df_speech.groupby('Folder')[num_cols].mean().reset_index().to_markdown(index=False))

        print("\n[1.2b] Statistics by Category (Folder) by Language")
        print(df_speech.groupby(['Folder','Language'])[num_cols].mean().reset_index().to_markdown(index=False))

        print("\n[1.3] Statistics by Language")
        print(df_speech.groupby('Language')[num_cols].mean().reset_index().to_markdown(index=False))
        
        # 提取 Anchor A: voice_normal_cn
        anchor_a_df = df_speech[(df_speech['Folder'] == 'voice_normal') & (df_speech['Language'] == 'cn')]
        anchor_a_stats = anchor_a_df[num_cols].mean() if not anchor_a_df.empty else pd.Series(dtype=float)
    else:
        print("Error: CSV file not found.")
        anchor_a_stats = pd.Series(dtype=float)

    print("\n" + "="*80)
    print("Table 2: Phase 2 - Anchors and Aside Corpus Baseline")
    print("="*80)
    
    # 提取 Target (Yema Chen'ai) 特征
    df_target = process_directory(TARGET_DRY_DIR)
    target_stats = df_target[num_cols].mean() if not df_target.empty else pd.Series(dtype=float)
    
    # 提取 Aside (90 Songs) 特征
    df_aside = process_directory(ASIDE_DRY_DIR)
    aside_stats = df_aside[num_cols].mean() if not df_aside.empty else pd.Series(dtype=float)
    
    # 构建对比表
    comparison_df = pd.DataFrame({
        "Group": ["Anchor A (voice_normal_cn)", "Anchor B (Target: Yema Chen'ai)", "Aside (90 Songs Collection)"],
        "Sample_Count": [len(anchor_a_df) if 'anchor_a_df' in locals() else 0, len(df_target), len(df_aside)],
        "F0_Mean": [anchor_a_stats.get('F0_Mean', np.nan), target_stats.get('F0_Mean', np.nan), aside_stats.get('F0_Mean', np.nan)],
        "F0_P95": [anchor_a_stats.get('F0_P95', np.nan), target_stats.get('F0_P95', np.nan), aside_stats.get('F0_P95', np.nan)],
        "RMS_Var": [anchor_a_stats.get('RMS_Var', np.nan), target_stats.get('RMS_Var', np.nan), aside_stats.get('RMS_Var', np.nan)],
        "F1_Mean": [anchor_a_stats.get('F1_Mean', np.nan), target_stats.get('F1_Mean', np.nan), aside_stats.get('F1_Mean', np.nan)],
        "F2_Mean": [anchor_a_stats.get('F2_Mean', np.nan), target_stats.get('F2_Mean', np.nan), aside_stats.get('F2_Mean', np.nan)],
        "F3_Mean": [anchor_a_stats.get('F3_Mean', np.nan), target_stats.get('F3_Mean', np.nan), aside_stats.get('F3_Mean', np.nan)],
        "Centroid_Mean": [anchor_a_stats.get('Centroid_Mean', np.nan), target_stats.get('Centroid_Mean', np.nan), aside_stats.get('Centroid_Mean', np.nan)]
    })
    
    print("\n[2.1] Core Acoustic Reference Coordinates")
    print(comparison_df.to_markdown(index=False))


if __name__ == "__main__":

    # 执行构建
    # build_acoustic_database(BASE_FOLDER, OUTPUT_CSV)


    # # 1. 打印统计表
    # df_features = print_phase1_statistics(OUTPUT_CSV)
    
    # # 2. 如果成功读取 CSV，则计算锚点
    # if df_features is not None:
    #     calculate_anchors(df_features, TARGET_DRY_DIR)

    print_info()
"""
这段代码整合了 VAD 自动切片和多维特征提取（MFCC, RMS, f0 Variance），
并包含了一个基于余弦相似度的打标方法。
"""

import librosa
import numpy as np
import soundfile as sf
from pathlib import Path
from scipy.spatial.distance import cosine
import warnings

# 忽略 librosa 在提取 f0 时偶尔产生的空值警告
warnings.filterwarnings("ignore", category=UserWarning)


class RVCDataEngineer:
    def __init__(self, target_sr=44100):
        self.sr = target_sr
        # 存储基准情感的特征向量字典 (锚点)
        self.emotion_anchors = {}

    def extract_features(self, y):
        """
        提取三大核心声学特征：MFCC均值, RMS能量均值, f0方差
        """
        # 1. MFCC (提取 13 维，描绘声道形状与咬字)
        mfcc = librosa.feature.mfcc(y=y, sr=self.sr, n_mfcc=13)
        mfcc_mean = np.mean(mfcc, axis=1)
        
        # 2. RMS Energy (绝对爆发力)
        rms = librosa.feature.rms(y=y)
        rms_mean = np.mean(rms)
        
        # 3. Pitch/f0 Variance (情绪起伏度)
        # 使用 pyin 提取基频，它对人声更为准确
        f0, _, _ = librosa.pyin(y, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C6'))
        # 过滤掉静音段的 NaN 值
        f0_valid = f0[~np.isnan(f0)]
        f0_var = np.var(f0_valid) if len(f0_valid) > 0 else 0.0

        # 将所有特征拼接成一个一维向量
        feature_vector = np.concatenate([mfcc_mean, [rms_mean, f0_var]])
        
        # 归一化 (Z-score normalization 可以在批量处理时加入，此处先做基础向量)
        return feature_vector

    def slice_audio_vad(self, file_path, output_dir, top_db=30, min_duration=3.0, max_duration=15.0):
        """
        使用 VAD 进行静音剔除和切片
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        file_name = Path(file_path).stem
        
        print(f"Loading {file_name}...")
        y, _ = librosa.load(file_path, sr=self.sr)
        
        # VAD 切分：返回有效声音的起始和结束索引
        intervals = librosa.effects.split(y, top_db=top_db)
        
        saved_count = 0
        for i, interval in enumerate(intervals):
            start, end = interval
            chunk = y[start:end]
            duration = len(chunk) / self.sr
            
            # 过滤掉太短的喘息或杂音，以及太长可能导致 OOM 的片段
            if min_duration <= duration <= max_duration:
                out_path = output_dir / f"{file_name}_chunk_{i:04d}.wav"
                sf.write(out_path, chunk, self.sr)
                saved_count += 1
                
        print(f"Extracted {saved_count} valid chunks from {file_name}.")

    def add_anchor(self, emotion_label, audio_path):
        """
        注册情感锚点：加载一个基准音频，计算其特征向量并在空间中标记
        """
        y, _ = librosa.load(audio_path, sr=self.sr)
        vector = self.extract_features(y)
        self.emotion_anchors[emotion_label] = vector
        print(f"Anchor '{emotion_label}' registered.")

    def predict_emotion(self, audio_path):
        """
        计算目标音频与所有锚点的余弦相似度，返回最匹配的情感
        """
        if not self.emotion_anchors:
            raise ValueError("No anchors registered. Call add_anchor() first.")
            
        y, _ = librosa.load(audio_path, sr=self.sr)
        target_vector = self.extract_features(y)
        
        best_match = None
        highest_similarity = -1.0
        
        for label, anchor_vector in self.emotion_anchors.items():
            # scipy 的 cosine 返回的是距离 (0完全相同，2完全相反)
            # 相似度 = 1 - 距离
            similarity = 1 - cosine(target_vector, anchor_vector)
            
            if similarity > highest_similarity:
                highest_similarity = similarity
                best_match = label
                
        return best_match, highest_similarity
        
    def slice_audio_dynamic_vad(self, file_path, output_dir, margin_sec=0.2, min_duration=3.0, max_duration=15.0):
        """
        带有动态底噪评估和“血线”预留的 VAD 切片
        :param margin_sec: 前后预留的“血线”长度（秒），0.2秒通常能完美保护气声起音

        在这个脚本中，如果 UVR5 残留了轰隆隆的低频 BGM，它会推高 noise_floor_rms 的数值，
        使得 dynamic_top_db 自动变小（阈值变严），从而强行把人声从嘈杂的背景中抠出来。
        接着，margin_samples 会立刻给抠出来的片段补上 0.2 秒的“血线”，把可能误杀的清响音边缘救回来。
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        file_name = Path(file_path).stem
        
        print(f"Loading {file_name}...")
        y, _ = librosa.load(file_path, sr=self.sr)
        
        # 1. 动态底噪评估
        # 提取整体能量 (RMS)
        rms = librosa.feature.rms(y=y)[0]
        # 假设整首歌最安静的 15% 是 UVR5 的残留底噪
        noise_floor_rms = np.percentile(rms, 15)
        peak_rms = np.max(rms)
        
        # 计算峰值与底噪的动态分贝差，作为 split 的参考阈值
        # 减去 6dB 作为容差缓冲
        dynamic_top_db = 20 * np.log10(peak_rms / (noise_floor_rms + 1e-6)) - 6
        # 限制在合理范围内，防止底噪太干净导致阈值过高，或太脏导致阈值过低
        dynamic_top_db = np.clip(dynamic_top_db, 25, 55)
        
        print(f"Calculated Dynamic Threshold: {dynamic_top_db:.2f} dB")
        
        # 2. 执行初步切分
        intervals = librosa.effects.split(y, top_db=dynamic_top_db)
        
        # 计算需要预留的样本数 (血线)
        margin_samples = int(margin_sec * self.sr)
        
        saved_count = 0
        for i, interval in enumerate(intervals):
            start, end = interval
            
            # 3. 预留血线 (加入边界保护，防止索引变为负数或超出文件总长度)
            start_padded = max(0, start - margin_samples)
            end_padded = min(len(y), end + margin_samples)
            
            chunk = y[start_padded:end_padded]
            duration = len(chunk) / self.sr
            
            # 过滤时长
            if min_duration <= duration <= max_duration:
                out_path = output_dir / f"{file_name}_chunk_{i:04d}.wav"
                sf.write(out_path, chunk, self.sr)
                saved_count += 1
                
        print(f"Extracted {saved_count} dynamically padded chunks from {file_name}.\n")
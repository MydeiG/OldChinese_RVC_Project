---
description:
- 结构化：创建了符合 RVC 工作流的标准文件夹（raw 用于存解包素材，processed 用于存 UVR5 后的素材，models 用于存 .pth）。
- 知识库固化：生成的 README.md 包含了我们刚才讨论的表格（音素处理）、参数（Index Rate 0.3-0.5）、以及针对 M1 Pro 的特定工作流建议。
---

# Old Chinese AI Cover Project (上古汉语 RVC 翻唱计划)

## 0. 项目概述 (Project Overview)

**目标**: 制作一首基于**上古汉语 (Old Chinese) 拟音**的翻唱歌曲。

**核心路径**: 

1. **Driver**: 由男性（HaruAki）按照 IPA 夸张咬字录制干声。
2. **Model**: 训练一个高音域、女性音色的 RVC 模型（基于游戏角色 CV + 原唱歌手）。
3. **Conversion**: 将男声干声转换为女声，保留上古汉语复杂的辅音特征。
4. **Post-Process**: 通过混音手段模拟“咽化”等声学特征。

---

## 1. 语言学与拟音策略 (Phonology & Articulation)

### 核心难点
上古汉语包含大量现代汉语不存在的音素，直接使用 TTS 无法实现。必须通过**人声录制 (Driver Audio)** 来保留发音细节。

### 关键音素处理 (IPA Simulation)
| 音系特征 | IPA 示例 | 听感描述 | 录音/合成策略 |
| :--- | :--- | :--- | :--- |
| **咽化 (Pharyngealization)** | Type A ($^\varsigma$) | 压抑、后口腔音、元音F1升高 | **录音时**: 压低喉头，甚至带一点呼麦感。<br>**混音时**: Boost 500-800Hz, 降低 Formant。 |
| **清鼻音 (Voiceless Nasal)** | $m̥, n̥, ŋ̊$ | 强气流摩擦鼻腔，无声带振动 | **录音时**: 加大喷气量 (Breathiness)，类似叹气。<br>**参数**: Breathiness ++, Voicing -- |
| **清流音 (Voiceless Lateral)** | $l̥, r̥$ | 类似威尔士语 ll，舌边摩擦 | **模拟**: 使用 \`sh\` (ʃ) 或 \`x\` 与 \`l\` 的混合音。 |

---

## 2. 数据集工程 (Dataset Engineering)

### 数据来源 (The Chimera Strategy)
为了获得既有清晰咬字（念白）又有高音表现力（歌唱）的模型，采用混合数据集：
1. **游戏角色 CV**: 提供说话的清晰度和特定口癖。
2. **原唱歌手干声**: 提供高音域的共振峰数据和连贯的运气方式（即使不是同一人，只要声线属于同一角色设定）。

### 数据清洗 (UVR5 Workflow on M1 Pro)
**原则**: 宁缺毋滥，防止 Over-processing（过度处理）。

* **A类素材：游戏解包语音 (Game Assets)**
    * *特点*: 无BGM，但有房间混响。
    * *操作*: **仅做 De-Reverb (去混响)**。
    * *模型*: \`VR Architecture\` -> \`De-Echo-De-Reverb\` (Aggression: 10)。
    * *禁忌*: **禁止**跑去伴奏模型 (Instrumental Removal)，会损耗高频细节。

* **B类素材：歌曲原唱 (Song Stems)**
    * *特点*: 有 BGM 残留，重混响。
    * *操作*: 2-Pass 处理。
    * *Step 1*: \`MDX-Net\` -> \`UVR-MDX-NET-Inst_HQ_3\` (去伴奏)。
    * *Step 2*: \`VR Architecture\` -> \`De-Echo-De-Reverb\` (去混响)。

---

## 3. RVC 训练与推理 (RVC Workflow)

### 硬件策略 (MacBook M1 Pro)
* **本地 (Local)**: 数据清洗 (UVR5)、音频切片、推理 (Inference)、混音 (Logic Pro)。
* **云端 (Cloud)**: 模型训练 (Training)。使用 Google Colab (T4 GPU)。

### 训练参数 (Training Config)
* **Model Architecture**: RVC v2
* **Sample Rate**: 40k / 48k (实测 40k 够用)
* **Pitch Extraction**: **RMVPE** (音准最好)
* **Epochs**: 200 - 300 (防止过拟合)

### 推理设置 (Inference Settings)
* **Pitch Change**: +12 (男转女，升一个八度) 或 +0 (同调)。
* **Index Rate**: **0.3 - 0.5** (关键参数。过高丢失上古汉语咬字，过低音色不像)。
* **Consonant Protection**: 调低保护阈值，让清辅音 ($s, sh, m̥$) 更多地保留。

---

## 4. 资源与工具 (Resources)

### GitHub Tools
* **数据获取**: 
    * \`AnimeLinks\` / \`GenshinVoice\` (首选：直接下载整理好的包)
    * \`AnimeWwise\` (备选：解包工具，处理 .pck 文件)
* **训练脚本**: 
    * Colab Notebook: [RVC_TrainingV2.ipynb](https://colab.research.google.com/github/ardha27/AI-Song-Cover-RVC/blob/main/RVC_TrainingV2.ipynb)

### 目录说明
* \`/dataset/raw\`: 存放解包出来的原始 wav 文件。
* \`/dataset/processed\`: 存放经过 UVR5 清洗后的干声。
* \`/dataset/uvr5_output\`: UVR5 的临时输出。
* \`/models\`: 存放训练好的 .pth 和 .index 文件。
* \`/inference/input\`: 存放你的男声录音。

---

## 5. Beyond This Folder
1. **Ultimate Vocal Remover 5 (UVR5)**。
2. 收集目标角色的语音包 (优先查找 AnimeLinks)。
3. 录制第一版 Demo 干声 (夸张咬字)。

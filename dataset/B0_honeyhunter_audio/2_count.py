import re
import csv
import os

# 定义你的文件路径和对应场景
files = {
    '兹白角色介绍.html': 'char',
    'scene 1 在云间.html': 's1',
    'scene 2 在岩间.html': 's2',
    'scene 3 在人间.html': 's3',
    'scene 4 白马闲游记.html': 's4',
}

targets = ['兹白', '兹踞', '兹踬', '兹蹻']
results = []
seen_records = set() # 用于去重验证的集合

# 动态初始化统计字典
counts = {target: {scene: 0 for scene in files.values()} for target in targets}

for filename, scene in files.items():
    if not os.path.exists(filename):
        print(f"⚠️ 未找到文件: {filename}")
        continue
        
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
        
        # 正则表达式：匹配键名为数字，且from值为兹白/兹踞/兹踬/兹蹻的结构
        # 例如: "402221001":{"line":"...","type":"t","from":"兹踞"
        # pattern = r'"(\d+)":\{[^}]*?"from":"(兹[白踞踬蹻])"'

        # 核心修改：允许冒号两端有任意空格 (\s*)，完美兼容新旧结构
        # pattern = r'"(\d+)"\s*:\s*\{[^}]*?"from"\s*:\s*"(兹[白踞踬蹻])"'
        
        # 1. 增强版正则：编号支持数字、字母和下划线，忽略空格差异
        pattern = r'"([a-zA-Z0-9_]+)"\s*:\s*\{[^{}]*?"from"\s*:\s*"(兹[白踞踬蹻])"'
        matches = re.findall(pattern, content)
        
        for raw_code, name in matches:
            # 2. 清洗后缀：将结尾的 _cn, _en, _jp, _kr 抹除
            clean_code = re.sub(r'_(cn|en|jp|kr)$', '', raw_code)
            
            # 3. 构造去重指纹
            record_fingerprint = (clean_code, name, scene)
            
            # 如果这个组合还没有被记录过，才添加进最终结果
            if record_fingerprint not in seen_records:
                seen_records.add(record_fingerprint)
                results.append([clean_code, name, scene])
                counts[name][scene] += 1

# 写入 CSV
csv_filename = 'zi_bai_dialogues.csv'

with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['编号', '发言人', '场景'])
    writer.writerows(results)

print(f"✅ 提取完成！已去除语言后缀并成功去重，结果保存为 {csv_filename}")

# 打印统计结果
print("\n=== 提取条数统计 ===")
total_count = 0
for name, scene_counts in counts.items():
    name_total = sum(scene_counts.values())
    if name_total > 0:
        total_count += name_total
        print(f"{name}: 总计 {name_total} 条")
        for s_name, count in scene_counts.items():
            if count > 0:
                print(f"  - {s_name}: {count} 条")
print(f"总计提取条数: {total_count}")
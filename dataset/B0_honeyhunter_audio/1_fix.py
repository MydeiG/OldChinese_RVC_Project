import requests
import html
import codecs

d = {
    "scene 1 在云间.html": "https://gensh.honeyhunterworld.com/q_40222/?lang=CHS",
    "scene 2 在岩间.html": "https://gensh.honeyhunterworld.com/q_40223/?lang=CHS",
    "scene 3 在人间.html": "https://gensh.honeyhunterworld.com/q_40224/?lang=CHS",
    "scene 4 白马闲游记.html": "https://gensh.honeyhunterworld.com/q_71162/?lang=CHS",
    "兹白角色介绍.html": "https://gensh.honeyhunterworld.com/zibai_126/?lang=CHS"
}

for filename, url in d.items():
    response = requests.get(url)
    text = response.text

    # 1. 还原 \uXXXX 形式的 Unicode 转义
    decoded_text = codecs.decode(text, "unicode_escape")

    # 2. 还原 &#xXXXX; 形式的 HTML 实体转义
    # final_text = html.unescape(decoded_text)

    final_text = decoded_text

    with open(filename, "w", encoding="utf-8") as f:
        f.write(final_text)
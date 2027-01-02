# -*- coding: utf-8 -*-
"""產生精簡版講義。用法：py -X utf8 _build/build.py
版型沿用 exam-review skill 的電子書版型，另外加上選擇題自動批改。"""
import html, json, pathlib, random
from content import CH, CHECKS, FINAL, MASTER, note
from pages import PAGES

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent
TPL = (pathlib.Path.home() / ".claude/skills/exam-review/assets/book-template.html").read_text(encoding="utf-8")


def patch(old, new):
    global TPL
    assert TPL.count(old) == 1, old
    TPL = TPL.replace(old, new)


patch('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700&family=Noto+Serif+TC:wght@700;900&display=swap">\n', "")
patch('q.type === "tf").reduce((s, q) => s + q.points, 0);', 'q.type === "tf" || q.type === "choice").reduce((s, q) => s + q.points, 0);')
patch('是非題交卷立刻批改，其餘由教練批。', '選擇、是非交卷立刻批改；簡答請複製作答貼給教練。')
patch('const body = q.type === "tf"', 'const body = q.type === "choice" ? q.options.map((o,i) => `<label><input type="radio" name="${q.id}" value="${i}"> (${"ABCD"[i]}) ${o}</label>`).join("")\n      : q.type === "tf"')
patch('if (q.type !== "tf"){', 'if (q.type !== "tf" && q.type !== "choice"){')
patch('"✗ 答錯，答案是" + (q.answer ? "正確。" : "錯誤。")) + (q.why || "");',
      '"✗ 答錯，答案是" + (q.type === "choice" ? "(" + "ABCD"[q.answer] + ")。" : q.answer ? "正確。" : "錯誤。")) + (q.why || "");')
patch('const head = `是非得分 ${score} / ${auto}。其餘等教練批改。`;', 'const head = `選擇與是非得分 ${score} / ${auto}。簡答請按「複製我的作答」貼回對話。`;\n    $("#copy").hidden = false;')

patch('out.textContent = head + " 這次沒能存起來。請按「複製我的作答」，貼回對話。";', 'out.textContent = head;')


def build(name, title, key, pages, exam=None, label="考試"):
    data = {"title": title, "key": key, "pages": [{"id": f"p{i}", "title": t, "html": h} for i, (t, h) in enumerate(pages)]}
    page = TPL
    if exam:
        data["exam"] = exam
        page = page.replace('title:"考試"', f'title:"{label}"').replace("<h2>考試</h2>", f"<h2>{label}</h2>")
    page = page.replace("__TITLE__", html.escape(title)).replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (OUT / name).write_text(page, encoding="utf-8")


def questions(items, points, seed):
    rng, out = random.Random(seed), []
    for i, (q, pt) in enumerate(zip(items, points), 1):
        d = {"id": f"Q{i}", "type": q["type"], "points": pt, "text": q["text"]}
        if q["type"] == "choice":
            options = [q["right"], *q["wrongs"]]
            rng.shuffle(options)
            d.update(options=options, answer=options.index(q["right"]), why=q["why"])
        else:
            d.update(answer=q["answer"], why=q.get("why", ""))
        out.append(d)
    return out


home = '<p><a href="00_開始.html">← 回章節目錄</a></p>'
for n, c in CH.items():
    assert len(c["quiz"]) == 11 and c["quiz"][-1]["type"] == "essay", n
    build(c["file"], f"第{n}章 {c['title']}", f"ml-ch{n}",
          [(t, h + home) for t, h in PAGES[n]],
          {"pass": 70, "questions": questions(c["quiz"], [8] * 10 + [20], n)}, "本章小考")

essays = [q for q in FINAL if q["type"] == "essay"]
objective = [q for q in FINAL if q["type"] != "essay"]
assert len(objective) == 25 and len(essays) == 5
build("總複習大考.html", "總複習大考", "ml-final",
      [("考前看這頁", "<h2>情境 → 方法</h2>" + MASTER + "<h3>誰在檢查它做得對不對</h3>" + CHECKS + note("情境題怎麼答", "先圈關鍵字（影像？時間？要生成？要解釋？資料少？），再寫<b>方法＋一句理由</b>。") + home)],
      {"pass": 70, "questions": questions(FINAL, [3] * 25 + [5] * 5, 99)}, "大考")

links = "".join(f'<li><a href="{c["file"]}">第 {n} 章　{c["title"]}</a></li>' for n, c in CH.items())
order = "14 → 15 → 16 → 19 → 17 → 12 → 13 → 18"
build("00_開始.html", "機器學習期末複習", "ml-home", [
    ("章節目錄", f"<h2>章節目錄</h2><ol>{links}</ol><p><a href=\"總複習大考.html\"><b>全部讀完 → 總複習大考</b></a></p>"
     + note("怎麼讀", f"每章看幾頁表格 → 做最後的「本章小考」→ 簡答按「複製我的作答」貼給 Claude。建議順序 {order}。")
     + '<p>想看完整說明和公式：<a href="詳細版/00_總覽.html">詳細版</a></p>'),
    ("情境→方法總表", "<h2>情境 → 方法總表</h2>" + MASTER),
    ("誰在檢查對不對", "<h2>每個方法靠什麼知道自己做得好不好</h2>" + CHECKS),
])
print("built", len(CH) + 2, "pages")

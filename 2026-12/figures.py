"""依表 3、表 6 及附表 F11 的彙總值繪圖。僅使用 Python 標準函式庫。"""

import csv
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parent
NAVY, TEAL, GRAY = "#192F47", "#006E70", "#42566C"
WIDTH = 1180


def read_table(name, field):
    with (ROOT / "data" / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        header = next(rows)
        if field not in header:
            raise ValueError(f"{name} 找不到欄位「{field}」")
        data = {}
        for row in rows:
            if len(row) != len(header) or row[0] in data:
                raise ValueError(f"{name} 第 {rows.line_num} 行欄數不符或列名重複")
            data[row[0]] = row
        return data


def interval(point, limits):
    lo, hi = limits.strip().strip("[]").split(",")
    a, b, c = (float(s.replace("−", "-")) for s in (lo, point, hi))
    if not a <= b <= c:
        raise ValueError(f"請核對 {point} {limits}")
    return a, b, c


def number(v, digits):
    return f"{v:.{digits}f}".replace("-", "−")


def text(svg, x, y, label, size=21, anchor="start", color=NAVY, weight=400):
    ET.SubElement(svg, "text", x=str(x), y=str(y), fill=color, attrib={
        "font-size": str(size), "font-weight": str(weight), "text-anchor": anchor,
    }).text = label


def rule(svg, x, y, x2, y2, color, stroke=1):
    ET.SubElement(svg, "line", x1=f"{x:.2f}", x2=f"{x2:.2f}", y1=str(y), y2=str(y2),
                  stroke=color, attrib={"stroke-width": str(stroke)})


def draw(file, title, source, notes, rows, panels):
    """每列含名稱及兩個區間。欄末的估計值均取自論文原表。"""
    first, step = 153, 56
    last = first + (len(rows) - 1) * step
    height = last + 165
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", role="img",
                     width=str(WIDTH), height=str(height), viewBox=f"0 0 {WIDTH} {height}",
                     attrib={"font-family": "Arial, 'Microsoft JhengHei', 'PingFang TC', 'Noto Sans CJK TC', sans-serif",
                             "xml:lang": "zh-Hant"})
    ET.SubElement(svg, "title").text = title
    desc = ET.SubElement(svg, "desc")
    ET.SubElement(svg, "rect", x="0", y="0", width=str(WIDTH), height=str(height), fill="white")
    text(svg, 32, 46, title, 29, weight=700)
    text(svg, WIDTH-32, 45, source, 19, "end", GRAY)
    rule(svg, 32, 68, WIDTH-32, 68, NAVY, 2)
    for i, (name, *_) in enumerate(rows):
        y = first + i * step
        if i % 2 == 0:
            ET.SubElement(svg, "rect", x="32", y=str(y-26), width=str(WIDTH-64),
                          height="52", fill="#F3F6F8")
        text(svg, 43, y+7, name)
    values = []
    for j, (heading, ticks, digits, color) in enumerate(panels):
        x0 = 252 + 459 * j
        extent = 333
        right = x0 + extent + 93
        text(svg, x0 + extent / 2, 108, heading, 22, "middle", color, 700)
        text(svg, right, 108, "估計值", 18, "end", GRAY)

        def pos(v):
            if not ticks[0] <= v <= ticks[-1]:
                raise ValueError(f"{heading} 的座標範圍未涵蓋 {v}")
            return x0 + extent * (v - ticks[0]) / (ticks[-1] - ticks[0])

        for tick in ticks:
            zero = tick == 0 and ticks[0] < 0
            x = pos(tick)
            rule(svg, x, first-26, x, last+26, "#60758B" if zero else "#CBD6DD", 2 if zero else 1)
            text(svg, round(x, 2), last+53, number(tick, digits if tick else 0), 18, "middle", GRAY)
        for i, row in enumerate(rows):
            y = first + i * step
            if row[j+1] is None:
                text(svg, x0+extent/2, y+7, "未換算為選擇分數", 18, "middle", GRAY)
                continue
            lo, est, hi = row[j+1]
            values.append(f"{row[0]}，{heading} {est:.3f}，95% 信賴區間 [{lo:.3f}, {hi:.3f}]。")
            rule(svg, pos(lo), y, pos(hi), y, color, 3)
            for v in (lo, hi):
                rule(svg, pos(v), y-7, pos(v), y+7, color, 2.5)
            ET.SubElement(svg, "circle", cx=f"{pos(est):.2f}", cy=str(y), r="7",
                          fill=color, stroke="white", attrib={"stroke-width": "1.5"})
            text(svg, right, y+7, number(est, 3), 21, "end", color, 700)
    rule(svg, 32, last+73, WIDTH-32, last+73, NAVY)
    for k, note in enumerate(notes):
        text(svg, 32, last+106+30*k, note, 19, color=GRAY)
    desc.text = "".join(notes) + "".join(values)
    folder = ROOT / "figures"
    folder.mkdir(exist_ok=True)
    (folder / file).write_bytes(ET.tostring(svg, encoding="utf-8") + b"\n")


def choice_scores():
    scores = read_table("table_03", "MAE")
    errors = read_table("table_F11", "MAE")
    r3 = scores["R3一般風險意願"]
    rows = [("一般風險自評 R3", interval(r3[1], r3[2]), None)]
    for name in ("Terra", "Sol", "Gemini"):
        row = scores[name]
        point, limits = errors[name + "，C1"][5].split(maxsplit=1)
        if point != row[6]:
            raise ValueError(f"表 3 與表 F11 的 {name} 誤差不一致")
        rows.append((name, interval(row[1], row[2]), interval(point, limits)))
    draw("choice_scores.svg", "一般風險自評與模型分數對實際選擇的預測", "表 3、附表 F11",
         ["三個模型均依同一批受試者的 46 題問卷回答模擬選擇，圖中採未經校準的原始分數。",
          "橫線為 95% 信賴區間。R3 採 0 至 10 分量尺，與選擇表的列數不同，故僅列相關。"],
         rows, [("Spearman 等級相關", [0, .1, .2, .3, .4, .5], 1, NAVY),
                ("平均絕對誤差（列）", [0, 1, 2, 3, 4, 5, 6], 0, TEAL)])


def prediction_errors():
    table = read_table("table_06", "MAE差")
    base = table["R3（基準）"]
    rows = []
    # 表內各法的誤差已四捨五入，直接採用原表另列的配對差及其區間。
    for label in ("Terra", "Sol", "Gemini", "44題標準化平均", "R6", "Terra（不提供問卷）"):
        row = table["R3＋" + label]
        name = "金融投資意願 R6" if label == "R6" else label
        rows.append((name, interval(row[3], row[4]), interval(row[5], row[6])))
    draw("prediction_errors.svg", "一般風險自評之外再加入一項分數的折外誤差變化", "表 6",
         [f"單用 R3 預測的平均絕對誤差為 {base[1]} 列，均方根誤差為 {base[2]} 列。各列以加入後減加入前，負值表示誤差降低。",
          "各方法採相同的五折分組。橫線為固定折外預測值、以受試者為單位配對重抽 10,000 次所得的 95% 信賴區間。"],
         rows, [("平均絕對誤差之差（列）", [-.10, -.05, 0, .05], 2, NAVY),
                ("均方根誤差之差（列）", [-.15, -.10, -.05, 0, .05], 2, TEAL)])


if __name__ == "__main__":
    choice_scores()
    prediction_errors()

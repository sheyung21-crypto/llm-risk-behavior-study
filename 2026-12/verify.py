"""依表列精度核對樣本、問卷條件、排序正確率與預測誤差。"""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def require(ok, item):
    if not ok:
        raise ValueError(f"請核對{item}")


def table(label):
    with (ROOT / "data" / f"table_{label}.csv").open(encoding="utf-8-sig", newline="") as f:
        header, *rows = csv.reader(f)
    require(rows and all(len(row) == len(header) for row in rows), f"表{label}的欄數")
    return rows


def number(s):
    return float(s.split()[0].replace("−", "-").strip("%").replace(",", ""))


def near(a, b, tolerance, item):
    require(abs(a - b) <= tolerance + 1e-10, item)


def interval(s):
    lo, hi = s.strip("[]").split(",")
    return number(lo), number(hi.strip())


def check_design():
    choices = {}
    for row in table("B1"):
        for col in (0, 3):
            if row[col]:
                choices[int(row[col])] = tuple(map(number, row[col+1:col+3]))
    require(sorted(choices) == list(range(1, 22)), "表B1的列號")
    require(all(x == (i - 1) * 50 for i, (x, _) in choices.items()), "第一表的確定金額")
    require(choices[1] == (0, 0) and choices[21] == (1000, 1000), "選擇表的端點")
    items = table("C1")
    groups = [{r[0] for r in items if r[4].split("／")[i] == "是"} for i in range(3)]
    reduced = {r[0] for r in items if r[5] == "是"}
    require(list(map(len, groups)) == [46, 44, 47], "表C1各條件的題數")
    require(groups[0] - {"R48", "R50"} == groups[1], "C2的題目")
    require(groups[0] | {"R49"} == groups[2], "C3的題目")
    omitted = set("R6 R15 R17 R24 R25 R29 R35 R37 R48 R50".split())
    require(reduced == groups[0] - omitted, "36題的題目")


def check_errors():
    raw = {r[0]: r for r in table("03")}
    info = {r[0]: r for r in table("05")}
    for name, mean, amount, gap, bias, mae, _ in table("F11"):
        key = name.removesuffix("，C1")
        r = raw[key]
        require((mean, gap) == (r[4], r[5]), "表3與表F11的平均及差額")
        near((number(mean) - 1.5) * 50, number(amount), .30, "折算金額")
        near((500 - number(amount)) / 5, number(gap), .06, "相對期望值差額")
        if key == "實際分數":
            continue
        require(r[1:3] == info[key][1:3], "表3與表5的等級相關及區間")
        near(number(bias), number(r[7]), 0, "平均偏差")
        near(number(mae), number(r[6]), 0, "平均絕對誤差")
        near(number(mean) - number(raw["實際分數"][4]), number(bias), .0105, "兩平均數之差")
        require(abs(number(bias)) <= number(mae), "平均偏差與絕對誤差")
    rows = table("06")
    base = next(r for r in rows if r[0] == "R3（基準）")
    for row in rows:
        if not row[1] or row == base:
            continue
        for col, delta in ((1, 3), (2, 5)):
            diff = number(row[delta])
            near(number(row[col]) - number(base[col]), diff, .0015, "表6的誤差差額")
            lo, hi = interval(row[delta+1])
            require(lo <= diff <= hi, "表6的信賴區間")
    groups = [r for r in table("07a") if r[1]]
    require([r[:2] for r in groups] == [r[:2] for r in table("07b") if r[1]], "表7的分組")
    for subset in (groups[:3], groups[3:]):
        require(sum(int(r[1]) for r in subset) == 342, "表7的樣本數")
        for col, model in enumerate(("Terra", "Sol", "Gemini"), 3):
            mae = sum(int(r[1]) * number(r[col].split("／")[1]) for r in subset) / 342
            near(mae, number(raw[model][6]), .001, "表7a分組加權後的平均絕對誤差")


def check_pairs():
    a = {r[0]: number(r[3]) for r in table("F6A") if r[0] != "R3"}
    base, *rows = table("F6B")
    for name, rate, diff, ci in rows:
        near(number(rate), a[name], .055, "表F6的組內排序正確率")
        near(number(rate) - number(base[1]), number(diff), .015, "表F6B的正確率差")
        lo, hi = interval(ci)
        require(lo <= number(diff) <= hi, "表F6B的信賴區間")
    for name, right, wrong, same, rate in table("F9A"):
        total = number(right) + number(wrong) + number(same)
        require(total == 1514, "表F9A的配對數")
        near(100 * (number(right) + .5 * number(same)) / total, number(rate), .005, name)


if __name__ == "__main__":
    check_design()
    check_errors()
    check_pairs()
    print("問卷條件、樣本人數、分組誤差與排序正確率均與表列值相符。")

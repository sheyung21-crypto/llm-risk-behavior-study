"""個人風險選擇的相關、排序與折外預測

python replicate.py --self-test
python replicate.py scores.csv > estimates.json

以 UTF-8 逗號分隔檔讀入。每人一列，依原分析樣本的次序排列，保留分數
原有精度。請在合併各條件時核對受試者，確認每人僅出現一次，再移除識別欄位。
首列欄名如下，欄位次序不限。

outcome,r3,r6,fold,terra,sol,gemini,terra36,terra_r3,sol_r3,terra_none

outcome 為實際分數，r3、r6 分別為一般與金融投資的風險意願，fold 為原
五折分組。terra、sol、gemini 為完整問卷下的模型分數。terra36 刪去財務、賭博及收入相關十題，
terra_r3、sol_r3 僅提供一般風險意願，terra_none 不提供問卷。
模型分數均取兩張選擇表的平均，未經校準。各欄須有觀測值。

表 3 與表 5 A、B 列點估計，表 4 列迴歸係數與 HC3 穩健標準誤。
表 6 與附錄的線性預測列折外誤差。附錄表 F6 的排序正確率以比例表示，
正確率之差以百分點表示。重抽及置換各一萬次，改變列序會影響模擬結果。
"""

import argparse
import csv
import json
import math

import numpy as np
from scipy.stats import rankdata


C1 = ("terra", "sol", "gemini")
SCORES = C1 + ("terra36", "terra_r3", "sol_r3", "terra_none")
FIELDS = ("outcome", "r3", "r6", "fold") + SCORES


def read_scores(stream):
    rows = csv.reader(stream)
    header = next(rows, [])
    if len(header) != len(FIELDS) or set(header) != set(FIELDS):
        raise ValueError("欄名須與程式說明一致。")
    data = {key: [] for key in header}
    for i, row in enumerate(rows, start=2):
        if len(row) != len(header):
            raise ValueError(f"第 {i} 列欄數有誤。")
        for key, item in zip(header, row):
            try:
                val = float(item)
            except ValueError:
                raise ValueError(f"第 {i} 列的 {key} 缺值或並非數值。") from None
            if not math.isfinite(val):
                raise ValueError(f"第 {i} 列的 {key} 須為有限數值。")
            data[key].append(val)
    d = {k: np.asarray(v, dtype=float) for k, v in data.items()}
    if set(d["fold"]) != {1, 2, 3, 4, 5}:
        raise ValueError("五折分組須包含且僅包含 1 至 5。")
    for k in ("r3", "r6"):
        if not set(d[k]) <= set(range(11)):
            raise ValueError(f"{k} 須為 0 至 10 的整數。")
    for k in ("outcome", *SCORES):
        if np.any((d[k] < 1) | (d[k] > 22)):
            raise ValueError(f"{k} 須介於第 1 與第 22 列。")
    for k in FIELDS:
        if np.ptp(d[k]) == 0:
            raise ValueError(f"{k} 沒有變異，無法估計相關係數。")
    return d


def raw_scores(d):
    y = d["outcome"]
    output = {}
    for key in ("outcome", "r3", *SCORES):
        x = d[key]
        row = {}
        if key != "r3":
            row.update(mean=x.mean(), sd=x.std(ddof=1), sd_ratio=x.std()/y.std(),
                       relative_gap=(11.5 - x.mean()) / 10)
        if key != "outcome":
            row.update(pearson=np.corrcoef(x, y)[0, 1],
                       spearman=np.corrcoef(rankdata(x), rankdata(y))[0, 1])
        if key in SCORES:
            row.update(mae=np.abs(x-y).mean(), bias=(x-y).mean())
        output[key] = row
    return output


def design(d, keys):
    return np.column_stack([np.ones(len(d["outcome"])), *(d[k] for k in keys)])


def regression(d, keys):
    y = d["outcome"]
    x = design(d, keys)
    if np.linalg.matrix_rank(x) != x.shape[1]:
        raise ValueError(f"解釋變數線性相依，無法估計 {keys}。")
    inverse = np.linalg.pinv(x)
    beta = inverse @ y
    error = y - x @ beta
    leverage = (inverse.T * x).sum(axis=1)
    if np.any(1 - leverage < 1e-12):
        raise ValueError("槓桿值等於一，無法估計 HC3 標準誤。")
    se = np.linalg.norm(inverse * (error / (1 - leverage)), axis=1)
    names = ("constant", *keys)
    return dict(coef=dict(zip(names, beta)), hc3_se=dict(zip(names, se)),
                r2=1 - (error @ error) / np.sum((y - y.mean())**2))


def oof(d, keys):
    x, y = design(d, keys), d["outcome"]
    prediction = np.empty(len(y))
    for k in range(1, 6):
        test = d["fold"] == k
        beta, _, rank, _ = np.linalg.lstsq(x[~test], y[~test], rcond=None)
        if rank != x.shape[1]:
            raise ValueError(f"第 {k} 折的訓練樣本無法識別所有係數。")
        prediction[test] = x[test] @ beta
    return prediction.clip(1, 22)


def linear_models(d):
    estimates, losses = {}, {}

    def loss(keys, baseline=None):
        error = oof(d, keys) - d["outcome"]
        row = dict(mae=np.abs(error).mean(), rmse=np.sqrt(np.mean(error**2)))
        if baseline is not None:
            row.update(reference=baseline, delta_mae=row["mae"]-losses[baseline]["mae"],
                       delta_rmse=row["rmse"]-losses[baseline]["rmse"])
        losses["+".join(keys)] = row

    for base in [("r3",), ("r3", "r6")]:
        name = "+".join(base)
        estimates[name] = regression(d, base)
        loss(base, "r3" if len(base) == 2 else None)
        for key in (SCORES if len(base) == 1 else C1):
            keys = base + (key,)
            row = regression(d, keys)
            se = row["hc3_se"][key]
            if se == 0:
                raise ValueError("新增變數的標準誤為零。")
            row.update(delta_r2=row["r2"]-estimates[name]["r2"],
                       wald_p=math.erfc(abs(row["coef"][key]/se)/math.sqrt(2)))
            estimates["+".join(keys)] = row
            if key in C1 or key == "terra_none":
                loss(keys, name)
    for key in C1:
        loss((key,), "r3")
    return estimates, losses


def within_r3(d, draws):
    mat = np.column_stack([d[k] for k in ("outcome", *SCORES)])
    ranks = rankdata(mat, axis=0, method="average")
    z = d["r6"].copy()
    rng = np.random.default_rng(20261231)
    shuffled = np.empty((draws, len(z)))
    for value in np.unique(d["r3"]):
        idx = np.flatnonzero(d["r3"] == value)
        z[idx] -= z[idx].mean()
        ranks[idx] -= ranks[idx].mean(axis=0)
        order = rng.random((draws, len(idx))).argsort(axis=1)
        shuffled[:, idx] = ranks[idx, 0][order]
    if z @ z == 0:
        raise ValueError("同一 R3 組內的 R6 均無變異。")
    slope = {k: z @ d[k] / (z @ z) for k in ("outcome", *C1)}
    y, x = ranks[:, 0], ranks[:, 1:]
    den = np.linalg.norm(y) * np.linalg.norm(x, axis=0)
    if np.any(den == 0):
        raise ValueError("扣除組內平均後等級無變異。")
    rho = (y @ x) / den
    exceed = np.abs((shuffled @ x)/den) >= np.abs(rho) - 1e-13
    p = (1 + exceed.sum(axis=0)) / (draws + 1)
    order = p.argsort()
    adjusted = np.empty_like(p)
    adjusted[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    return {k: dict(rho=rho[j], p=p[j], holm_p=adjusted[j])
            for j, k in enumerate(SCORES)}, slope


def pair_scores(y, scores, a, b):
    # 實際分數相同的配對已剔除。原始分數依記錄值判定同分。
    result = np.sign(scores[a] - scores[b]) * np.sign(y[a] - y[b])[:, None]
    return (1 + result) / 2


def pair_summary(scored, keys):
    if len(scored) == 0:
        raise ValueError("沒有符合條件的配對。")
    rows = {}
    for k, v in zip(keys, scored.T):
        rows[k] = dict(correct=int((v == 1).sum()), reversed=int((v == 0).sum()),
                       ties=int((v == 0.5).sum()), rate=v.mean())
    return dict(n_pairs=len(scored), results=rows)


def pair_comparisons(d, draws):
    y, r = d["outcome"], d["r3"]
    keys = ("r3", "r6", *C1)
    scores = np.column_stack([d[k] for k in keys])
    a, b = np.triu_indices(len(y), 1)
    keep = y[a] != y[b]
    a, b = a[keep], b[keep]
    rates = pair_scores(y, scores, a, b)
    all_pairs = pair_summary(rates, keys)
    for j, key in enumerate(keys[1:], start=1):
        all_pairs["results"][key]["delta_vs_r3_pp"] = 100*(rates[:, j]-rates[:, 0]).mean()

    equal = r[a] == r[b]
    a, b, rates = a[equal], b[equal], rates[equal]
    matched = pair_summary(rates, keys)
    same_fold = pair_summary(rates[d["fold"][a] == d["fold"][b]], keys)

    # 表 F6B 以受試者為重抽單位。每對的權重為兩人入樣次數之積。
    rng = np.random.default_rng(20261213)
    n = len(y)
    differences = 100*(rates[:, 2:] - rates[:, 1:2])
    dist = np.empty((draws, len(C1)))
    for i in range(0, draws, 100):
        count = rng.multinomial(n, np.full(n, 1/n), size=min(100, draws-i))
        weight = count[:, a] * count[:, b]
        total = weight.sum(axis=1, keepdims=True)
        if np.any(total == 0):
            raise ValueError("重抽樣本內無有效配對。")
        dist[i:i+len(count)] = (weight @ differences) / total
    for j, key in enumerate(C1):
        matched["results"][key].update(
            delta_vs_r6_pp=differences[:, j].mean(),
            ci95_delta_vs_r6_pp=np.quantile(dist[:, j], [0.025, 0.975]).tolist())
    return dict(all=all_pairs, same_r3=matched, same_r3_and_fold=same_fold)


def estimate(data, draws=10000):
    reg, losses = linear_models(data)
    rank, slopes = within_r3(data, draws)
    return dict(n=len(data["outcome"]), draws=draws, raw=raw_scores(data),
                ols=reg, oof=losses, rank_within_r3=rank,
                r6_slope_with_r3_effects=slopes, pairs=pair_comparisons(data, draws))


def self_test():
    from io import StringIO

    rng = np.random.default_rng(3109)
    values = rng.integers(1, 22, (150, len(FIELDS)))
    values[:, 1:3] = rng.integers(0, 11, (len(values), 2))
    values[:, 3] = np.arange(len(values)) % 5 + 1
    stream = StringIO()
    csv.writer(stream).writerows([FIELDS, *values])
    stream.seek(0)
    d = read_scores(stream)
    d["terra"] = d["outcome"].copy()
    pairs = pair_comparisons(d, 101)
    for summary in pairs.values():
        np.testing.assert_equal(summary["results"]["terra"]["rate"], 1.0)
    np.testing.assert_equal(pairs["same_r3"]["results"]["r3"]["rate"], 0.5)
    y = np.array([1., 2., 3.])
    s = np.array([[1., 2., 2.], [2., 1., 2.], [3., 0., 2.]])
    got = pair_scores(y, s, *np.triu_indices(3, 1))
    np.testing.assert_equal(got.mean(axis=0), [1., 0., 0.5])
    d["terra"] = values[:, 4].astype(float)
    result = estimate(d, 103)
    json.dumps(result, allow_nan=False)
    test = d["fold"] == 1
    pred = oof(d, ("r3", "sol"))
    d["outcome"][test] = 1.
    np.testing.assert_allclose(pred[test], oof(d, ("r3", "sol"))[test])
    print("合成資料檢查通過。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv_file", nargs="?", help="受試者分數檔")
    parser.add_argument("--self-test", action="store_true", help="以合成資料檢查計算程序")
    args = parser.parse_args()
    if bool(args.csv_file) == args.self_test:
        parser.error("請指定分數檔或使用 --self-test，擇一執行。")
    if args.self_test:
        self_test()
    else:
        try:
            with open(args.csv_file, encoding="utf-8-sig", newline="") as f:
                print(json.dumps(estimate(read_scores(f)), allow_nan=False, indent=2))
        except (ValueError, OSError, csv.Error) as error:
            parser.error(str(error))

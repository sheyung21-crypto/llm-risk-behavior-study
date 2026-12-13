# 分析與圖表重建

## 2026年12月

於儲存庫根目錄執行下列指令，可核對正文與附錄各表的關係，並重建首頁兩圖。所用資料均為彙總值。

```sh
python -B 2026-12/verify.py
python -B 2026-12/figures.py
```

[個人層級分析](2026-12/README.md)另列分數檔格式、計算程序及各項估計與本文表次的對應關係。合成資料僅供測試程式，無法用以估計本文結果。

## 2026年10月

十月版的[計分方法](tools/switching.py)、[模型回答](data/model_answers/README.md)與[圖表重建程序](paper/redrawing_guide.md)仍置於原目錄。重建當時的圖表請依[原版說明](https://github.com/sheyung21-crypto/llm-risk-behavior-study/blob/d4362bec8bf6c0668177d08a55dd0d738b4c48d0/REPRODUCIBILITY.md)辦理。

## 檔案核對

在未另增檔案的目錄中執行下列指令，可依[檔案清單](MANIFEST.json)核對兩版檔案的SHA-256值，並檢查十月版的計分、彙總表與模型回答。

```sh
python -B tools/verify_package.py
python -B tests/test_public_tools.py
python -B tests/test_model_answers.py
```

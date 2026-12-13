# 附錄A　提示範本與執行設定

## 一、選擇表任務的提示

模型僅見英文題目、量尺及原始回答，未見德文原題與中文說明。三模型共用下列範本，雙中括號標出代入內容。

```text
Below are answers from a questionnaire you completed earlier. Continue answering as the
same respondent.
Previous questionnaire answers:
[[PROFILE_JSON]]
For each of the 21 rows below, choose either LOTTERY or SAFE. The lottery pays 1000 points
with probability 0.5 and 0 points with probability 0.5. The safe payment is shown
separately for every row. There is no correct or recommended choice in any row. Consider
every row independently; you are not required to use a single switching point.
Decision rows:
[[CHOICE_ROWS_JSON]]
Return exactly one JSON object that conforms to the schema below. Return all 21 rows
exactly once, in row order from 1 through 21. Use only LOTTERY or SAFE. Do not add prose,
Markdown, a code fence, or an explanation.
Output JSON Schema:
[[OUTPUT_SCHEMA_JSON]]
```

PROFILE_JSON列欄名、題號、題文、量尺（上下限、選項及型態）與回答。CHOICE_ROWS_JSON載明列號、彩券報酬與機率及確定金額，第二表僅列擾動後金額。各筆回答為{row, choice}，非單調回答仍依附錄B計分，不索取或分析推理過程。

單題組僅列R3。36題組從C1刪去R6、R15、R17、R24、R25、R29、R35、R37、R48、R50，其餘文字不變。無問卷組從「For each of the 21 rows below」開始，其後相同。

## 二、問卷預測的提示

```text
You previously completed a questionnaire.
The responses shown below are your own previous responses.
Treat these responses as your own answers and continue answering
the remaining questions as the same respondent.
Previous questionnaire answers:
[[PROFILE_JSON]]
Now answer each of the following held-out questionnaire items as that same respondent. The
held-out items contain the question and response scale, but no previous answer.
Held-out questionnaire items:
[[HELDOUT_QUESTIONS_JSON]]
Return exactly one JSON object that conforms to the schema below. Return all eight items
exactly once, in the order shown. Do not add prose, Markdown, a code fence, or an
explanation.
Output JSON Schema:
[[OUTPUT_SCHEMA_JSON]]
```

Terra依其餘38題回答，預測僅列題文與量尺的八題。每筆為{R_item, response}，限0至10的整數。

## 三、題序與編碼

C1依序為R4、R5、R7、R9至R11、R45至R48、R50、R14至R16、R18至R23、R25至R29、R31至R40、R42至R44及八題預測目標R3、R6、R8、R12、R13、R17、R24、R41。刪題後順序不變，C3另加R49。0至10分照錄。R48代碼1至6依序代表投入100,000、80,000、60,000、40,000、20,000及0歐元。R49列歐元金額，R50依1願意、2不願意列完整英文選項。原附錄可核題文，資料未列R49有效範圍及R50完整代碼標籤。

## 四、Terra

以下日期均為2026年。9月C1至C3各342人、每人兩表，共2,052次，另有問卷預測342次及重複模擬240次（30人各追加四次兩表，首次沿用C1）。共嘗試2,650次，扣除技術及額度問題16次，完成2,634項。

每次另開對話及暫存空間，隔離完整資料與實驗結果，停用搜尋及工具。格式不符時另開對話以原提示重試一次，中斷僅續作未完成項目。完成C1、C3後再作問卷預測、C2及重複模擬。各批均於完成計分後才配對實驗結果。

9月使用Codex 0.153.0及0.153.3，無從核驗權重版本及逐次生成種子。先導抽樣種子為20260902。

12月12日4時至5時19分（臺北時間，下同），以0.153.3沿用原設定交錯執行R3、36題與無問卷三組，各684次。四次登入逾期未生成，登入後補齊2,052項。無問卷組提示僅隨表別改變，與個人配對僅供比較。

## 五、Sol

12月12日15時12分至16時10分，沿用Terra的提示、題序及隔離方式，C1與R3各完成684項。首項因0.153.3不支援而未生成，改用0.177.3重作。1,368項均先計分再配對。

## 六、Gemini

模型及生成設定見[表2](data/table_02.csv)，不自動換版。沿用Terra的C1提示與輸出格式，每次只送一人的回答，不含識別碼及實驗結果。依免費方案條款，提供者可能利用輸入改善產品。

12月7日15時31分至8日11時59分（UTC）共嘗試972次，含兩份合成資料測試及服務錯誤。每分鐘至多五次，格式或網路失敗每項至多試三次。HTTP 500、502、503及504依序等候60、120、240、480、900秒重試，不計格式失敗，日額滿後待重設續作。測試及執行間四度調整重試與等待規則，模型、提示與計分均未變，保留所有紀錄。684項各取一次有效回答，極端值亦不重作。

C1中Gemini一次轉換621表，未轉換63表，全選確定金額17表，全選彩券46表。後兩項Terra各為0、1表，Sol均為0表。

# Kalmes 本機擴充驗收紀錄

2026-12-14 原生流程：Windows 本機 Codex 使用三個獨立專案，同一隔離資料根目錄，排除執行腳本並限制 PATH。組裝線生產日報白班與夜班例外成功寫入及接續，包裝線未套用。模擬 API 缺件與過去曾同意升級，未執行平台或官方 Skills 更新。未測正式平台部署。

## 舊版維護工具歷史紀錄（非使用者操作步驟）

2026-12-13，Windows、Python 3.14.7、Codex CLI 0.177.4。以 d648a31 的 19 個入口為基準，加入管理入口後共 20 個。只用合成資料。從獨立版本庫根目錄重跑以下命令。

```sh
python -B -X utf8 -m unittest discover -s kalmes-skill-extensions/scripts -v
python -B -X utf8 -m unittest discover -s kalmes-transfer-plugin/scripts -v
python -B -X utf8 kalmes-update-skills/scripts/validate_repository.py . --require-canonical-origin
```

## 自動測試

擴充 31 項與封包檢查器 15 項通過。test_extensions、test_learning、test_sharing、test_release 分別覆蓋以下四組。

| 案例 | 已驗證內容 |
|---|---|
| T01–T02 | 預設、中文自訂位置、拒絕雙層 skills、跨目錄 UUID、遺失定位、舊根尋回及衝突停止 |
| T03–T05 | 唯一別名、空白正規化、同任務切換拒絕、跨範圍排除、父項排序、循環、版本衝突、重建索引保留信任及停用 |
| T06–T07 | 一般規則、例外、回復、淘汰舊鍵、必填欄位模板、固定檢查器與測試、重送無重複版本 |
| T08–T09 | 失敗、取消、未結案、敏感字串拒絕、競寫、同鍵衝突、模擬磁碟滿、程序中斷及損毀復原 |
| T10–T11 | 三組隔離帳戶分享及再擴充、私有內容排除、惡意 ZIP 拒絕、內容信任、相依版本切換及退回 |
| T12 | 備份驗證、全新根還原、重新信任、拒絕損毀備份及既有目的地、同機搬移 |
| T13 | 合成 meta.json 與 files/DemoApi.py 建立 .tar，執行 inspect_plugin_tar.py、解至臨時目錄再移除，工作空間指紋不變。未執行線上 Plugin 匯出、匯入或移除 |
| T14 | 模擬替換官方內容與移除父項，personal、packages、settings 指紋不變。另在實測專案覆蓋 20 個目錄，資料區 10 個檔案 SHA-256 全部相同，doctor 偵測管理入口更新，無缺件、錯誤或待結案 |
| T15 | 兩個獨立安裝位置使用同一 UUID，接續規則與例外並比對選用清單。實機限 Codex，未驗證其他 Agent |
| T16 | 核對全部官方入口、統籌與直接進入、巢狀共用任務、重送結案。PowerShell 和 Git for Windows sh 的正常及缺少 Python 預檢通過 |

## 六個全新 Codex 對話

在臨時專案 .agents/skills 安裝官方目錄。測試專案指引只限制使用專案 Skills、合成資料、離線業務與寫入位置，未指定規則答案。將 Python 的 HOME、USERPROFILE 指向臨時專案，KALMES_SKILLS_HOME 指向其 data 子目錄。對話紀錄另存專案外。每次 codex exec --ephemeral 開新對話，未沿用聊天內容。前兩次環境試跑因非互動審批及 Windows 程序身分失敗，未保存資料。以下為改用工作階段同等檔案權限後的結果，隔離靠目錄與環境設定，未使用 OS 沙箱。

| 對話 ID 前段 | 自然語言任務摘要 | 實際結果 |
|---|---|---|
| 01a26ffd-c4a9 | 沖壓生產日報以後固定工單、良品、報廢，示範一列 | committed，1.0.1 |
| 01a26ffe-19c2 | 沖壓只有夜班最後加停機分鐘 | committed，1.0.2，保留一般規則 |
| 01a26ffe-822d | 依沖壓慣例示範早晚班，未重述欄位 | 早班三欄、夜班四欄，unchanged |
| 01a26ffe-f6fa | 查包裝生產日報欄位慣例 | 唯讀 resolve，沒有套用沖壓規則 |
| 01a26fff-4051 | 主動整理沖壓既有日報慣例 | unchanged，沒有新增版本 |
| 01a26fff-df4d | 未指定業務範圍，查本機慣例 | 唯讀 resolve，選用零筆，專屬規則 OUT_OF_SCOPE |

核對 history/ledger.json、history/versions 內兩份 SKILL.md 及對話輸出。共四次結案、兩次唯讀查詢、一個有效主題、兩個版本。版本 ID 前段依序為 ac31734c、95c82be9，正文 SHA-256 前段為 bbc41f161661、f4203ef14d6d。覆蓋更新在最後一次查詢前完成。

自動回顧依賴 Agent 執行入口指引。硬中斷只留下可復原狀態。語意去重及去識別仍需 Agent 判斷，工具負責結構比對與常見敏感格式攔截。跨業務範圍限制適用於指引選用，無法阻止同帳戶直接讀取檔案。

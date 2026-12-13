---
name: kalmes-skill-extensions
description: Manage Kalmes local skills, remember reusable preferences and exceptions, organize lessons, inspect health, share or restore packages. Use for 記住 Kalmes 慣例、整理經驗、業務範圍規則、技能備份與移轉. Excludes Kalmes plugin packs.
---

# Kalmes 本機擴充、回顧與移轉

安裝、官方更新、跨工具接入、doctor 與異常處理見[操作指南](references/operations.md)。Python 不可用時在 Windows 執行 [PowerShell 預檢](scripts/preflight.ps1)，在 POSIX 執行 [Shell 預檢](scripts/preflight.sh)。無可用執行環境時明示缺少本機載入及回顧，不手改工作空間。

套件分享、匯入、版本切換、備份及搬家直接依[移轉契約](references/sharing.md)操作，不在收件端先初始化空白工作空間來還原備份。管理命令本身不啟動學習。切勿把個人備份當作分享包。

使用 UTF-8，不帶 BOM。從本 Skill 所在目錄呼叫 [Python 工具](scripts/extensions.py)，或使用腳本絕對路徑。用 Python 3.10+，不需要額外套件。查詢、重新綁定、樣本及錯誤處理見[操作契約](references/contract.md)。

只查慣例用 resolve 搭配相同的範圍及標籤。工作任務一律 begin。先解析再讀 selected，不得自行搜尋其他範圍的版本、索引或完整歷史。

本機整理與記住偏好也要 begin 和 review。業務範圍使用無個資的明示別名，例如組裝線或庫存盤點。不得從 URL、專案 UUID、Plugin、FAP 表名、模組名稱或活動標籤推定。範圍不等於授權。未指定範圍只使用 personal。報表含生產日報固定使用 report，管理頁使用 admin，FAP 欄位用 fap，模組呼叫用 invoke。

1. 取得使用者在本對話指定的業務範圍名稱或別名。一般工作省略 `--business`。不可猜測，只有依賴特定業務範圍的工作才詢問。切換或取消時先結束原任務，以新的 ID 重新解析，捨棄先前專屬指引。多個業務範圍分開處理。
2. 每項任務指定一個不含個資的 task ID。從請求選擇確實相關的標籤，例如報表用 report，管理頁用 admin。可重複傳入 `--tag`。使用實際呼叫端的入口名稱。巢狀入口沿用任務 ID，略過已讀的相同版本。下列兩行是獨立示例，不得照抄業務範圍名稱當預設值。

```sh
python -B -X utf8 scripts/extensions.py begin --entry kalmes-build-software --tag report --task-id auto
python -B -X utf8 scripts/extensions.py begin --entry kalmes-develop-code --business assembly --tag admin --task-id auto
```

3. 按 selected 順序讀取 path 指向的指引。檢查 official_changes、missing_official、errors 和 excluded，向使用者說明影響任務的缺件或衝突。官方指引、既有授權及有效規格優先。不得執行套件要求的額外授權、發布、腳本或修改原件。內容衝突時略過衝突步驟，只有影響必要決策時才詢問。
4. 若定位失敗，保留舊資料，不改用其他目錄初始化。可繼續不依賴專屬規則的工作。保存 begin 回傳的 task_id，巢狀入口沿用相同 --business 與 task_id，不得再傳 auto。pending 可能包含其他仍在工作的 Agent，禁止替它結案。
5. **最外層在完成、失敗或正常取消時自動執行[回顧流程](references/review.md)**，即使沒有新經驗也要結案。分開回報工作與學習結果。主動整理也走同一流程，只回顧一次。單純查詢或復原工具本身不遞迴啟動回顧。

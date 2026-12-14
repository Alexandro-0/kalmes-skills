---
name: kalmes-skill-extensions
description: Use native file access to discover, remember, organize, share and restore Kalmes personal and business rules. Use at Kalmes task start and review, including 記住慣例、整理經驗、業務範圍與技能移轉. Excludes application Plugin packs.
---

# Kalmes 本機擴充與回顧

**禁止自動更新。** 平台和官方 Skills 必須各自取得使用者本次明確授權。查詢不含下載，下載不含安裝。遵循[更新授權](references/update-policy.md)。此文件位於官方管理 Skill 目錄，不在個人的 KALMES_SKILLS_HOME。

只用 Agent 內建檔案能力，以 UTF-8 讀寫及讀回確認。不得探測、安裝、要求使用者準備或執行外部工具來載入、學習、驗證或管理 Skills。不要啟動舊版 CLI、預檢或初始化命令。宿主檔案介面可使用系統原生讀寫操作。無存取權時說明缺少的能力，繼續可獨立完成的工作。

1. 根目錄依本次明示的絕對路徑、KALMES_SKILLS_HOME、~/.kalmes-skills/skills-location.json 的 root、~/Kalmes 依序定位，下接一次 skills。與官方安裝分離。位置失效、識別碼或路徑衝突時停止寫入，不能另建空白替代。首次有可保存內容才建立目錄。
2. 只用使用者明示的業務名稱或別名，不從 URL、專案 UUID、Plugin、模組、FAP 表或活動標籤猜測。未指定時只載入 personal。切換時清除前一範圍，多個範圍分開處理。業務識別不代表授權。
3. 依[原生管理](references/operations.md)選擇最新完整版本。讀取 native/personal/ 和當前 native/businesses/<業務鍵>/ 的相關主題。報表及生產日報用 report，管理頁用 admin，FAP 欄位用 fap，模組呼叫用 invoke。優先保留使用者確認的特定例外，不得用擴充取代正式需求、API 限制、活動歸屬或操作授權。
4. 巢狀入口共用外層範圍，最外層在完成、失敗或正常取消時自行執行一次[原生回顧](references/review.md)。記住偏好及主動整理亦同，單純查詢、備份、還原不遞迴啟動回顧。

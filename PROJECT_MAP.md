# Dzhanibekov 模擬器 — 專案地圖

路徑相對於本檔目錄。先按功能讀第一站，只有涉及跨模組才擴大；程式與地圖不符時以程式為準並更新。

| 功能 | 第一站 | 需要時再看 | 驗證入口 |
| --- | --- | --- | --- |
| 正式互動畫面 | `3d-model/index.html` | `3d-model/simulator-v2.js`、`3d-model/research-controls.js` | tests/test_workbench.js、browser_workbench.py |
| 瀏覽器物理核心 | `3d-model/physics-core.js` | `tests/run_core.js` | tests/test_workbench.js |
| 數值積分與觀測量 | `simulation/euler_solver.py` | `simulation/observables.py`、`tests/test_simulation.py` | unittest |
| 完整研究與簡報 | `research_report.md`、`3d-model/research/index.html` | `simulation/complete_study.py`、`tools/build_research_presentation.py`、`tools/presentation-requirements.txt` | 公開下載、PDF/PPTX 內容與離線 HTML 驗證 |
| 研究分析與圖表 | `simulation/research.py` | `simulation/observable_study.py`、`simulation/plotting.py`、`tests/test_research.py` | unittest；研究資料核對 |
| 理論與實驗 | `theory` | `experiment`、`docs` | 來源、單位與誤差審查 |
| 服務 | `deploy/dzhanibekov-simulator.service` | `index.html` | 實際 systemd WorkingDirectory |

## 部署與交付入口

目前 dzhanibekov-simulator.service 在 3d-model/ 提供靜態檔，loopback 4174，入口 https://dzhanibekov.nex11.me/。靜態修改存入該目錄即生效，驗證公開 HTML／JS 與互動；服務設定改動才重啟。庫內 service 模板與 live WorkingDirectory 不同，部署前核對。

## 最近更新

每輪修改後核對並新增一筆，最多 20 筆，最新在前；純討論與唯讀查詢不新增。

- 2026-10-28：交付下載加入內容版本參數，避免 CDN 舊快取；公開檔案依 SHA-256 驗證，無功能路徑變動。
- 2026-10-28：完成六題理論／數值研究，新增 31 頁 PPTX、PDF、網頁簡報、單檔離線 HTML、原始資料與產出腳本；正式介面加入研究下載入口。實體實驗尚未量測。
- 2026-09-29：核對功能入口、驗證與部署方式，建立精簡導航並統一 Codex 工作規則。

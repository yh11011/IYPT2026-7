# Dzhanibekov 模擬器 — 專案地圖

路徑相對於本檔目錄。先按功能讀第一站，只有涉及跨模組才擴大；程式與地圖不符時以程式為準並更新。

| 功能 | 第一站 | 需要時再看 | 驗證入口 |
| --- | --- | --- | --- |
| 正式互動畫面 | `3d-model/index.html` | `3d-model/simulator-v2.js`、`3d-model/research-controls.js` | tests/test_workbench.js、browser_workbench.py |
| 瀏覽器物理核心 | `3d-model/physics-core.js` | `tests/run_core.js` | tests/test_workbench.js |
| 數值積分與觀測量 | `simulation/euler_solver.py` | `simulation/observables.py`、`tests/test_simulation.py` | unittest |
| 研究分析與圖表 | `simulation/research.py` | `simulation/observable_study.py`、`simulation/plotting.py`、`tests/test_research.py` | unittest；研究資料核對 |
| 理論與實驗 | `theory` | `experiment`、`docs` | 來源、單位與誤差審查 |
| 服務 | `deploy/dzhanibekov-simulator.service` | `index.html` | 實際 systemd WorkingDirectory |

## 部署與交付入口

目前 dzhanibekov-simulator.service 在 3d-model/ 提供靜態檔，loopback 4174，入口 https://dzhanibekov.nex11.me/。靜態修改存入該目錄即生效，驗證公開 HTML／JS 與互動；服務設定改動才重啟。庫內 service 模板與 live WorkingDirectory 不同，部署前核對。

## 最近更新

每輪修改後核對並新增一筆，最多 20 筆，最新在前；純討論與唯讀查詢不新增。

- 2026-09-29：核對功能入口、驗證與部署方式，建立精簡導航並統一 Codex 工作規則。

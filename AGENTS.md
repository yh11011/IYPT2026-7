# Dzhanibekov 模擬器 — 專案工作守則

開工先讀同目錄的 `PROJECT_MAP.md`，依功能入口定位；共同合作方式、獨立判斷及交付規則由 `~/.codex/AGENTS.md` 管理。此檔只補充本專案規則。

## 特殊規則

- 明確區分理論預測、數值模擬及實體實驗；generated output 不得描述成實驗資料。
- 物理量標明單位、座標系、容差及 observable 定義；浮點測試用數值容差。
- 守恆量、四元數正規化、翻轉時間及自由落體變更須回歸測試。
- 沿用 vanilla HTML／JS 與 Python 模組；正式入口是 3d-model/index.html，不是根目錄舊頁。

## 驗證與交付

`python3 -m unittest discover -s tests -p "test_*.py" -v`；瀏覽器變更依 tests/test_workbench.js 與 browser_workbench.py 驗證互動。

目前 dzhanibekov-simulator.service 在 3d-model/ 提供靜態檔，loopback 4174，入口 https://dzhanibekov.nex11.me/。靜態修改存入該目錄即生效，驗證公開 HTML／JS 與互動；服務設定改動才重啟。庫內 service 模板與 live WorkingDirectory 不同，部署前核對。

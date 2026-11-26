# JsonDelta 🔀

[![Version](https://img.shields.io/badge/version-1.0.0-blue)](https://github.com/gitstq/JsonDelta/releases)
[![Python](https://img.shields.io/badge/python-3.8%2B-informational)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-0-success)](#-特性)

[简体中文](README.md) | 繁體中文 | [English](README.en.md)

**確定性的 JSON 修補程式引擎**：實作 RFC 6902（JSON Patch）與 RFC 7386（Merge Patch），
支援從兩份文件產生最小修補程式、可逆轉換、嚴格校驗與位元組級可重現的稽核報告。
**零第三方依賴，純 Python 標準函式庫，全程離線且不發送網路請求。**

## 🎉 介紹

在設定管理、API 契約測試、狀態同步與資料遷移中，我們不斷面臨同一個問題：
「把 A 變成 B，究竟改了哪些地方？」手動 diff 主觀又容易出錯，臨時拼出的腳本
則難以重現。JsonDelta 把這件事轉化為嚴謹、可驗證的工程問題：

- **一套標準**：完整實作 RFC 6902 六種操作（add / remove / replace / move /
  copy / test）與 RFC 7386 合併修補程式，並遵循 RFC 6901 JSON Pointer 定址規則；
- **確定性強**：物件鍵依字典序處理、陣列採用固定決勝規則的 LCS 對齊，相同輸入
  永遠產生逐位元組相同的修補程式，適合提交至版本庫做快照測試；
- **可逆可稽**：任何修補程式都能計算出逆向修補程式用於回滾，dry-run 可在真正
  執行前輸出 Markdown / JSON 稽核表，讓每次變更都看得見、退得回。

適用場景：設定漂移偵測、API 回應契約測試、增量狀態同步、修補程式回滾、
CI 變更關卡與程式碼審查輔助。

## ✨ 特性

- 🧩 **雙標準相容** —— 同時支援 JSON Patch（RFC 6902）與 Merge Patch（RFC 7386），並可相互轉換；
- 🔁 **可逆修補程式** —— `invert()` 為任意修補程式產生逆向修補程式，套用後精確還原原始文件；
- 🎯 **確定性 diff** —— 排序鍵搭配固定 LCS 決勝規則，輸出逐位元組可重現，杜絕隨機性；
- 🛡️ **嚴格校驗** —— 檢查操作名稱、成員、指標語法與保留字，在變更落地前先攔截錯誤；
- 📋 **稽核友善** —— dry-run 產生穩定的 Markdown / JSON 報告，可直接作為 CI 產出物；
- 🪶 **零依賴** —— 僅使用 Python 標準函式庫，除套件本身外無須安裝任何執行期套件；
- 🔒 **完全離線** —— 程式碼中沒有任何網路呼叫，敏感資料永不外傳；
- 🧪 **高覆蓋自測** —— 79 個單元測試加上 15,000 例隨機往返模糊測試全部通過。

## 🚀 快速開始

無須安裝依賴，Python 3.8+ 即可。直接下載 [`dist/`](dist/) 中的單檔 `pyz`，
或從原始碼執行：

```bash
git clone https://github.com/gitstq/JsonDelta.git
cd JsonDelta
python3 -m unittest discover -s tests -v   # 自測：79 項全部通過
python3 -m jsondelta --help                 # 檢視命令列說明
```

作為函式庫使用，三行完成「產生 → 套用 → 回滾」閉環：

```python
from jsondelta import diff, apply_patch, invert

source = {"name": "ann", "tags": ["a", "b"]}
target = {"name": "ann", "tags": ["a", "b", "c"], "active": True}

patch = diff(source, target)                       # 產生最小修補程式
assert apply_patch(source, patch) == target        # 套用後完全等於目標
assert apply_patch(target, invert(source, patch)) == source  # 逆向修補程式精確還原
```

## 📖 使用指南

### 命令列

所有子命令從檔案（或以 `-` 代表標準輸入）讀取 JSON，並輸出至標準輸出，便於管線組合。

```bash
# 1. 產生修補程式：diff <來源> <目標>
python3 -m jsondelta diff old.json new.json > patch.json

# 2. 套用修補程式：apply <文件> <修補程式>
python3 -m jsondelta apply old.json patch.json

# 3. 計算逆向修補程式
python3 -m jsondelta invert old.json patch.json > undo.json

# 4. 校驗修補程式結構
python3 -m jsondelta validate patch.json    # 輸出 ok

# 5. 試跑稽核（執行前預覽每一步）
python3 -m jsondelta report old.json patch.json --format md
python3 -m jsondelta report old.json patch.json --format json

# 6. 合併修補程式（RFC 7386）
python3 -m jsondelta merge doc.json merge.json
python3 -m jsondelta merge doc.json merge.json --diff   # 轉為 JSON Patch

# 7. 解析 JSON Pointer
python3 -m jsondelta pointer doc.json "/a/b/0"
```

### Python API

| 函式 | 用途 |
| --- | --- |
| `diff(source, target)` | 產生將 source 變成 target 的最小 RFC 6902 修補程式 |
| `apply_patch(doc, patch)` | 套用修補程式；`stop_on_error=False` 可略過失敗操作 |
| `apply_one(doc, op)` | 套用單一操作，輸入文件不被修改 |
| `invert(doc, patch)` | 計算逆向修補程式用於回滾 |
| `validate_patch(patch)` | 結構校驗，非法修補程式拋出 `PatchError` |
| `generate_merge` / `apply_merge` | RFC 7386 合併修補程式的產生與套用 |
| `merge_to_patch` | 合併修補程式轉換為等價的 JSON Patch |
| `report.dry_run` | 逐條模擬操作，回傳狀態清單 |

> **關於 Merge Patch 的限制**：RFC 7386 規定修補程式中的 `null` 代表「刪除該成員」，
> 因此無法表達「將某成員設為 null」。遇到此類目標時，`generate_merge()` 會拋出
> `MergePatchError` 並建議改用 `diff()`（RFC 6902 沒有此限制）。這是協定層級的約束，
> 而非實作缺陷。

### JSON Pointer

遵循 RFC 6901：`~1` 代表 `/`，`~0` 代表 `~`；空指標 `""` 指向整份文件；
陣列索引使用十進位數字，`-` 僅用於附加。

## 💡 設計迭代

本專案在自研過程中重點解決了四個工程難題：

1. **確定性**：字典迭代順序與集合差異運算預設不穩定。實作中對所有鍵明確排序，
   並為陣列 LCS 定義「相等時優先從來源刪除」的固定決勝規則，保證修補程式可重現。
2. **可逆性**：樸素逆向修補程式只做操作反轉，遇到「移動到已存在的位置」會遺失被覆蓋的
   原值。改為在重放時擷取每個操作執行前的狀態，按分組產生逆向操作序列，覆蓋值得以還原。
3. **協定邊界**：RFC 7386 的 `null` 語意與「設為 null」存在根本衝突。選擇明確報錯
   並引導使用者使用 RFC 6902，而不是默默產出錯誤修補程式 —— 寧可拒絕，不可欺騙。
4. **可觀測性**：把 dry-run 抽象為獨立報告層，輸出不含時間戳記與主機路徑，相同輸入
   的報告逐位元組一致，可直接納入版本庫與 CI 關卡。

差異化優勢：與既有文字 unified-diff 工具不同，JsonDelta 面向 **結構化 JSON 文件**，
理解物件成員與陣列語意，提供標準相容的可逆修補程式與協定轉換能力。

## 📦 打包部署

使用內建腳本產生可重現的發布產出物：

```bash
python3 scripts/build.py
# 產出物位於 dist/：
#   jsondelta-1.0.0-py3-none-any.whl   純 Python wheel
#   jsondelta-1.0.0.pyz                單檔可執行程式
#   jsondelta-1.0.0-src.zip            原始碼封存檔
#   SHA256SUMS                         校驗和
sha256sum -c dist/SHA256SUMS           # 校驗完整性
```

安裝與執行：

```bash
pip install dist/jsondelta-1.0.0-py3-none-any.whl
jsondelta --help

# 或使用單檔 pyz（無須安裝）
python3 dist/jsondelta-1.0.0.pyz --help
```

## 🤝 貢獻

歡迎提交 Issue 與 Pull Request！參與前請閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)。
本專案堅守三條硬指標：**零第三方依賴**、**確定性輸出**、**完全離線**。
提交訊息遵循 Angular 規範（`feat` / `fix` / `docs` / `refactor` / `test` / `chore`）。

## 📄 授權

本專案基於 [MIT License](LICENSE) 開源，可自由用於商業與私人專案。

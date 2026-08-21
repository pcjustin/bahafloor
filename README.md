# bahafloor

把巴哈姆特（forum.gamer.com.tw）討論串的每一樓抓下來存成 JSONL，一樓一行。

原本是為了影音視聽板每年的有線耳機／前端普查文寫的 —— 參加者各自回文，一
人一樓列出自己的器材。但抓取本身不綁定特定討論串，任何巴哈的文都能抓。內文
以原始 HTML 存放，所以普查格式年年改也不用動程式。

分成三個步驟，每一步的產出都是 JSONL，可以單獨檢查：

```
parse.py    網址          ->  posts.jsonl   每樓一筆，內文是原始 HTML
extract.py  設定檔        ->  gear.jsonl    每件器材一筆，已正規化
report.py   gear.jsonl    ->  純文字排行榜
```

換一串討論串只需要新增一個設定檔，程式不用動。

## 安裝

先裝 [uv](https://docs.astral.sh/uv/)。

macOS 和 Linux：

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows（PowerShell）：

```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

然後在這個目錄下建立環境、安裝唯一的相依套件：

```
uv venv
uv pip install beautifulsoup4
```

`uv venv` 會在這裡建一個 `.venv` 目錄，機器上沒有合適的 Python 的話它會自己
下載一份。下面的 `uv run` 會自動找到它，不需要 activate。

## 抓取

```
uv run parse.py "https://forum.gamer.com.tw/C.php?bsn=60535&snA=28366" > posts.jsonl
```

Windows、macOS、Linux 指令完全相同。Windows 請用 PowerShell 而不是
`cmd.exe`，`cmd.exe` 的重導向會把 UTF-8 輸出弄壞。

**網址一定要加引號**，否則 shell 會在 `&` 把指令切斷。

網址只需要帶 `bsn` 和 `snA` 兩個參數；帶 `page` 也沒關係，程式一律從第一頁
抓到最後一頁。不給參數的話會用 2026 年那串當預設。

進度訊息走 stderr，資料走 stdout，所以 `> posts.jsonl` 拿到的是乾淨的 JSONL。

### 快取

原始 HTML 會存成 `cache/{bsn}_{snA}_p{page}.html` 並在之後的執行中重複使用，
所以重跑不會再打站上。要重抓某一頁就把對應的快取檔刪掉。新抓的頁面之間會間
隔一秒。

### 輸出欄位

| 欄位 | 說明 |
| --- | --- |
| `floor` | 樓層 |
| `username` | 顯示名稱 |
| `userid` | 巴哈帳號 |
| `html` | 該樓內文的原始 HTML |

`html` 刻意不解析。普查是人手寫的，排版本身就帶訊息 —— 例如賣掉的器材會用
`<strike>` 劃掉 —— 所以怎麼解讀交給下一個步驟。

被刪除的樓不會出現在輸出裡，樓層編號因此不連續。

## 解析器材

普查格式每年都在改，所以「怎麼解讀」寫在 `formats/` 底下的設定檔裡，一串一
個，而不是寫死在程式裡。

```
uv run extract.py formats/28366.json posts.jsonl > gear.jsonl
```

每一件器材輸出一筆：

```
{"floor": 2, "userid": "HaHa7km", "username": "流動廁所",
 "category": "耳罩", "brand": "FOSTEX", "model": "TH900mkII"}
```

### 診斷模式

調設定檔時用的三個工具，都不會產生 `gear.jsonl`，只印診斷結果：

| 指令 | 用途 | 對應步驟 |
| --- | --- | --- |
| `extract.py <設定檔> posts.jsonl` | stderr 印出筆數和分類分布，`null` 偏高代表分類還沒收乾淨 | 步驟三 |
| `extract.py <設定檔> posts.jsonl --headings` | 列出被略過的短行，從中挑出漏掉的分類標題 | 步驟三 |
| `extract.py <設定檔> posts.jsonl --brands` | 列出拼法相近但尚未合併的品牌，附型號供判斷，並印出可貼上的 JSON | 步驟四 |
| `extract.py <設定檔> posts.jsonl --prefixes` | 列出可能被省略的型號前綴，附長短型號配對供判斷 | 步驟五 |

## 新增一串討論串

`formats/TEMPLATE.json` 是範本，裡面填的不是空值，而是歷年最常見的寫法，通
常直接拿去跑就有七八成正確，再依實際情況增刪即可。

### 步驟一：複製範本

```
cp formats/TEMPLATE.json formats/28366.json
```

檔名用該串的 `snA`，之後才知道哪個設定檔對應哪串。

### 步驟二：抓下來並讀第一樓

```
uv run parse.py "https://forum.gamer.com.tw/C.php?bsn=60535&snA=28366" > posts.jsonl
```

第一樓通常就寫著這屆的填寫格式和範例。把裡面要求的欄位依序填進 `fields`。

例如原PO 要求 `品牌,型號`：

```json
"fields": ["brand", "model"]
```

要求 `___(品牌)___, ___(完整型號)___, ___(單體類型)___, ___(歐姆)___`：

```json
"fields": ["brand", "model", "driver", "impedance"]
```

欄位名稱自己取，會原樣變成輸出 JSON 的 key。

### 步驟三：對照分類標題

`categories` 是「你要的正規名稱」對應到「大家實際會亂寫的各種寫法」。跑一次
就好，分類分布會印在 stderr：

```
$ uv run extract.py formats/28366.json posts.jsonl > gear.jsonl
3721 records   耳罩 1590  耳塞 1048  前端 1034  null 49
```

`null` 太多就代表還有標題寫法沒收進 `categories`。要知道漏了哪些，加
`--headings`，它會列出被略過的短行：

```
$ uv run extract.py formats/28366.json posts.jsonl --headings
   3  無
   2  耳機
   1  耳罩式耳機
   1  大耳
```

從裡面挑出真的是分類標題的補進 `categories`，其餘忽略。把缺的補進去再跑一次，直
到 `None` 降到你能接受的程度。上面這串剩下的 49 筆來自兩個根本沒寫分類標題
的人，補不了，只能留著。

如果這串只普查一種器材（例如 2024 年只查耳罩），就不需要 `categories`，改成：

```json
"categories": {},
"default_category": "耳罩"
```

### 步驟四：整理品牌別名

大小寫、空格、連字號、`mkII` 對 `mk2` 這類差異程式會自動收斂，不用管。需要
手動處理的是「同一個品牌的不同叫法」，寫進 `brand_aliases`：

```json
"brand_aliases": {
  "MOONDROP": ["水月雨"],
  "Chord Electronics": ["Chord"]
}
```

左邊是你要的正式名稱，右邊列出要併進來的寫法。

不用自己從幾百個品牌裡大海撈針，加 `--brands` 會把「拼法很像、但還沒合併」
的組合挑出來，並附上各自的型號當判斷依據：

```
$ uv run extract.py formats/28366.json posts.jsonl --brands
AKG  例如 K812 斯產, K240 Monitor 奧產
    <- KG (2)  例如 Dynalo mkii, CFA-electrostatic
Technics  例如 SL-1200MK7, EAH-TZ700
    <- Rose technics (3)  例如 RZ-550, QT9MK2S
Sennheiser  例如 HD800, HD600
    <- Senheisser (3)  例如 HD650, HD600
```

**型號才是判斷依據，不是品牌拼法。** 上面三組裡只有第三組該合併：

* `KG` 的型號是 `Dynalo mkii`、`CFA-electrostatic` —— 那是 DIY 擴大機線路，
  跟 AKG 無關。
* `Rose technics` 的型號是 `RZ-550`，跟松下 `Technics` 的 `SL-1200MK7` 是完
  全不同的產品線。
* `Senheisser` 的型號是 `HD650`、`HD600`，跟 Sennheiser 一模一樣，確定是拼
  錯。

型號看不出來的（例如只有一筆、型號也陌生），拿型號去搜尋一下就知道是哪家。

指令最後會印出可以直接貼進設定檔的 JSON，**刪掉你判斷為誤判的那幾行**再貼。
注意那段 JSON 只包含這次的新提議，**不含設定檔裡已經有的別名** —— 要合併進
去，不要整段覆蓋，否則之前建好的會消失：

```
  "brand_aliases": {
    "AKG": ["KG"],
    "Sennheiser": ["Senheisser"]
  }
```

每補一輪就重跑一次，直到剩下的提議全是誤判為止。

**最後一定要用人眼掃一遍品牌榜**，因為 `--brands` 只比對「冷門對常見」，兩邊
都常見的漏合併它抓不到 —— 例如 `Meze`（16 筆）和 `Meze Audio`（9 筆）就不會
被提議：

```
uv run report.py gear.jsonl 60
```

這一步**不要想自動化**。用字串包含關係去猜會出事 —— `Hifiman` 裡面有
`ifi`、`Violectric` 裡面有 `TRI`、`Rose technics` 裡面有 `Technics`，全都是
不同品牌。

### 步驟五：還原被省略的型號前綴

很多人打型號會省掉品牌前綴，寫 `ADX5000` 而不是 `ATH-ADX5000`。把該品牌的
常見前綴列進 `model_prefixes`，程式會自動還原：

```json
"model_prefixes": {
  "Audio-Technica": ["ATH"],
  "Sony": ["MDR", "NW", "IER", "XBA"]
}
```

加 `--prefixes` 就會把同品牌下一長一短、尾巴相同的型號配對挑出來：

```
$ uv run extract.py formats/28366.json posts.jsonl --prefixes
Denon
    <- AH  例如 AH-D9200 對上 d9200
LUXMAN
    <- DA06  例如 DA06+P750U MKII 對上 P-750u MK2
Sony
    <- M  例如 MDR-Z7 對上 DR-Z7
```

一樣**看配對內容決定**，不要照單全收：

* `AH-D9200` 對上 `d9200` —— 同一支，`AH` 是真前綴，收下。
* `DA06+P750U MKII` 對上 `P-750u MK2` —— 那個人把兩件器材寫在同一行，不是前
  綴。
* `MDR-Z7` 對上 `DR-Z7` —— 少打一個字母的拼字錯誤，不是前綴。

最後一樣會印出可貼上的 JSON，刪掉誤判再貼，並且同樣**只含新提議**，要合併進
既有設定而不是覆蓋。細節和安全機制見下面的〈品牌與型號正規化〉。

### 步驟六：排除不是答案的樓

第一樓（規則說明）一定要排除。另外常見的還有：

* 原PO 最後的收尾公告
* 討論規則、提案改格式的樓

```json
"exclude_floors": [1, 332]
```

漏掉的話這些樓的內容會被當成器材混進統計。

### 共用詞彙

品牌別名和型號前綴是「詞彙」，不隨年份改變；分類標題、欄位數、要排除的樓層才
是「格式」，每串都不同。所以詞彙放在 `formats/shared.json`，每個討論串的設定
檔用 `extends` 繼承：

```json
{
  "url": "https://forum.gamer.com.tw/C.php?bsn=60535&snA=24202",
  "extends": "shared.json",
  "fields": ["brand", "model", "driver", "impedance"],
  "default_category": "耳罩"
}
```

好處有兩個。一是別名只維護一份，2024 那串發現的拼字錯誤，2025 和 2026 自動
受惠。二是**品牌名稱跨年一致** —— 沒有共用詞彙時，程式取的是「該串裡出現最
多的寫法」，所以 2024 會叫 `SONY`、2026 會叫 `Sony`，三年的資料就併不起來。
在 `shared.json` 裡列出正式名稱（別名留空陣列也行）就能釘住寫法：

```json
"brand_aliases": {
  "Sony": [],
  "MOONDROP": ["水月雨", "Moondorp"]
}
```

繼承是合併，不是覆蓋：同一個品牌在兩邊都有別名時取聯集，討論串自己的設定不會
被共用檔蓋掉。

### 設定檔各欄位

| 鍵 | 說明 |
| --- | --- |
| `url` | 該串網址，純粹備忘用，程式不會讀 |
| `extends` | 要繼承的共用詞彙檔，相對於 `formats/` |
| `title` | 該串的簡短描述，備忘用 |
| `fields` | 欄位名稱，依原PO 要求的順序排列 |
| `categories` | 正規分類名稱 → 大家實際寫的各種標題 |
| `default_category` | 只普查單一種器材時使用；有 `categories` 時填 `null` |
| `brand_aliases` | 正式品牌名稱 → 要併進來的其他寫法 |
| `model_prefixes` | 品牌 → 型號常見前綴，用來還原被省略的前綴 |
| `space_separator` | 是否允許用空白當分隔符，預設 `false`，見下 |
| `exclude_floors` | 不是答案的樓層，例如規則說明和收尾公告 |

### 解析規則

`,`、`，`、`、` 都當作欄位分隔符。

一行的分隔符比 `fields` 多時，多出來的留在最後一欄，所以型號裡本身含逗號不
會被切壞。

有些人不寫逗號，直接寫 `Fiio ka13`。把 `space_separator` 設成 `true` 就會在
找不到逗號時退而用空白切，並且只切含有英數字的行，中文整句不會被誤判。

**這個選項要逐串驗證再開。** 2026 那串開了之後多撿回 70 筆真資料；但 2024
那串開了會多出 182 筆垃圾，因為那串的心得和器材混在同一行。開之前先比較開關
前後的筆數，再抽樣看新增的內容。

完全沒有分隔符（或沒開 `space_separator`）的行視為閒聊直接略過 —— 夾在器材清單之間的心得就是這樣被濾掉
的。

`<strike>` 裡的文字會保留並標上 `"struck": true`，不會丟掉。因為有人用劃掉
表示賣掉了，也有人用來表示提案作廢。要怎麼解讀由你決定。

沒寫分類標題就直接列器材的人，`category` 會是 `null`，程式不猜。

### 品牌與型號正規化

品牌和型號會先做機械性收斂：轉小寫、去掉空格與標點、`mkII`／`markII` 一律當
作 `mk2`。收斂後同一組的多種寫法，取出現次數最多的那個當代表 —— 所以
`SONY`（151 次）和 `Sony`（155 次）會統一成 `Sony`。

型號的收斂限定在同品牌之內，不會跨品牌誤併。

被改寫過的筆數會保留原始值在 `brand_raw` 和 `model_raw`，沒被改寫的就沒有這
兩個欄位，方便回頭追。

很多人打型號會省略品牌前綴，寫 `ADX5000` 而不是 `ATH-ADX5000`。把前綴列在
`model_prefixes` 就能還原：

```json
"model_prefixes": {
  "Audio-Technica": ["ATH"],
  "Sony": ["MDR", "NW", "IER", "XBA"]
}
```

只有**唯一解**才會還原。Sony 同時有 `MDR-Z1R` 和 `IER-Z1R`，所以有人只寫
`Z1R` 時程式不猜，維持原樣。

機械性收斂處理不了的（`水月雨` 和 `MOONDROP`、`Chord` 和 `Chord
Electronics`）靠設定檔的 `brand_aliases`。以 2026 那串為例，692 個原始品牌字
串經機械收斂降到 507，再套別名表降到 468。

## 產生統計報表

```
uv run report.py gear.jsonl 20
```

第二個參數是每張榜要列幾名，預設 20。輸出是純文字，欄位以顯示寬度對齊，中文
不會跑掉：

```
參與人數 317    器材筆數 3721    平均每人 11.7 件

分類分布
    1. 耳罩    1590   42.7%
    2. 耳塞    1048   28.2%
    3. 前端    1034   27.8%

============================================================
耳罩    1590 件    821 種    113 個品牌
============================================================

型號
    1. Sony MDR-Z1R                  35    2.2%
    2. Sennheiser HD800s             23    1.4%
```

每個分類各出型號榜和品牌榜。百分比的分母是該分類的總件數。

## 測試

```
uv run tests.py
```

驗證網址解析、已知樓層的欄位內容、設定檔載入、欄位切分和分類追蹤。

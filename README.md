# 我的漢堡研究所

使用 Python 標準函式庫提供的本機網頁版漢堡自訂器。可搜尋食材、加入／移除食材、以食材插畫堆疊預覽，也可輸入清單以外的自訂食材。

可以為漢堡命名並投稿到排行榜，排行榜會依讚數排序。投稿與按讚紀錄保存在專案內的 `burger_rankings.sqlite3`，關閉再啟動程式仍會保留；同一瀏覽器每份投稿只能按讚一次。

## 啟動

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

接著用瀏覽器開啟 http://127.0.0.1:8000 。不需要安裝第三方套件。

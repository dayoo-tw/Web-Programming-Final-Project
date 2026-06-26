# ConsultLink 顧問媒合平台

這是「網頁程式設計」期末專題用的 Consultant 媒合平台，具備前端、後端 API 與 SQL 資料庫。

## 專題重點

- 三種登入角色設計：客戶、顧問、管理員
- Python 後端 API：`app.py`
- SQLite SQL 資料庫：`data/consultlink.db`
- SQL schema 檔案：`schema.sql`
- 初始資料檔案：`seed.sql`
- 功能包含 AI 顧問配對、預約付款流程、顧問後台、管理員報表、使用者管理、全站搜尋、自動郵件排程資料表

## 啟動方式

建議使用 Codex 內建 Python：

```bash
/Users/dayoo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 app.py
```

如果本機 Python 可用，也可以執行：

```bash
python3 app.py
```

啟動後開啟：

```text
http://127.0.0.1:8000
```

## 展示帳號

- 客戶：`client@consultlink.demo`
- 顧問：`strategy@consultlink.demo`
- 管理員：`admin@consultlink.demo`

登入資料由 `seed.sql` 寫入 SQL 的 `users` 資料表，密碼以 SHA-256 雜湊存放，前端送出帳號、密碼與角色後由 `/api/login` 在後端驗證。

展示密碼：

- 客戶：`client123`
- 顧問：`consultant123`
- 管理員：`admin123`

## API 範例

- `GET /api/consultants`：顧問列表
- `POST /api/login`：帳號、密碼與角色登入
- `POST /api/ai-match`：AI 顧問配對
- `POST /api/bookings`：建立預約並寫入 SQL
- `GET /api/consultant-dashboard/1`：顧問後台
- `GET /api/admin/stats`：管理員報表
- `GET /api/admin/users`：使用者管理
- `GET /api/search?q=行銷`：全站搜尋

## 報告建議流程

1. 首頁說明平台定位與三種角色。
2. 客戶端輸入需求，展示 AI 配對推薦。
3. 建立預約，說明資料寫入 `bookings` 與 `email_jobs`。
4. 切到顧問後台，展示接案與收益。
5. 切到管理員後台，展示報表、使用者管理、郵件排程與搜尋。

# CGU LostFound+｜前台／後台分離 Flask 專案

這是長庚大學失物招領系統課堂原型，沿用 W1–W3 的 FR-01～FR-06 流程。前台與管理後台是 **兩個獨立 Flask 應用**，共用 `models.py` 與同一資料庫。前台沒有管理員連結，管理操作只能在後台登入後執行。

## Windows VS Code 本機執行

1. 用 VS Code 開啟本資料夾，選 Terminal → New Terminal。
2. 安裝依賴：`py -m pip install -r requirements.txt`
3. **同一個 PowerShell 終端機**設定環境變數（範例值請自行更換）：

   ```powershell
   $env:SECRET_KEY="請自行輸入至少32字元隨機金鑰"
   $env:ADMIN_PASSWORD="請自行輸入強密碼"
   py app.py
   ```

4. 開啟 **第二個** PowerShell 終端機，重新設定相同的金鑰和管理員密碼後啟動：

   ```powershell
   $env:SECRET_KEY="請輸入與前台相同的金鑰"
   $env:ADMIN_PASSWORD="請輸入與上述相同的密碼"
   py admin_app.py
   ```

5. 前台：<http://127.0.0.1:5000>；後台：<http://127.0.0.1:5001>。管理後台登入後，可審核拾獲與認領申請。

在 PowerShell 可用以下命令產生金鑰：`py -c "import secrets; print(secrets.token_urlsafe(48))"`。

**注意**：需要啟動兩個程式／終端機；`localhost` 與 `127.0.0.1` 擇一使用即可。兩個埠共享主機網域 Cookie 命名空間，因此系統設定了不同 Session Cookie 名稱。

## 測試步驟

1. 前台 `/register` 新增拾獲物品，照片須為 5 MB 以下 JPG/PNG/WEBP。
2. 前台公告頁不應出現待審核物品；後台登入後按「核可公告」。
3. 重新整理前台，確認物品已公告，依類別／地點／日期搜尋。
4. 前台提交兩項不同特徵的認領申請；系統不允許第二筆同時審核中的認領。
5. 後台核准後狀態為「待取回」，再按「確認已領取」才變「已認領」。
6. 後台使用「逾期檢查」測試 30 天提案；通知只會進入模擬佇列，**不會真的寄 Email**。

## GitHub 上傳與正式部署架構

GitHub **不是網站主機**，只儲存程式碼。若要給外校／外網的人使用，需將兩個應用部署成兩個服務（或反向代理到兩個子網域）：

| 服務 | Python Web 服務啟動指令 | 公開路徑 |
|---|---|---|
| 前台服務 | `gunicorn app:app --bind 0.0.0.0:$PORT` | 例如 `https://lostfound.example.org` |
| 後台服務 | `gunicorn admin_app:app --bind 0.0.0.0:$PORT` | 例如 `https://admin-lostfound.example.org` |

雲端平台可以是 Render、Railway 或其他支援 Python WSGI 的主機；**方案限制和費用以部署當時為準**。兩個服務都要設定 `SECRET_KEY`、同一個 `DATABASE_URL`；後台另需 `ADMIN_PASSWORD`。生產環境將 `COOKIE_SECURE=1` 並啟用 HTTPS。將 `DATABASE_URL` 指向 **同一個持久化 PostgreSQL**（已支援 psycopg）；勿把免費主機上的暫存 SQLite 當成永久資料庫。

**照片也需要持久儲存**。本課堂版本用本機 `UPLOAD_DIR`。若兩服務部署於不同主機，請配置兩個服務都能讀寫的持久化共享儲存（支援共享卷的部署環境）；一般雲端 web 服務不一定提供共享磁碟。更建議正式版改成 S3／Cloudinary 等物件儲存，並實作存取驗證、容量與備份策略。**未設定共享儲存前，請勿宣稱這個 ZIP 可直接分別部署兩台主機並正常共享照片。**

### 安全性與課堂原型限制

- `.gitignore` 排除了 `.env`、資料庫、上傳物品照片；不要上傳真實個資、金鑰及密碼。
- 後台密碼由環境變數指定，支援基本登入保護、登入速率限制、CSRF 防護；**尚無個別管理員帳號、稽核日誌、完整身分／權限治理**。
- 前台尚未實作校內 SSO 登入，因此目前登記及認領身份並未驗證；若要真實公開提供服務，**必須先整合身分認證、反垃圾機制、個資規範、存取紀錄與審核安全控管**。
- 前台照片使用 CSS 視覺模糊，**不等於保護照片原圖**。正式版應在伺服器產生真正模糊的縮圖、保護原始照片。
- 通知是資料庫內的示範通知佇列，未接 Email。逾期檢查目前需管理員手動按下；正式版需設置排程器。
- 30 天逾期、延長 15 天與並行認領限制都屬課堂 **提案、待生輔組確認**。
- `db.create_all()` 僅用於課堂原型，正式上線前需要資料庫遷移工具與備份流程。
- 生產平台務必使用 WSGI 服務（如 Gunicorn），不要開啟 Flask `debug`。

## 舊資料相容

如果你原本已有 `CGU_LostFound/lostfound.db`，請在**停止兩個 Flask 程式後**先備份舊檔，再複製到新資料夾同名位置；本版本沿用原本資料表與主要欄位。若資料庫實際位於舊專案 `instance/`，請找出真正的檔案路徑再複製。

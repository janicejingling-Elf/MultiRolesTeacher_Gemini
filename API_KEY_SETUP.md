# Gemini API Key 安全設定方式

請不要把 Gemini API key 直接寫在 `app.py` 裡，也不要把真正的金鑰提交到 Git。

## 本機開發設定

1. 在專案根目錄複製 `.env.example`，並命名為 `.env`。
2. 打開 `.env`，填入你的 Gemini API key：

```env
GEMINI_API_KEY=你的真實_API_KEY
```

3. 啟動 Streamlit：

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

`app.py` 會透過 `load_dotenv()` 自動讀取 `.env`，再用 `os.environ.get("GEMINI_API_KEY")` 取得金鑰。

## 安全原則

- `.env` 已加入 `.gitignore`，不會被 Git 追蹤。
- `.env.example` 只放範例格式，可以安全提交。
- 如果沒有設定 `.env`，網頁側邊欄會提供密碼輸入框，輸入內容不會寫入程式碼。
- 若不小心把 API key 貼到公開地方，請立刻到 Google AI Studio 重新產生金鑰，並停用舊金鑰。

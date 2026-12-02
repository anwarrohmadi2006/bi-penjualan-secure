# Dashboard Penjualan — Arsitektur BI Kimball Aman

Pipeline: **Google Sheets (Restricted)** → **Google Apps Script (`clasp`, Batch ETL + `doPost` API)** → **Streamlit Community Cloud (Secrets + Login Gate)**.

## 1. Unggah Data ke Google Drive (Privat)
1. Upload file `13. Data Penjualan (Latihan).xlsx` ke Google Drive.
2. Buka dengan **Google Sheets** → **File → Simpan sebagai Google Sheets**.
3. Pastikan izin berbagi tetap **Restricted** (hanya kamu yang bisa akses).
4. Salin **Spreadsheet ID** dari URL (`https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit`).

## 2. Setup Apps Script dengan `clasp`
1. Aktifkan **Google Apps Script API** di https://script.google.com/home/usersettings.
2. Install & login `clasp`:
   ```powershell
   npm install -g @google/clasp
   clasp login
   ```
3. Masuk ke folder `gas/` lalu buat script yang terikat ke Spreadsheet kamu:
   ```powershell
   cd gas
   clasp create --type sheets --title "BI Penjualan Kimball" --parentId "<SPREADSHEET_ID>"
   clasp push
   ```
4. Buka Apps Script di browser (`clasp open`):
   - Masuk ke **Project Settings → Script Properties** → tambahkan key `API_TOKEN` dengan token acak yang kuat.
   - Jalankan fungsi `runKimballETL` sekali untuk membuat tab `FACT_PENJUALAN_MART`, `QUARANTINE`, dan `META_SYNC`.
   - (Opsional) Buat **Trigger** time-driven tiap 15–30 menit untuk `runKimballETL`.
   - Klik **Deploy → New deployment → Web app**:
     - **Execute as**: `Me`
     - **Who has access**: `Anyone`
     - Salin **Web app URL** (`https://script.google.com/macros/s/.../exec`).

## 3. Deploy ke Streamlit Community Cloud
1. Push folder `bi-penjualan-secure` ke repository GitHub (tanpa file Excel & tanpa `secrets.toml`).
2. Deploy di https://share.streamlit.io/ dengan Main file `app.py`.
3. Di menu **Settings → Secrets**, isi:
   ```toml
   API_URL = "https://script.google.com/macros/s/.../exec"
   API_TOKEN = "token-yang-sama-dengan-script-properties"
   APP_PASSWORD = "password-login-dashboard"
   ```

# ShopSaathi AI

A multilingual digital khata assistant for small shopkeepers. This starter version includes a Streamlit dashboard, SQLite customer ledger, manual entries, Gemini-powered text/audio transaction extraction, notebook image scanning, customer balances, basic trust score, reminders, reports, and CSV export.

## 1. Requirements
- Windows 10/11
- Python 3.10 or newer (Python 3.11 or 3.12 recommended)
- VS Code (recommended)
- Internet connection for Gemini and text-to-speech

## 2. Setup on Windows
Open this folder in VS Code. Select **Terminal > New Terminal** and run:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use Command Prompt terminal and run:
```cmd
venv\Scripts\activate.bat
```

## 3. Add your Gemini API key
1. Visit https://aistudio.google.com/
2. Create an API key.
3. Copy `.env.example` and rename the copy to `.env`.
4. Open `.env` and replace the placeholder:
   `GEMINI_API_KEY=your_real_key_here`
5. Keep `.env private. Never upload it to GitHub or share it.

You can run the manual khata features without a Gemini key. AI voice/text extraction and notebook scanning require the key.

## 4. Run the app
```powershell
streamlit run app.py
```
Streamlit will open a local browser tab. If it does not, copy the Local URL shown in the terminal (usually http://localhost:8501).

## 5. Test it
- Open **Dashboard** and click **Load demo data** in the sidebar.
- Open **Customers** and inspect balances.
- Open **Voice Assistant**, type: `Ramu took 2 kg rice, 120 pending`.
- Check the editable table carefully, then click **Confirm and Save**.
- Try a payment sentence: `Ramu paid 50`.
- Open **Scan Notebook** and upload a clear photo of sample ledger writing.
- Open **Reports** to see charts and download a CSV.

## 6. Important notes
- The Trust Score in this starter project is a transparent rule-based repayment ratio, not a trained machine-learning prediction.
- The app asks the shopkeeper to confirm AI-extracted entries before saving.
- Audio recognition is handled by Gemini. If your audio format is unsupported, record again or use typed input.
- The WhatsApp link opens a message draft; it does not send automatically.
- The UPI QR/payment flow should be tested with your own verified UPI ID before any real use. Do not treat a generated QR as proof of payment.
- This is a prototype. Add authentication, backups, encryption, consent, and stronger validation before storing real customer data.

## 7. Folder contents
- `app.py`: Streamlit user interface
- `ai.py`: Gemini AI functions
- `db.py`: SQLite database functions
- `sample_data.py`: optional demo data loader
- `requirements.txt`: Python packages
- `.env.example`: API key template

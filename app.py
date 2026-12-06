import os
import urllib.parse
from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS
from io import BytesIO
import qrcode

from db import (
    init_db, add_customer, get_customers, get_transactions, save_transactions,
    get_customer_balance, get_summary, get_customer_history
)
from ai import extract_transactions, answer_question, scan_notebook

load_dotenv()
st.set_page_config(page_title="ShopSaathi AI", page_icon="🛍️", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1200px;}
[data-testid="stMetric"] {background:#f5f8ff; padding:14px; border-radius:12px;}
</style>
""", unsafe_allow_html=True)

init_db()

st.sidebar.title("🛍️ ShopSaathi AI")
st.sidebar.caption("Just Talk. ShopSaathi Manages Your Khata.")
language = st.sidebar.selectbox("Preferred language", ["English", "తెలుగు", "हिन्दी"])
upi_id = st.sidebar.text_input("Your UPI ID (optional)", placeholder="yourname@upi")
shop_name = st.sidebar.text_input("Shop name", "My Shop")
st.sidebar.info("Demo mode works without a Gemini API key. AI features need your key in the .env file.")

pages = ["Dashboard", "Add Transaction", "Customers", "Voice Assistant", "Scan Notebook", "Ask Your Khata", "Reports"]
page = st.sidebar.radio("Navigation", pages)

def money(value):
    return f"₹{float(value):,.2f}"

def make_speech(text, lang):
    codes = {"English": "en", "తెలుగు": "te", "हिन्दी": "hi"}
    try:
        audio = BytesIO()
        gTTS(text=text, lang=codes.get(lang, "en")).write_to_fp(audio)
        audio.seek(0)
        st.audio(audio, format="audio/mp3")
    except Exception as exc:
        st.warning(f"Voice playback could not be created: {exc}")

def show_confirmation(records):
    if not records:
        st.info("No transaction details were extracted.")
        return
    df = pd.DataFrame(records)
    for col, default in [("customer", ""), ("item", ""), ("quantity", 1), ("amount", 0), ("type", "credit"), ("notes", "")]:
        if col not in df.columns:
            df[col] = default
    df = df[["customer", "item", "quantity", "amount", "type", "notes"]]
    edited = st.data_editor(
        df, num_rows="dynamic", use_container_width=True,
        column_config={
            "type": st.column_config.SelectboxColumn("type", options=["credit", "payment"]),
            "quantity": st.column_config.NumberColumn("quantity", min_value=0.0),
            "amount": st.column_config.NumberColumn("amount", min_value=0.0)
        }
    )
    if st.button("✅ Confirm and Save", type="primary"):
        valid = edited.dropna(subset=["customer"])
        valid = valid[valid["customer"].astype(str).str.strip() != ""]
        if valid.empty:
            st.error("Please enter at least one customer name.")
        else:
            save_transactions(valid.to_dict("records"))
            st.success(f"Saved {len(valid)} transaction(s).")
            st.rerun()

if page == "Dashboard":
    st.title(f"Welcome to {shop_name} 👋")
    st.write("A simple digital khata for small shops.")
    summary = get_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Customers", summary["customers"])
    c2.metric("Credit given", money(summary["credit"]))
    c3.metric("Payments received", money(summary["payments"]))
    c4.metric("Pending amount", money(summary["pending"]))
    st.subheader("Recent transactions")
    tx = get_transactions()
    if tx.empty:
        st.info("No transactions yet. Add a transaction or load demo data from the sidebar.")
    else:
        st.dataframe(tx.head(10), use_container_width=True, hide_index=True)
    st.subheader("Quick start")
    st.write("1. Add a customer transaction.  2. Confirm the details.  3. Check the pending balance.")

    if st.sidebar.button("Load demo data"):
        demo = [
            {"customer":"Ramu","item":"Rice","quantity":2,"amount":120,"type":"credit","notes":"Demo entry"},
            {"customer":"Suresh","item":"Oil","quantity":1,"amount":150,"type":"credit","notes":"Demo entry"},
            {"customer":"Ramu","item":"Payment","quantity":1,"amount":50,"type":"payment","notes":"Demo payment"},
        ]
        save_transactions(demo)
        st.sidebar.success("Demo data loaded.")
        st.rerun()

elif page == "Add Transaction":
    st.title("➕ Add Transaction")
    st.write("Enter a purchase on credit or a payment received.")
    with st.form("manual_tx"):
        customer = st.text_input("Customer name")
        item = st.text_input("Item / description", "Groceries")
        quantity = st.number_input("Quantity", min_value=0.0, value=1.0)
        amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0)
        tx_type = st.selectbox("Transaction type", ["credit", "payment"])
        notes = st.text_input("Notes (optional)")
        submitted = st.form_submit_button("Save transaction", type="primary")
    if submitted:
        if not customer.strip() or amount <= 0:
            st.error("Enter a customer name and an amount greater than zero.")
        else:
            save_transactions([{"customer":customer,"item":item,"quantity":quantity,"amount":amount,"type":tx_type,"notes":notes}])
            st.success("Transaction saved.")
            st.rerun()

elif page == "Customers":
    st.title("👥 Customers")
    with st.expander("Add a new customer"):
        with st.form("new_customer"):
            name = st.text_input("Customer name")
            phone = st.text_input("Mobile number (optional)")
            if st.form_submit_button("Add customer"):
                if name.strip():
                    add_customer(name.strip(), phone.strip())
                    st.success("Customer added.")
                    st.rerun()
                else:
                    st.error("Please enter a name.")
    customers = get_customers()
    if customers.empty:
        st.info("Customers will appear here after you add transactions or customers.")
    else:
        rows = []
        for _, row in customers.iterrows():
            bal = get_customer_balance(row["name"])
            history = get_customer_history(row["name"])
            credits = history.loc[history["type"] == "credit", "amount"].sum() if not history.empty else 0
            payments = history.loc[history["type"] == "payment", "amount"].sum() if not history.empty else 0
            # Transparent rule-based score: repayment ratio, with a neutral score for new customers.
            score = 50 if credits == 0 else max(0, min(100, round((payments / credits) * 100)))
            label = "🟢 Trusted" if score >= 75 else ("🟡 Watch" if score >= 40 else "🔴 Risky")
            rows.append({"Customer":row["name"],"Phone":row["phone"],"Pending":money(bal),"Trust Score":score,"Status":label})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        selected = st.selectbox("View customer history", customers["name"].tolist())
        hist = get_customer_history(selected)
        st.write(f"Current balance: **{money(get_customer_balance(selected))}**")
        if not hist.empty:
            st.dataframe(hist, use_container_width=True, hide_index=True)
        customer_row = customers.loc[customers["name"] == selected].iloc[0]
        phone = str(customer_row["phone"] or "").strip()
        balance = get_customer_balance(selected)

        st.subheader("Payment tools")
        message = f"Hello {selected}, your pending amount at {shop_name} is ₹{balance:.2f}. Kindly pay when convenient. Thank you."
        phone_digits = "".join(ch for ch in phone if ch.isdigit())
        wa_url = "https://wa.me/" + phone_digits + "?text=" + urllib.parse.quote(message) if phone_digits else "https://wa.me/?text=" + urllib.parse.quote(message)
        st.write(message)
        st.markdown(f"[Open WhatsApp reminder]({wa_url})")
        if not phone_digits:
            st.caption("Add the customer's mobile number when creating the customer to open the reminder directly to them.")

        if upi_id and balance > 0:
            upi_link = f"upi://pay?pa={urllib.parse.quote(upi_id)}&pn={urllib.parse.quote(shop_name)}&am={balance:.2f}&cu=INR&tn={urllib.parse.quote('Khata payment for ' + selected)}"
            qr_img = qrcode.make(upi_link)
            st.write(f"UPI QR for {selected} — {money(balance)} pending")
            st.image(qr_img, width=220)
            st.caption("Scan with a UPI app. Verify the payee and amount before approving any payment.")
        elif not upi_id:
            st.caption("Enter your UPI ID in the sidebar to create a payment QR.")

elif page == "Voice Assistant":
    st.title("🎙️ Voice Assistant")
    st.write("Speak naturally in Telugu, Hindi, English, or mixed language.")
    audio = st.audio_input("Record your transaction")
    typed = st.text_area("Or type what the shopkeeper said", placeholder="Ramu took 2 kg rice, 120 pending")
    if st.button("Understand transaction", type="primary"):
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if audio is not None:
            if not api_key:
                st.error("Add GEMINI_API_KEY to your .env file to process audio.")
            else:
                with st.spinner("Understanding audio..."):
                    records = extract_transactions(audio.getvalue(), is_audio=True)
                show_confirmation(records)
        elif typed.strip():
            with st.spinner("Understanding your sentence..."):
                records = extract_transactions(typed, is_audio=False)
            show_confirmation(records)
        else:
            st.warning("Record audio or type a sentence first.")

elif page == "Scan Notebook":
    st.title("📷 Scan Old Khata Notebook")
    st.write("Upload a clear photo of a handwritten ledger page.")
    photo = st.file_uploader("Choose notebook image", type=["png","jpg","jpeg"])
    if photo and st.button("Extract entries", type="primary"):
        with st.spinner("Reading the notebook..."):
            records = scan_notebook(photo.getvalue(), photo.type)
        show_confirmation(records)

elif page == "Ask Your Khata":
    st.title("💬 Ask Your Khata")
    question = st.text_input("Ask a question", placeholder="Who owes the most?")
    if st.button("Get answer", type="primary"):
        if question.strip():
            tx = get_transactions()
            answer = answer_question(question, tx)
            st.success(answer)
            make_speech(answer, language)

elif page == "Reports":
    st.title("📊 Reports & Insights")
    tx = get_transactions()
    if tx.empty:
        st.info("Add transactions to see reports.")
    else:
        tx["amount"] = pd.to_numeric(tx["amount"], errors="coerce").fillna(0)
        totals = tx.groupby("type")["amount"].sum().reset_index()
        fig = px.bar(totals, x="type", y="amount", color="type", title="Credit vs Payments")
        st.plotly_chart(fig, use_container_width=True)
        pending = []
        for customer in get_customers()["name"].tolist():
            pending.append({"Customer":customer,"Pending":get_customer_balance(customer)})
        pending_df = pd.DataFrame(pending).sort_values("Pending", ascending=False)
        st.subheader("Customers with highest pending balances")
        st.dataframe(pending_df, use_container_width=True, hide_index=True)
        st.download_button("Download transactions CSV", tx.to_csv(index=False), "shopsaathi_transactions.csv", "text/csv")

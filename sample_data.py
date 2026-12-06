"""Optional demo data. Run: python sample_data.py"""
from db import init_db, save_transactions

init_db()
save_transactions([
    {"customer":"Ramu","item":"Rice","quantity":2,"amount":120,"type":"credit","notes":"Demo"},
    {"customer":"Suresh","item":"Oil","quantity":1,"amount":150,"type":"credit","notes":"Demo"},
    {"customer":"Lakshmi","item":"Sugar","quantity":1,"amount":80,"type":"credit","notes":"Demo"},
    {"customer":"Ramu","item":"Payment","quantity":1,"amount":50,"type":"payment","notes":"Demo payment"},
])
print("Demo transactions added.")

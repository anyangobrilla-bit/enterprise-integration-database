"""Builds legacy_crm.db: a stand-in for the existing Customer Data System.

The data is deliberately messy (stray spaces, mixed case, a duplicate,
a bad email, a missing name) so the integration script has real
problems to detect and fix.
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "legacy_crm.db")

ROWS = [
    # cust_no, full_name, street, city, postcode, phone, email
    ("C-1001", "Amina Wanjiru", "12 Moi Avenue", "Nairobi", "00100", "0712 345 678", "amina.wanjiru@example.com"),
    ("C-1002", "  brian otieno ", "45 Oginga Odinga St", "Kisumu", "40100", "+254722111222", "BRIAN.OTIENO@EXAMPLE.COM"),
    ("C-1003", "Grace Muthoni", "8 Kenyatta Ave", "Nakuru", "20100", "0733-222-333", "grace.muthoni@example"),  # invalid email
    ("C-1004", "David Kiprop", "3 Uganda Rd", "Eldoret", "30100", "0700111222", "david.kiprop@example.com"),
    ("C-1005", "Fatuma Hassan", "21 Nkrumah Rd", "Mombasa", "80100", None, "fatuma.hassan@example.com"),  # missing phone
    ("C-1006", "Peter Kamau", "77 Ngong Rd", "Nairobi", "00505", "0711999888", "peter.kamau@example.com"),
    ("C-1006", "Peter Kamau", "77 Ngong Rd", "Nairobi", "00505", "0711999888", "peter.kamau@example.com"),  # exact duplicate
    ("C-1007", "", "5 Market St", "Thika", "01000", "0799000111", "unknown@example.com"),  # missing name -> reject
    ("C-1008", "Lucy Achieng", "19 Tom Mboya St", "Nairobi", "00100", "0720555444", "lucy.achieng@example.com"),
    ("C-1009", "Samuel Mwangi", "2 Kimathi St", "Nyeri", "10100", "0745123123", "amina.wanjiru@example.com"),  # email already used
]

def main():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.execute("""
        CREATE TABLE crm_customers (
            cust_no   TEXT,
            full_name TEXT,
            street    TEXT,
            city      TEXT,
            postcode  TEXT,
            phone     TEXT,
            email     TEXT
        )""")
    con.executemany("INSERT INTO crm_customers VALUES (?,?,?,?,?,?,?)", ROWS)
    con.commit()
    con.close()
    print(f"Legacy CRM created with {len(ROWS)} rows: {DB}")

if __name__ == "__main__":
    main()

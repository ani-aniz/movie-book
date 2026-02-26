import sqlite3
conn=sqlite3.connect('app.db')
c=conn.cursor()
c.execute("SELECT id,status,qr_code IS NOT NULL,length(qr_code) FROM booking")
for row in c.fetchall():
    print(row)
conn.close()

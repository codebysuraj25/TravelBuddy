import pymysql
import sys
import os
sys.path.append(os.path.dirname(__file__))
from config import Config

def alter():
    conn = pymysql.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB
    )
    with conn.cursor() as cursor:
        try:
            cursor.execute("ALTER TABLE checklists ADD COLUMN category VARCHAR(50) DEFAULT 'Essentials', ADD COLUMN priority VARCHAR(20) DEFAULT 'Medium'")
            conn.commit()
            print("Altered checklists")
        except Exception as e:
            print(e)
    conn.close()

if __name__ == '__main__':
    alter()

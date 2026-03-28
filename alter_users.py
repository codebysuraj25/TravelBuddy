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
            cursor.execute("ALTER TABLE users ADD COLUMN is_premium BOOLEAN DEFAULT FALSE")
            conn.commit()
            print("Altered users table")
        except Exception as e:
            print(e)
    conn.close()

if __name__ == '__main__':
    alter()

import pymysql
from config import Config

def update_db():
    conn = pymysql.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute("SHOW COLUMNS FROM trips LIKE 'budget'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE trips ADD COLUMN budget INT DEFAULT 0")
                conn.commit()
                print("Budget column added.")
            else:
                print("Budget column already exists.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    update_db()

import psycopg
from app.core.config import FILE_PATH, PG_HOST, PG_PORT, PG_DATABASE, PG_USER, PG_PASSWORD
from app.core.logger import get_logger

logger = get_logger(__name__)


class DBConnection:

    def __init__(self):
        self.conninfo = f"host={PG_HOST} port={PG_PORT} dbname={PG_DATABASE} user={PG_USER} password={PG_PASSWORD}"

    def get_connection(self):
        try:
            conn = psycopg.connect(self.conninfo)
            logger.info("Connectiod DATABASE  DONE ")
            return conn
        except psycopg.Error as e:
            print(f"Error connecting to PostgreSQL database: {e}")
            return None
        

db = DBConnection()
conn = db.get_connection()
conn = conn.cursor()
conn.execute("select * from my_table1 where id= 1;")
record = conn.fetchall()
print(record)
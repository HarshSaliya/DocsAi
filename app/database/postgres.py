import psycopg
import pandas as pd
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

class Postgres:

    def __init__(self):
        self.conn = DBConnection()

    def read_file(self):
        try:
            df = pd.read_excel(FILE_PATH)
            # print(df)
            return df
        except Exception as e:
            print(e)
            return None

    def read_header(self) -> list[str]:
        data = self.read_file()
        if data is not None:
            headers = data.columns.tolist()
            str_header = []
            for header in headers:
                str_header.append(str(header))
            return str_header
        return []

    def get_columns(self) -> list[str]:
        headers = self.read_header()
        if not headers:
            return []
            
        columns = []
        for header in headers:
            clean_name = str(header).strip().replace(' ', '_').replace('-', '_').lower()
            if clean_name == 'id':
                clean_name = 'excel_id'
            columns.append(clean_name)
        return columns

    def create_table_query(self, table_name: str) -> str:
        columns = self.get_columns()
        if not columns:
            return ""
            
        columns_sql = ",\n    ".join([f"{col} TEXT" for col in columns])
        
        query = f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                id SERIAL PRIMARY KEY,
                {columns_sql}
            );
            """
        return query.strip()
    

    def fetch_rows(self) -> list[tuple]:
        data = self.read_file()
        if data is not None and not data.empty:
            data = data.where(pd.notnull(data), None)
            return [tuple(row) for row in data.itertuples(index=False, name=None)]
        return []

    def insert_rows(self, table_name: str):
        rows = self.fetch_rows()
        if not rows:
            logger.info("No rows to insert.")
            return

        columns = self.get_columns()
        if not columns:
            return
            
        columns_sql = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        
        insert_query = f"""
            INSERT INTO {table_name} ({columns_sql})
            VALUES ({placeholders})
        """
        return insert_query, rows

    def excute_query(self, table_name):
        conn = self.conn.get_connection()
        if conn:
            try:
                create_table = self.create_table_query(table_name)
                conn.execute(create_table)
                logger.info(f"Table '{table_name}' checked/created successfully.")

                insert_rows, rows = self.insert_rows(table_name)
                with conn.cursor() as cur:
                    cur.executemany(insert_rows, rows)
                logger.info(f"Successfully inserted {len(rows)} rows into '{table_name}'.")

                
                conn.commit()
            except Exception as e:
                logger.error(f"Error executing query: {e}")
                conn.rollback()
            finally:
                conn.close()

    def get_schema(self, table_name: str) -> list[tuple]:
        query = """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position;
        """
        conn = self.conn.get_connection()
        if not conn:
            return []
        try:
            with conn.cursor() as cur:
                cur.execute(query, (table_name,))
                result = cur.fetchall()
            return result
        except Exception as e:
            logger.error(f"Error fetching schema for '{table_name}': {e}")
            return []
        finally:
            conn.close()

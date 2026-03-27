import os
import sys
import pandas as pd

# Add the project root to sys.path so we can import from app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import FILE_PATH
from app.core.logger import get_logger
from app.database.postgres import Postgres, DBConnection

logger = get_logger(__name__)

def insert_in_batches(table_name="ipl_table", batch_size=1000):
    logger.info(f"Starting bulk ingestion for file: {FILE_PATH}")
    
    # 1. Read Excel file
    try:
        df = pd.read_excel(FILE_PATH)
        logger.info(f"Successfully loaded {len(df)} rows from Excel.")
    except Exception as e:
        logger.error(f"Failed to read file '{FILE_PATH}': {e}")
        return

    # 2. Handle null values (Pandas NaN -> None for PostgreSQL)
    df = df.where(pd.notnull(df), None)
    
    # 3. Use existing Postgres class logic to get columns and create table
    pg = Postgres()
    db = DBConnection()
    conn = db.get_connection()
    
    if not conn:
        logger.error("Failed to connect to database.")
        return

    columns = pg.get_columns()
    if not columns:
        logger.error("No columns found. Ensure the Excel file has headers.")
        conn.close()
        return

    create_query = pg.create_table_query(table_name)
    try:
        with conn.cursor() as cur:
            cur.execute(create_query)
        conn.commit()
        logger.info(f"Table '{table_name}' verified/created.")
    except Exception as e:
        logger.error(f"Failed to create table '{table_name}': {e}")
        conn.rollback()
        conn.close()
        return

    # 4. Prepare batch insert query
    columns_sql = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))
    insert_query = f"INSERT INTO {table_name} ({columns_sql}) VALUES ({placeholders})"
    
    # 5. Convert dataframe to list of tuples
    records = [tuple(row) for row in df.itertuples(index=False, name=None)]
    total_records = len(records)
    
    # 6. Insert rows in batches
    inserted_count = 0
    try:
        with conn.cursor() as cur:
            # Batching logic
            for i in range(0, total_records, batch_size):
                batch = records[i:i + batch_size]
                cur.executemany(insert_query, batch)
                inserted_count += len(batch)
                
                # Commit after every batch for safety
                conn.commit()
                logger.info(f"Inserted {inserted_count}/{total_records} rows into '{table_name}'...")
                
        logger.info(f"Bulk ingestion completed! Total '{inserted_count}' rows saved into PostgreSQL.")
    except Exception as e:
        logger.error(f"Error during bulk insert: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    # Specify the table name you want for the IPL dataset here
    insert_in_batches(table_name="ipl_2025_deliveries", batch_size=2000)

import psycopg
import json
from app.database.postgres import Postgres, DBConnection
from app.llm import Llm
from app.core.logger import get_logger

logger = get_logger(__name__)


class PgQueryService:
    """
    RAG pipeline service for answering natural language questions
    over structured PostgreSQL data (loaded from Excel).
    """

    def __init__(self):
        self.postgres = Postgres()
        self.llm = Llm()
        self.db = DBConnection()

    def run(self, question: str, table_name: str) -> list[tuple]:
        """
        Main entry point. Takes a natural language question and a table name,
        returns query results from PostgreSQL.
        """
        schema = self.postgres.get_schema(table_name)
        if not schema:
            logger.error(f"Could not fetch schema for table '{table_name}'.")
            return []

        sql = self.llm.generate_sql(question, table_name, schema)
        if not sql:
            logger.warning("LLM could not generate a valid SQL query.")
            return []

        logger.info(f"Generated SQL: {sql}")

        conn = self.db.get_connection()
        if not conn:
            return []

        try:
            with conn.cursor() as cur:
                cur.execute(sql)
                results = cur.fetchall()
            logger.info(f"Query returned {len(results)} rows.")
            return results
        except psycopg.Error as e:
            logger.error(f"SQL execution error: {e}")
            return []
        finally:
            conn.close()

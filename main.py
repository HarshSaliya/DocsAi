from app.core.logger import get_logger
from app.core.config import FILE_PATH, COLLECTION_NAME, DB_TABLE_NAME
from app.parsers.factory import ParserFactory
from app.services.retrieval import RagPipeline
from app.database.qdrant import VectorStore
from app.llm import Llm
from app.services.pg_query import PgQueryService
from app.database.postgres import Postgres

logger = get_logger(__name__)

logger.info("Script started")

if __name__ == "__main__":
    vector_store = None
    try:
        vector_store = VectorStore()
        
        collection_info = vector_store.client.get_collection(COLLECTION_NAME)
        if collection_info.points_count == 0:
            logger.info(f"Collection '{COLLECTION_NAME}' is empty. Proceeding with file ingestion for: {FILE_PATH}")
            factory = ParserFactory(file_path=FILE_PATH)
            parser = factory.get_parser()
            chunks = parser.to_chunks()
            
            vector_store.save_in_vector_store(
                chunks=chunks,
                file_type=parser.file_type,
                source_file=parser.file_path,
            )
            
            logger.info("Ingesting structured data into PostgreSQL table: my_table1")
            pg = Postgres()
            pg.excute_query("my_table1")
        else:
            logger.info(f"Collection '{COLLECTION_NAME}' already contains {collection_info.points_count} points. Skipping ingestion.")

        # Proceed to QA
        pipeline = RagPipeline(vector_store=vector_store)
        llm = Llm()

        question = "how many run score by virat kohli ?"

        print(f"\nQUESTION: {question}\n")

        # Routing Logic
        route = llm.route_query(question)
        print(f"--- Routing decision: {route} ---")

        if route == "SQL":
            pg_service = PgQueryService()
            results = pg_service.run(question, DB_TABLE_NAME)
            
            # Optionally format the result gracefully, here we convert to string
            final_answer = str(results) if results else "No results found."
        else:
            final_answer = pipeline.ask(question)

        print("--- AI Answer ---")
        print(final_answer)

    except ValueError as e:
        logger.error(f"Unsupported file type: {e}")
    except Exception as e:
        logger.error(f"Something went wrong: {e}", exc_info=True)
    finally:
        if vector_store is not None:
            vector_store.close()

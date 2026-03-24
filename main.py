from app.core.logger import get_logger
from app.core.config import FILE_PATH, COLLECTION_NAME
from app.parsers.router import FileRouter
from app.services.retrieval import RagPipeline
from app.store.qdrant_store import VectorStore

logger = get_logger(__name__)

logger.info("Script started")

if __name__ == "__main__":
    vector_store = None
    try:
        vector_store = VectorStore()
        
        collection_info = vector_store.client.get_collection(COLLECTION_NAME)
        if collection_info.points_count == 0:
            logger.info(f"Collection '{COLLECTION_NAME}' is empty. Proceeding with file ingestion for: {FILE_PATH}")
            router = FileRouter(file_path=FILE_PATH)
            parser = router.get_parser()
            chunks = parser.to_chunks()
            
            vector_store.save_in_vector_store(
                chunks=chunks,
                file_type=parser.file_type,
                source_file=parser.file_path,
            )
        else:
            logger.info(f"Collection '{COLLECTION_NAME}' already contains {collection_info.points_count} points. Skipping ingestion.")

        # Proceed to QA
        pipeline = RagPipeline(vector_store=vector_store)

        question = "Describe Virat Kohli’s performance in 2016 IPL"

        print(f"\nQUESTION: {question}\n")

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

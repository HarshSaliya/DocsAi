from app.core.logger import get_logger
from app.core.config import FILE_PATH
from app.parsers.router import FileRouter
from app.services.retrieval import RagPipeline

logger = get_logger(__name__)

logger.info("Script started")

if __name__ == "__main__":
    try:
        logger.info(f"Incoming file: {FILE_PATH}")
        router = FileRouter(file_path=FILE_PATH)
        parser = router.get_parser()

        # parser.process(FILE_PATH)  # Uncomment when your parsers have a process() method
        pipeline = RagPipeline()

        # question = "Looking at the bar chart on Page 10, which player has the lowest runs and approximately how many runs did they score? Also which color represents Pakistan players?"
        question = "virat kohli in whcih year win  orange cap ? how many runs ? second top score name also give"

        print(f"QUESTION: {question}\n")

        final_answer = pipeline.ask(question)

        print("\n--- AI Answer ---")
        print(final_answer)

    except ValueError as e:
        logger.error(f"Unsupported file type: {e}")
    except Exception as e:
        logger.debug(f"Something went wrong: {e}", exc_info=True)



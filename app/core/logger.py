import logging
import os

def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    
    # Avoid duplicate logs if called multiple times
    if logger.handlers:
        return logger
    
    logger.setLevel(logging.DEBUG)
    
    os.makedirs("logs", exist_ok=True)
    
    # Format: time | level | filename | message
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Print logs to terminal
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)
    
    # Save logs to file
    file_handler = logging.FileHandler("logs/app.log")
    file_handler.setFormatter(fmt)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger

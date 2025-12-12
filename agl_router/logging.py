import logging

# setup a logger named "AGL-Router"
logger = logging.getLogger("AGL-Router")
logger.setLevel(logging.INFO)


def set_logging_level(level):
    logger.setLevel(level)
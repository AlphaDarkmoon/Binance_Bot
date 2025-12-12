import logging
import uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = "logs"
LOG_FILE = "bot.log"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

_loggers = {}
_log_level = logging.INFO


def setup_logging(level=logging.INFO):
    global _log_level
    _log_level = level
    
    # make logs dir
    Path(LOG_DIR).mkdir(exist_ok=True)
    
    formatter = logging.Formatter(LOG_FORMAT, "%Y-%m-%d %H:%M:%S")
    
    # file handler with rotation (5MB, keep 5 backups)
    log_path = Path(LOG_DIR) / LOG_FILE
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=5*1024*1024,
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    
    # console
    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(formatter)
    
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.handlers.clear()
    
    root.addHandler(file_handler)
    root.addHandler(console)
    
    # quiet down noisy libs
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("binance").setLevel(logging.INFO)


def get_logger(name):
    if name not in _loggers:
        if not logging.getLogger().handlers:
            setup_logging(_log_level)
        _loggers[name] = logging.getLogger(name)
    
    return _loggers[name]


def set_log_level(level):
    global _log_level
    
    levels = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
    }
    
    num_level = levels.get(level.upper(), logging.INFO)
    _log_level = num_level
    
    # update console handler
    root = logging.getLogger()
    for h in root.handlers:
        if isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler):
            h.setLevel(num_level)


def gen_correlation_id():
    return uuid.uuid4().hex[:8]


setup_logging()

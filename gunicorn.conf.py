import os

bind = "0.0.0.0:8000"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
timeout = 30
graceful_timeout = 20
# Load the app once in the master so db.create_all() runs a single time.
preload_app = True
# The app writes its own structured access log; gunicorn's would duplicate it.
accesslog = None
errorlog = "-"

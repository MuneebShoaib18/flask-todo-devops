#!/bin/sh
# Create the tables, then hand over to gunicorn.
set -e
python init_db.py
# One worker with threads: prometheus_client keeps its counters in memory, so
# with several workers each scrape would see only one worker's numbers.
# To handle more load, add replicas instead of workers.
exec gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 8 \
    --worker-tmp-dir /dev/shm --no-control-socket --access-logfile - wsgi:app

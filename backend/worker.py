"""Production RQ worker entrypoint."""

from dotenv import load_dotenv
from rq import Queue, Worker

load_dotenv()

from config.logging import configure_logging
from config.redis import redis_connection
from services.job_queue import QUEUE_NAME


if __name__ == "__main__":
    configure_logging()
    connection = redis_connection()
    worker = Worker([Queue(QUEUE_NAME, connection=connection)], connection=connection)
    worker.work(with_scheduler=True)

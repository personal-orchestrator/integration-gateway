import asyncio
import logging
import sys
from nats.aio.client import Client as NATS
from app.config import settings
from app.services.google_tasks import GoogleTasksService
from app.worker import IntegrationWorker

# Setup basic logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("integration-gateway")

async def main():
    logger.info("Starting integration-gateway")
    
    nc = NATS()
    
    try:
        await nc.connect(settings.nats_url)
        logger.info(f"Connected to NATS at {settings.nats_url}")
    except Exception as e:
        logger.error(f"Failed to connect to NATS: {e}")
        sys.exit(1)

    google_tasks_service = GoogleTasksService()
    worker = IntegrationWorker(todo_service=google_tasks_service)

    try:
        # Subscribe to the queue
        await nc.subscribe(
            settings.nats_todos_subject, 
            queue="integration-gateway-workers", 
            cb=worker.handle_message
        )
        logger.info(f"Subscribed to {settings.nats_todos_subject} with queue 'integration-gateway-workers'")
        
        # Keep running
        while True:
            await asyncio.sleep(1)
            
    except asyncio.CancelledError:
        logger.info("Shutting down...")
    finally:
        await nc.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")

import json
import logging
import dateparser
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from nats.aio.msg import Msg
from app.services.base import TodoService

logger = logging.getLogger("integration-gateway")

class IntegrationWorker:
    def __init__(self, todo_service: TodoService):
        self.todo_service = todo_service

    async def handle_message(self, msg: Msg) -> None:
        """Process incoming ToDo messages from NATS."""
        subject = msg.subject
        data = msg.data.decode()
        logger.info(f"IntegrationWorker: Received message on {subject}")

        try:
            payload = self._parse_payload(data)
            todo_data = payload.get("todo", {})
            metadata = payload.get("metadata", {})
            
            description = todo_data.get("description")
            if not description:
                logger.warning("Received ToDo without description, skipping.")
                return

            self._process_task(
                description=description,
                reminder=todo_data.get("reminder"),
                priority=todo_data.get("priority", "None"),
                filename=metadata.get("filename", "unknown")
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse message JSON: {e}")
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)

    def _parse_payload(self, data: str) -> Dict[str, Any]:
        """Parses the raw message data into a dictionary."""
        return json.loads(data)

    def _process_task(self, description: str, reminder: Optional[str], priority: str, filename: str) -> None:
        """Handles the core logic of checking for duplicates and creating the task."""
        logger.info(f"Processing task: {description}")
        
        if self._task_exists(description):
            return

        notes = self._build_notes(priority, reminder, filename)
        due_rfc3339 = self._parse_due_date(reminder)

        logger.info("Task does not exist, creating new task.")
        self.todo_service.create_task(title=description, notes=notes, due=due_rfc3339)

    def _task_exists(self, description: str) -> bool:
        """Checks if an active task with the given description already exists."""
        existing_task = self.todo_service.find_active_task_by_title(description)
        if existing_task:
            logger.info(f"Task already exists with ID: {existing_task.get('id')}, skipping creation.")
            return True
        return False

    def _build_notes(self, priority: str, reminder: Optional[str], filename: str) -> str:
        """Constructs the notes string for the task."""
        return f"Priority: {priority}\nReminder: {reminder}\nSource file: {filename}"

    def _parse_due_date(self, reminder: Optional[str]) -> Optional[str]:
        """Parses the reminder string into an RFC 3339 format timestamp."""
        if not reminder:
            return None

        parsed_date = dateparser.parse(reminder)
        if parsed_date:
            due_rfc3339 = parsed_date.astimezone(timezone.utc).isoformat()
            logger.info(f"Parsed reminder '{reminder}' to due date '{due_rfc3339}'")
            return due_rfc3339
        
        logger.warning(f"Could not parse reminder '{reminder}' into a valid date.")
        return None

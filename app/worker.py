import json
import logging
import dateparser
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from nats.aio.msg import Msg
from app.services.base import TodoService

logger = logging.getLogger("integration-gateway")

@dataclass
class TodoData:
    description: Optional[str] = None
    reminder: Optional[str] = None
    priority: str = "None"

@dataclass
class TodoMetadata:
    filename: str = "unknown"

@dataclass
class TodoPayload:
    todo: TodoData = field(default_factory=TodoData)
    metadata: TodoMetadata = field(default_factory=TodoMetadata)

    @classmethod
    def from_dict(cls, data: dict) -> "TodoPayload":
        todo_dict = data.get("todo", {})
        metadata_dict = data.get("metadata", {})
        return cls(
            todo=TodoData(
                description=todo_dict.get("description"),
                reminder=todo_dict.get("reminder"),
                priority=todo_dict.get("priority", "None")
            ),
            metadata=TodoMetadata(
                filename=metadata_dict.get("filename", "unknown")
            )
        )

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
            
            description = payload.todo.description
            if not description:
                logger.warning("Received ToDo without description, skipping.")
                return

            self._process_task(
                description=description,
                reminder=payload.todo.reminder,
                priority=payload.todo.priority,
                filename=payload.metadata.filename
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse message JSON: {e}")
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)

    def _parse_payload(self, data: str) -> TodoPayload:
        """Parses the raw message data into a dataclass."""
        return TodoPayload.from_dict(json.loads(data))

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

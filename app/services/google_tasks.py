import logging
import os
from typing import Optional
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from app.config import settings
from app.services.base import TodoService

logger = logging.getLogger("integration-gateway")

class GoogleTasksService(TodoService):
    def __init__(self):
        self.service = self._build_service()
        self.task_list_id = settings.google_tasks_list_id

    def _build_service(self):
        if not os.path.exists(settings.google_token_path):
            logger.warning(f"Google token file not found at {settings.google_token_path}")
            return None
        
        try:
            creds = Credentials.from_authorized_user_file(settings.google_token_path, ["https://www.googleapis.com/auth/tasks"])
            return build('tasks', 'v1', credentials=creds, cache_discovery=False)
        except Exception as e:
            logger.error(f"Failed to build Google Tasks API service: {e}")
            return None

    def find_active_task_by_title(self, title: str) -> Optional[dict]:
        """
        Search for an active task with the given title.
        Returns the task object if found, else None.
        """
        if not self.service:
            logger.error("Google Tasks service is not initialized.")
            return None

        try:
            # Note: We fetch the tasks. To handle pagination, a pageToken should be used,
            # but for simplicity we fetch the first page, assuming task lists aren't massive.
            # We filter by showCompleted=False to only get active tasks.
            results = self.service.tasks().list(
                tasklist=self.task_list_id,
                showCompleted=False,
                maxResults=100
            ).execute()
            
            items = results.get('items', [])
            for task in items:
                if task.get('title') == title:
                    return task
            return None
        except Exception as e:
            logger.error(f"Error fetching tasks: {e}")
            return None

    def create_task(self, title: str, notes: str = "", due: Optional[str] = None) -> Optional[dict]:
        """
        Creates a new task.
        """
        if not self.service:
            logger.error("Google Tasks service is not initialized.")
            return None

        body = {
            'title': title,
            'notes': notes
        }
        
        if due:
            body['due'] = due

        try:
            result = self.service.tasks().insert(
                tasklist=self.task_list_id,
                body=body
            ).execute()
            logger.info(f"Created Google Task: {title} (ID: {result.get('id')})")
            return result
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return None

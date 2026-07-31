from abc import ABC, abstractmethod
from typing import Optional

class TodoService(ABC):
    """
    Interface for interacting with a ToDo/Task provider.
    """
    @abstractmethod
    def find_active_task_by_title(self, title: str) -> Optional[dict]:
        """
        Search for an active task with the given title.
        Returns the task dict if found, else None.
        """
        pass

    @abstractmethod
    def create_task(self, title: str, notes: str = "", due: Optional[str] = None) -> Optional[dict]:
        """
        Creates a new task.
        """
        pass

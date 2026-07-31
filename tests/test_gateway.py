import asyncio
import json
import os
import pytest
from unittest.mock import patch, MagicMock
from nats.aio.client import Client as NATS
from testcontainers.nats import NatsContainer

from app.config import settings
from app import main

@pytest.fixture(scope="module")
def nats_server():
    with NatsContainer("nats:latest") as nats:
        yield nats

@pytest.mark.asyncio
async def test_end_to_end_gateway(nats_server):
    # Override the NATS URL to point to our testcontainer
    original_url = settings.nats_url
    settings.nats_url = nats_server.nats_uri()
    
    try:
        with patch("app.main.GoogleTasksService") as mock_gts_class:
            mock_service = mock_gts_class.return_value
            # Setup mock: task does not exist initially
            mock_service.find_active_task_by_title.return_value = None
            
            # Start the main worker loop as a background task
            main_task = asyncio.create_task(main.main())
            
            # Wait briefly to ensure NATS subscription is established
            await asyncio.sleep(1)
            
            # Connect our test publisher to NATS
            nc = NATS()
            await nc.connect(settings.nats_url)
            
            payload = {
                "todo": {"description": "Buy milk", "priority": "high", "reminder": "tomorrow"},
                "metadata": {"filename": "test_audio.m4a"}
            }
            
            # Publish the event
            await nc.publish(settings.nats_todos_subject, json.dumps(payload).encode())
            
            # Wait briefly for the worker to process the message
            await asyncio.sleep(1)
            
            from unittest.mock import ANY
            
            mock_service.find_active_task_by_title.assert_called_once_with("Buy milk")
            mock_service.create_task.assert_called_once_with(
                title="Buy milk", 
                notes="Priority: high\nReminder: tomorrow\nSource file: test_audio.m4a",
                due=ANY
            )
            
            # Test duplicate task scenario
            mock_service.find_active_task_by_title.reset_mock()
            mock_service.create_task.reset_mock()
            
            # Now simulate task exists
            mock_service.find_active_task_by_title.return_value = {"id": "123", "title": "Existing task"}
            
            payload2 = {
                "todo": {"description": "Existing task"},
                "metadata": {"filename": "test2.m4a"}
            }
            await nc.publish(settings.nats_todos_subject, json.dumps(payload2).encode())
            await asyncio.sleep(1)
            
            mock_service.find_active_task_by_title.assert_called_once_with("Existing task")
            # Should NOT call create_task
            mock_service.create_task.assert_not_called()
            
            # Clean up
            main_task.cancel()
            await nc.close()
    finally:
        # Restore original settings
        settings.nats_url = original_url

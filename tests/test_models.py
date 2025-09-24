# tests/test_models.py
import pytest
from datetime import datetime, timezone
# Import models to test
from models import User, Task, TaskStatus

# --- Tests for User model ---
# (Add tests if you add methods like User.to_dict or custom validation)

# --- Tests for Task model ---
def test_task_to_dict(sample_user, app):
    """Test the Task model's to_dict method."""
    # Create a task instance
    task_title = "Test Serialization Task"
    task_description = "Description for serialization test."
    task_status = TaskStatus.IN_PROGRESS
    created_at_time = datetime.now(timezone.utc)
    updated_at_time = datetime.now(timezone.utc)

    with app.app_context():
        task = Task(
            title=task_title,
            description=task_description,
            status=task_status,
            user_id=sample_user.id,
            # For testing, you might set these directly if your DB defaults don't populate them instantly
            # created_at=created_at_time,
            # updated_at=updated_at_time
        )
        # Add and commit to get an ID and let DB set timestamps if using server defaults
        from models import db
        db.session.add(task)
        db.session.commit()
        db.session.refresh(task) # Ensure ID and timestamps are loaded

        task_dict = task.to_dict()

        # Assert the dictionary contains expected keys and values
        assert task_dict['id'] == task.id
        assert task_dict['title'] == task_title
        assert task_dict['description'] == task_description
        assert task_dict['status'] == task_status.value # Check enum value string
        assert task_dict['user_id'] == sample_user.id
        # Check timestamps are ISO formatted strings (they should exist after commit/refresh)
        assert isinstance(task_dict['created_at'], str)
        assert isinstance(task_dict['updated_at'], str)
        # Optional: Parse the ISO string and compare if needed, but basic string check is often sufficient
        # import dateutil.parser
        # assert dateutil.parser.isoparse(task_dict['created_at']) == task.created_at

# Add more model tests if you add custom methods or complex validation logic

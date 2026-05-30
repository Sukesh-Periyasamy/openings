"""Feed tracker for detecting admission status and deadline changes.

Compares old and new program records to detect meaningful changes,
then creates UpdateRecord entries in the updates collection and
FeedItem entries in the feed collection for relevant events.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase


async def track_changes(
    old_record: Optional[dict],
    new_record: dict,
    db: AsyncIOMotorDatabase,
) -> list[dict]:
    """Compare old and new program records and create update/feed entries for changes.

    Detects two types of changes:
    - admission_status changes: creates an UpdateRecord and, if the new status
      is OPEN, also creates a FeedItem with event_type "admission_opened".
    - application_deadline changes: creates an UpdateRecord and a FeedItem
      with event_type "deadline_changed".

    When old_record is None (first time scraping), no changes are tracked
    since there is no previous state to compare against.

    Args:
        old_record: The previously stored program record dict, or None if
            this is the first time the program is being scraped.
        new_record: The newly extracted program record dict matching the
            ProgramRecord structure.
        db: The Motor async database instance.

    Returns:
        A list of UpdateRecord dicts that were created.
    """
    if old_record is None:
        return []

    updates_collection = db["updates"]
    feed_collection = db["feed"]
    update_records: list[dict] = []
    now = datetime.now(timezone.utc)

    # Extract program identifiers from new_record
    program_id = str(new_record.get("_id", ""))
    university_name = new_record.get("university_name", "")
    program_name = new_record.get("program_name", "")

    # Detect admission_status changes
    old_status = old_record.get("admission_status")
    new_status = new_record.get("admission_status")

    if old_status is not None and new_status is not None and old_status != new_status:
        update_record = {
            "program_id": program_id,
            "university_name": university_name,
            "program_name": program_name,
            "change_type": "status_changed",
            "previous_value": old_status,
            "new_value": new_status,
            "timestamp": now,
        }
        await updates_collection.insert_one(update_record)
        update_records.append(update_record)

        # Create FeedItem when status changes to OPEN
        if new_status == "OPEN":
            feed_item = {
                "program_id": program_id,
                "university_name": university_name,
                "program_name": program_name,
                "event_type": "admission_opened",
                "title": f"{program_name} at {university_name} is now accepting applications",
                "details": {
                    "new_status": new_status,
                    "previous_status": old_status,
                },
                "created_at": now,
                "expires_at": now + timedelta(days=30),
            }
            await feed_collection.insert_one(feed_item)

    # Detect application_deadline changes
    old_dates = old_record.get("dates", {}) or {}
    new_dates = new_record.get("dates", {}) or {}
    old_deadline = old_dates.get("application_deadline")
    new_deadline = new_dates.get("application_deadline")

    if (
        old_deadline is not None
        and new_deadline is not None
        and old_deadline != new_deadline
    ):
        update_record = {
            "program_id": program_id,
            "university_name": university_name,
            "program_name": program_name,
            "change_type": "deadline_changed",
            "previous_value": old_deadline,
            "new_value": new_deadline,
            "timestamp": now,
        }
        await updates_collection.insert_one(update_record)
        update_records.append(update_record)

        # Create FeedItem for deadline changes
        feed_item = {
            "program_id": program_id,
            "university_name": university_name,
            "program_name": program_name,
            "event_type": "deadline_changed",
            "title": f"Application deadline changed for {program_name} at {university_name}",
            "details": {
                "old_deadline": old_deadline,
                "new_deadline": new_deadline,
            },
            "created_at": now,
            "expires_at": now + timedelta(days=30),
        }
        await feed_collection.insert_one(feed_item)

    return update_records

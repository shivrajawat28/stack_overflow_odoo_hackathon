"""Reusable notification helpers."""

from __future__ import annotations

from typing import Any


class EsgNotificationService:
    """Wraps mail activity and chatter notifications for ESG workflows."""

    def __init__(self, env: Any) -> None:
        self.env = env

    def post_system_message(self, record: Any, body: str, subject: str | None = None) -> None:
        """Post a chatter message if the target model supports it."""
        if hasattr(record, "message_post"):
            record.message_post(
                body=body,
                subject=subject,
                message_type="notification",
                subtype_xmlid="mail.mt_note",
            )

    def schedule_activity(
        self,
        record: Any,
        *,
        user_id: int,
        summary: str,
        note: str,
        activity_xmlid: str = "mail.mail_activity_data_todo",
    ) -> None:
        """Create an activity on a business record for a specific user."""
        activity_type = self.env.ref(activity_xmlid, raise_if_not_found=False)
        if not activity_type:
            return
        record.activity_schedule(
            activity_type_id=activity_type.id,
            user_id=user_id,
            summary=summary,
            note=note,
        )

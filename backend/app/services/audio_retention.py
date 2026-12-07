from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.models.interview import VoiceMetrics


def purge_expired_audio() -> int:
    """Erase opted-in audio whose configured retention period has elapsed."""
    with SessionLocal() as db:
        count = (
            db.query(VoiceMetrics)
            .filter(VoiceMetrics.audio_data.is_not(None), VoiceMetrics.audio_expires_at <= datetime.now(timezone.utc))
            .update({VoiceMetrics.audio_data: None, VoiceMetrics.audio_mime_type: None, VoiceMetrics.audio_deleted_at: datetime.now(timezone.utc)}, synchronize_session=False)
        )
        db.commit()
        return count

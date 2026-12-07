from pathlib import Path
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User

bearer = HTTPBearer()

def verify_token(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    try:
        import firebase_admin
        from firebase_admin import auth as fb_auth, credentials

        if not firebase_admin._apps:
            credentials_path = Path(settings.FIREBASE_CREDENTIALS_PATH)
            if not credentials_path.is_file():
                raise HTTPException(status_code=503, detail="Firebase authentication is not configured.")
            firebase_admin.initialize_app(credentials.Certificate(str(credentials_path)))
        return fb_auth.verify_id_token(creds.credentials)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

def get_current_user(decoded: dict = Depends(verify_token), db: Session = Depends(get_db)) -> User:
    user = db.query(User).filter(User.firebase_uid == decoded["uid"]).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not synced. Call /auth/sync first.")
    return user

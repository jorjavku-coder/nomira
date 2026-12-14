"""Video de bienvenida (público): lo que Nomira configuró en su panel comercial."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..services import video_bienvenida
from ..services.comercial import base as cm

router = APIRouter(prefix="/api/publico", tags=["Video de bienvenida"])


@router.get("/video-bienvenida")
def video(db: Session = Depends(get_db)):
    c = cm.config(db)
    try:
        e = video_bienvenida.embed(c.video_bienvenida_url)
    except ValueError:
        e = None
    return {"video": e}

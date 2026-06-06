from datetime import date
from typing import Optional
from sqlalchemy.orm import Session

from models import Artifact, Exhibition, ExhibitionZone
from schemas import ValidationError
from services.rule_engine import PlacementRule


class ExhibitionLockedRule(PlacementRule):
    rule_name = "开展锁定"

    def check(
        self,
        db: Session,
        artifact: Artifact,
        zone: ExhibitionZone,
        exhibition: Exhibition,
        placed_date: date,
        removed_date: Optional[date],
        exclude_placement_id: Optional[int] = None,
    ) -> Optional[ValidationError]:
        if exhibition.status in ("开展", "撤展"):
            status_text = "已开展" if exhibition.status == "开展" else "已撤展"
            return ValidationError(
                rule=self.rule_name,
                message=f"展览「{exhibition.title}」{status_text}，藏品锁定不许随意调动",
            )
        return None

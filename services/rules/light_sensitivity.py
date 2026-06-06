from datetime import date
from typing import Optional
from sqlalchemy.orm import Session

from models import Artifact, Exhibition, ExhibitionZone
from schemas import ValidationError
from services.rule_engine import PlacementRule


class LightSensitivityRule(PlacementRule):
    rule_name = "光照冲突"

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
        if artifact.light_sensitivity == "高" and zone.light_level == "强光":
            return ValidationError(
                rule=self.rule_name,
                message=f"藏品「{artifact.name}」光照敏感度为高，不能排在强光展区「{zone.name}」",
            )
        return None

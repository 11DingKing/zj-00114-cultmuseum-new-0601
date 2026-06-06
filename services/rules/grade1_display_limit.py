from datetime import date
from typing import Optional
from sqlalchemy.orm import Session

from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement
from schemas import ValidationError
from services.rule_engine import PlacementRule, GRADE1_MAX_DISPLAY_DAYS


class Grade1DisplayLimitRule(PlacementRule):
    rule_name = "一级文物展期上限"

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
        if artifact.grade != "一级":
            return None

        max_days = artifact.max_display_days or GRADE1_MAX_DISPLAY_DAYS

        planned_end = removed_date or placed_date
        planned_days = max(0, (planned_end - placed_date).days) if removed_date else 0

        all_placements = (
            db.query(ExhibitPlacement)
            .filter(
                ExhibitPlacement.artifact_id == artifact.id,
            )
            .all()
        )

        total_days = 0
        for p in all_placements:
            if exclude_placement_id and p.id == exclude_placement_id:
                continue

            p_zone = db.query(ExhibitionZone).filter(ExhibitionZone.id == p.zone_id).first()
            if not p_zone:
                continue

            p_exhibition = db.query(Exhibition).filter(Exhibition.id == p_zone.exhibition_id).first()
            if not p_exhibition:
                continue

            p_start = p.placed_date
            p_end = p.removed_date or p_exhibition.end_date

            if p.is_active and not p.removed_date:
                p_end = max(p_end, date.today())

            total_days += max(0, (p_end - p_start).days)

        total_days += planned_days

        if total_days > max_days:
            return ValidationError(
                rule=self.rule_name,
                message=f"一级文物「{artifact.name}」历史累计展出 {total_days} 天，超过上限 {max_days} 天，需轮换休眠保护后再展出",
            )
        return None

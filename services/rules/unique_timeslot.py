from datetime import date
from typing import Optional
from sqlalchemy.orm import Session

from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement
from schemas import ValidationError
from services.rule_engine import PlacementRule


class UniqueTimeslotRule(PlacementRule):
    rule_name = "时段唯一"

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
        new_start = placed_date
        new_end = removed_date or date(2099, 12, 31)

        active_placements = (
            db.query(ExhibitPlacement)
            .filter(
                ExhibitPlacement.artifact_id == artifact.id,
                ExhibitPlacement.is_active == True,
            )
            .all()
        )

        for p in active_placements:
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

            if new_start <= p_end and new_end >= p_start:
                if p_zone.exhibition_id != exhibition.id:
                    return ValidationError(
                        rule=self.rule_name,
                        message=f"藏品已在展览「{p_exhibition.title}」的展区「{p_zone.name}」展位「{p.position_code}」中展出（{p_start} ~ {p_end}），与请求档期（{new_start} ~ {new_end}）冲突，同一时段不能同时在多个展位",
                    )
                elif p_zone.id != zone.id:
                    return ValidationError(
                        rule=self.rule_name,
                        message=f"藏品已在同一展览的展区「{p_zone.name}」展位「{p.position_code}」中展出（{p_start} ~ {p_end}），与请求档期（{new_start} ~ {new_end}）冲突，同一时段不能排在多个展位",
                    )
                else:
                    return ValidationError(
                        rule=self.rule_name,
                        message=f"藏品已在该展区展位「{p.position_code}」中（{p_start} ~ {p_end}），与请求档期（{new_start} ~ {new_end}）冲突，不能重复编排",
                    )
        return None

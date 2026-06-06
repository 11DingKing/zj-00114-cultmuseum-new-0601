from datetime import date
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct

from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement, ScheduleTransferRecord
from schemas import PlacementWithDetails


def get_exhibition(db: Session, exhibition_id: int) -> Optional[Exhibition]:
    return db.query(Exhibition).filter(Exhibition.id == exhibition_id).first()


def get_zone(db: Session, zone_id: int) -> Optional[ExhibitionZone]:
    return db.query(ExhibitionZone).filter(ExhibitionZone.id == zone_id).first()


def get_zone_for_exhibition(db: Session, zone_id: int, exhibition_id: int) -> Optional[ExhibitionZone]:
    return db.query(ExhibitionZone).filter(
        ExhibitionZone.id == zone_id,
        ExhibitionZone.exhibition_id == exhibition_id,
    ).first()


def get_artifact(db: Session, artifact_id: int) -> Optional[Artifact]:
    return db.query(Artifact).filter(Artifact.id == artifact_id).first()


def get_placement(db: Session, placement_id: int) -> Optional[ExhibitPlacement]:
    return db.query(ExhibitPlacement).filter(ExhibitPlacement.id == placement_id).first()


def get_placement_for_exhibition(
    db: Session, artifact_id: int, exhibition_id: int
) -> Optional[ExhibitPlacement]:
    return (
        db.query(ExhibitPlacement)
        .join(ExhibitionZone)
        .filter(
            ExhibitPlacement.artifact_id == artifact_id,
            ExhibitPlacement.is_active == True,
            ExhibitionZone.exhibition_id == exhibition_id,
        )
        .first()
    )


def list_zones_for_exhibition(db: Session, exhibition_id: int) -> List[ExhibitionZone]:
    return (
        db.query(ExhibitionZone)
        .filter(ExhibitionZone.exhibition_id == exhibition_id)
        .order_by(ExhibitionZone.sequence_order)
        .all()
    )


def list_active_placements_for_exhibition(
    db: Session, exhibition_id: int, active_only: bool = True
) -> List[ExhibitPlacement]:
    q = (
        db.query(ExhibitPlacement)
        .join(ExhibitionZone)
        .filter(ExhibitionZone.exhibition_id == exhibition_id)
    )
    if active_only:
        q = q.filter(ExhibitPlacement.is_active == True)
    return q.all()


def list_active_placements_for_artifact(
    db: Session,
    artifact_id: int,
    exclude_exhibition_id: Optional[int] = None,
    exclude_placement_id: Optional[int] = None,
) -> List[ExhibitPlacement]:
    query = (
        db.query(ExhibitPlacement)
        .join(ExhibitionZone)
        .filter(
            ExhibitPlacement.artifact_id == artifact_id,
            ExhibitPlacement.is_active == True,
        )
    )
    if exclude_exhibition_id is not None:
        query = query.filter(ExhibitionZone.exhibition_id != exclude_exhibition_id)
    if exclude_placement_id is not None:
        query = query.filter(ExhibitPlacement.id != exclude_placement_id)
    return query.all()


def has_other_active_placements(
    db: Session,
    artifact_id: int,
    exclude_exhibition_id: Optional[int] = None,
    exclude_placement_id: Optional[int] = None,
) -> bool:
    return (
        len(
            list_active_placements_for_artifact(
                db, artifact_id, exclude_exhibition_id, exclude_placement_id
            )
        )
        > 0
    )


def build_placement_with_details(db: Session, p: ExhibitPlacement) -> PlacementWithDetails:
    zone = get_zone(db, p.zone_id)
    artifact = get_artifact(db, p.artifact_id)
    return PlacementWithDetails(
        id=p.id,
        zone_id=p.zone_id,
        zone_name=zone.name if zone else "",
        artifact_id=p.artifact_id,
        artifact_name=artifact.name if artifact else "",
        artifact_grade=artifact.grade if artifact else "",
        position_code=p.position_code,
        is_active=p.is_active,
        placed_date=p.placed_date,
        removed_date=p.removed_date,
    )


def get_exhibition_from_placement(db: Session, placement: ExhibitPlacement) -> Optional[Exhibition]:
    zone = get_zone(db, placement.zone_id)
    if not zone:
        return None
    return get_exhibition(db, zone.exhibition_id)


def get_placement_effective_dates(
    db: Session, placement: ExhibitPlacement
) -> Tuple[date, date]:
    exhibition = get_exhibition_from_placement(db, placement)
    p_start = placement.placed_date
    p_end = placement.removed_date or (exhibition.end_date if exhibition else date(2099, 12, 31))
    return p_start, p_end


def check_position_occupied(db: Session, zone_id: int, position_code: str) -> bool:
    existing = (
        db.query(ExhibitPlacement)
        .filter(
            ExhibitPlacement.zone_id == zone_id,
            ExhibitPlacement.position_code == position_code,
            ExhibitPlacement.is_active == True,
        )
        .first()
    )
    return existing is not None


def list_precious_artifacts(db: Session, artifact_id: Optional[int] = None) -> List[Artifact]:
    query = db.query(Artifact).filter(Artifact.grade.in_(["一级", "二级"]))
    if artifact_id:
        query = query.filter(Artifact.id == artifact_id)
    return query.all()


def get_exhibition_grade_counts(db: Session, exhibition_id: int) -> List[Tuple[str, int]]:
    return (
        db.query(Artifact.grade, func.count(Artifact.id))
        .join(ExhibitPlacement, ExhibitPlacement.artifact_id == Artifact.id)
        .join(ExhibitionZone, ExhibitPlacement.zone_id == ExhibitionZone.id)
        .filter(
            ExhibitionZone.exhibition_id == exhibition_id,
            ExhibitPlacement.is_active == True,
        )
        .group_by(Artifact.grade)
        .all()
    )


def get_zone_artifact_count(db: Session, zone_id: int) -> int:
    return (
        db.query(func.count(ExhibitPlacement.id))
        .filter(ExhibitPlacement.zone_id == zone_id, ExhibitPlacement.is_active == True)
        .scalar()
        or 0
    )


def get_loan_frequency_stats(db: Session) -> List[Tuple[int, str, int]]:
    return (
        db.query(
            ExhibitPlacement.artifact_id,
            Artifact.name,
            func.count(ExhibitPlacement.id),
        )
        .join(Artifact, ExhibitPlacement.artifact_id == Artifact.id)
        .filter(Artifact.grade.in_(["一级", "二级"]))
        .group_by(ExhibitPlacement.artifact_id, Artifact.name)
        .order_by(func.count(ExhibitPlacement.id).desc())
        .all()
    )


def get_artifact_placements(db: Session, artifact_id: int) -> List[ExhibitPlacement]:
    return (
        db.query(ExhibitPlacement)
        .filter(ExhibitPlacement.artifact_id == artifact_id)
        .all()
    )


def get_artifact_transfer_count(db: Session, artifact_id: int) -> int:
    return (
        db.query(func.count(ScheduleTransferRecord.id))
        .filter(ScheduleTransferRecord.artifact_id == artifact_id)
        .scalar()
        or 0
    )


def get_precious_artifact_transfer_ids(db: Session) -> List[int]:
    return [
        row[0]
        for row in db.query(distinct(ScheduleTransferRecord.artifact_id))
        .join(Artifact)
        .filter(Artifact.grade.in_(["一级", "二级"]))
        .all()
    ]


def get_all_transfer_records(db: Session) -> List[ScheduleTransferRecord]:
    return db.query(ScheduleTransferRecord).all()


def is_exhibition_locked(exhibition: Exhibition) -> bool:
    return exhibition.status in ("开展", "撤展")


def deactivate_placement(db: Session, placement: ExhibitPlacement) -> None:
    placement.is_active = False
    placement.removed_date = date.today()
    db.flush()


def update_artifact_status_if_needed(
    db: Session,
    artifact_id: int,
    exclude_exhibition_id: Optional[int] = None,
    exclude_placement_id: Optional[int] = None,
) -> None:
    if not has_other_active_placements(
        db, artifact_id, exclude_exhibition_id, exclude_placement_id
    ):
        artifact = get_artifact(db, artifact_id)
        if artifact:
            artifact.status = "在库"


def set_all_placements_inactive_for_exhibition(db: Session, exhibition_id: int) -> None:
    active_placements = list_active_placements_for_exhibition(db, exhibition_id, active_only=True)
    today = date.today()
    for p in active_placements:
        p.is_active = False
        p.removed_date = today
        db.flush()
        update_artifact_status_if_needed(
            db, p.artifact_id, exclude_exhibition_id=exhibition_id, exclude_placement_id=p.id
        )


def set_all_artifacts_to_loaned_for_exhibition(db: Session, exhibition_id: int) -> None:
    active_placements = list_active_placements_for_exhibition(db, exhibition_id, active_only=True)
    for p in active_placements:
        artifact = get_artifact(db, p.artifact_id)
        if artifact:
            artifact.status = "借出"

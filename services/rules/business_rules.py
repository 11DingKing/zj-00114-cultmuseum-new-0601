from datetime import date, timedelta, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement, ScheduleConflictRecord, ScheduleTransferRecord
from schemas import (
    ValidationResult, ValidationError,
    ScheduleConflictOut, ConflictArtifactInfo, ConflictExhibitionInfo,
    CoordinationSuggestionResponse, CoordinationSuggestionItem,
    ScheduleTransferRequest, ScheduleTransferOut,
)
from services.rule_engine import GRADE1_MAX_DISPLAY_DAYS
from services.rules.rule_set import create_rule_engine
from services.queries import (
    is_exhibition_locked,
    has_other_active_placements,
    get_placement_for_exhibition,
    get_exhibition,
    get_zone,
    get_zone_for_exhibition,
    get_artifact,
)


EXHIBITION_STATUS_FLOW = {
    "策展方案报审": ["布展"],
    "布展": ["开展"],
    "开展": ["撤展"],
    "撤展": [],
}

VALID_EXHIBITION_STATUSES = set(EXHIBITION_STATUS_FLOW.keys())


def validate_placement(
    db: Session,
    artifact_id: int,
    zone_id: int,
    exhibition_id: int,
    placed_date: date,
    removed_date: date | None = None,
    exclude_placement_id: int | None = None,
) -> ValidationResult:
    engine = create_rule_engine()
    return engine.validate(
        db=db,
        artifact_id=artifact_id,
        zone_id=zone_id,
        exhibition_id=exhibition_id,
        placed_date=placed_date,
        removed_date=removed_date,
        exclude_placement_id=exclude_placement_id,
    )


def validate_exhibition_status_transition(current: str, target: str) -> ValidationResult:
    current = current.strip() if current else ""
    target = target.strip() if target else ""

    if current not in VALID_EXHIBITION_STATUSES:
        return ValidationResult(
            valid=False,
            errors=[
                ValidationError(
                    rule="状态流转",
                    message=f"当前展览状态「{current}」无效，有效状态为：{sorted(VALID_EXHIBITION_STATUSES)}",
                )
            ],
        )

    if target not in VALID_EXHIBITION_STATUSES:
        return ValidationResult(
            valid=False,
            errors=[
                ValidationError(
                    rule="状态流转",
                    message=f"目标展览状态「{target}」无效，有效状态为：{sorted(VALID_EXHIBITION_STATUSES)}",
                )
            ],
        )

    allowed_targets = EXHIBITION_STATUS_FLOW.get(current, [])
    if target not in allowed_targets:
        return ValidationResult(
            valid=False,
            errors=[
                ValidationError(
                    rule="状态流转",
                    message=f"展览状态不允许从「{current}」直接变更为「{target}」，必须按顺序流转。允许的下一状态为：{allowed_targets if allowed_targets else '无（已为最终状态）'}",
                )
            ],
        )
    return ValidationResult(valid=True, errors=[])


def check_schedule_conflict(
    db: Session,
    artifact_id: int,
    new_exhibition_id: int,
    new_start: date,
    new_end: date,
) -> ValidationResult:
    errors: list[ValidationError] = []

    artifact = get_artifact(db, artifact_id)
    if not artifact:
        return ValidationResult(valid=True, errors=[])

    active_placements = (
        db.query(ExhibitPlacement)
        .filter(ExhibitPlacement.artifact_id == artifact_id, ExhibitPlacement.is_active == True)
        .all()
    )

    for p in active_placements:
        zone = get_zone(db, p.zone_id)
        if not zone:
            continue
        if zone.exhibition_id == new_exhibition_id:
            continue
        exhibition = get_exhibition(db, zone.exhibition_id)
        if not exhibition:
            continue
        if new_start <= exhibition.end_date and new_end >= exhibition.start_date:
            errors.append(
                ValidationError(
                    rule="档期冲突",
                    message=f"藏品「{artifact.name}」在展览「{exhibition.title}」（{exhibition.start_date} ~ {exhibition.end_date}）期间已被占用，与请求档期（{new_start} ~ {new_end}）冲突",
                )
            )

    return ValidationResult(valid=len(errors) == 0, errors=errors)


EXHIBITION_LEVEL_PRIORITY = {
    "A级": 1,
    "B级": 2,
    "C级": 3,
}

PRECIOUS_GRADES = ["一级", "二级"]


def _get_exhibition_info(db: Session, exhibition_id: int, placement: ExhibitPlacement | None = None) -> ConflictExhibitionInfo:
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        return ConflictExhibitionInfo(
            exhibition_id=exhibition_id,
            exhibition_title="未知展览",
            exhibition_level="B级",
            start_date=date.today(),
            end_date=date.today(),
        )
    
    zone_name = None
    position_code = None
    placement_id = None
    if placement:
        zone = get_zone(db, placement.zone_id)
        zone_name = zone.name if zone else None
        position_code = placement.position_code
        placement_id = placement.id
    
    return ConflictExhibitionInfo(
        exhibition_id=exhibition.id,
        exhibition_title=exhibition.title,
        exhibition_level=exhibition.level,
        start_date=exhibition.start_date,
        end_date=exhibition.end_date,
        zone_name=zone_name,
        position_code=position_code,
        placement_id=placement_id,
    )


def _get_artifact_info(artifact: Artifact) -> ConflictArtifactInfo:
    return ConflictArtifactInfo(
        artifact_id=artifact.id,
        artifact_name=artifact.name,
        artifact_grade=artifact.grade,
    )


def detect_precious_artifact_conflicts(
    db: Session,
    artifact_id: int | None = None,
    auto_save: bool = True,
) -> list[ScheduleConflictOut]:
    query = db.query(Artifact).filter(Artifact.grade.in_(PRECIOUS_GRADES))
    if artifact_id:
        query = query.filter(Artifact.id == artifact_id)
    
    precious_artifacts = query.all()
    conflicts: list[ScheduleConflictOut] = []
    processed_pairs: set[tuple[int, int, int]] = set()
    
    for artifact in precious_artifacts:
        active_placements = (
            db.query(ExhibitPlacement)
            .filter(
                ExhibitPlacement.artifact_id == artifact.id,
                ExhibitPlacement.is_active == True,
            )
            .all()
        )
        
        if len(active_placements) < 2:
            continue
        
        for i, p1 in enumerate(active_placements):
            zone1 = get_zone(db, p1.zone_id)
            if not zone1:
                continue
            exhibition1 = get_exhibition(db, zone1.exhibition_id)
            if not exhibition1:
                continue
            p1_start = p1.placed_date
            p1_end = p1.removed_date or exhibition1.end_date
            
            for p2 in active_placements[i + 1 :]:
                zone2 = get_zone(db, p2.zone_id)
                if not zone2:
                    continue
                exhibition2 = get_exhibition(db, zone2.exhibition_id)
                if not exhibition2:
                    continue
                
                if exhibition1.id == exhibition2.id:
                    continue
                
                p2_start = p2.placed_date
                p2_end = p2.removed_date or exhibition2.end_date
                
                conflict_start = max(p1_start, p2_start)
                conflict_end = min(p1_end, p2_end)
                
                if conflict_start <= conflict_end:
                    pair_key = tuple(sorted([exhibition1.id, exhibition2.id]) + [artifact.id])
                    if pair_key in processed_pairs:
                        continue
                    processed_pairs.add(pair_key)
                    
                    if auto_save:
                        existing = (
                            db.query(ScheduleConflictRecord)
                            .filter(
                                ScheduleConflictRecord.artifact_id == artifact.id,
                                or_(
                                    and_(
                                        ScheduleConflictRecord.exhibition_a_id == exhibition1.id,
                                        ScheduleConflictRecord.exhibition_b_id == exhibition2.id,
                                    ),
                                    and_(
                                        ScheduleConflictRecord.exhibition_a_id == exhibition2.id,
                                        ScheduleConflictRecord.exhibition_b_id == exhibition1.id,
                                    ),
                                ),
                                ScheduleConflictRecord.status.in_(["待协调", "协调中"]),
                            )
                            .first()
                        )
                        
                        if not existing:
                            conflict_record = ScheduleConflictRecord(
                                artifact_id=artifact.id,
                                exhibition_a_id=exhibition1.id,
                                exhibition_b_id=exhibition2.id,
                                conflict_start_date=conflict_start,
                                conflict_end_date=conflict_end,
                                status="待协调",
                            )
                            db.add(conflict_record)
                            db.flush()
                            record_id = conflict_record.id
                        else:
                            record_id = existing.id
                            existing.conflict_start_date = conflict_start
                            existing.conflict_end_date = conflict_end
                    else:
                        record_id = 0
                    
                    conflicts.append(
                        ScheduleConflictOut(
                            conflict_id=record_id,
                            artifact=_get_artifact_info(artifact),
                            exhibition_a=_get_exhibition_info(db, exhibition1.id, p1),
                            exhibition_b=_get_exhibition_info(db, exhibition2.id, p2),
                            conflict_start_date=conflict_start,
                            conflict_end_date=conflict_end,
                            status=existing.status if auto_save and existing else "待协调",
                            resolution=existing.resolution if auto_save and existing else None,
                            created_at=existing.created_at if auto_save and existing else datetime.now(),
                            resolved_at=existing.resolved_at if auto_save and existing else None,
                        )
                    )
    
    if auto_save:
        db.commit()
    
    return conflicts


def generate_coordination_suggestions(
    db: Session,
    sort_by: str = "level",
) -> CoordinationSuggestionResponse:
    conflicts = detect_precious_artifact_conflicts(db, auto_save=False)
    suggestions: list[CoordinationSuggestionItem] = []
    
    for conflict in conflicts:
        if sort_by == "level":
            priority_a = EXHIBITION_LEVEL_PRIORITY.get(conflict.exhibition_a.exhibition_level, 99)
            priority_b = EXHIBITION_LEVEL_PRIORITY.get(conflict.exhibition_b.exhibition_level, 99)
            
            if priority_a < priority_b:
                priority_exh = conflict.exhibition_a
                other_exh = conflict.exhibition_b
                reason = f"展览「{priority_exh.exhibition_title}」等级为{priority_exh.exhibition_level}，优先级高于「{other_exh.exhibition_title}」{other_exh.exhibition_level}"
            elif priority_b < priority_a:
                priority_exh = conflict.exhibition_b
                other_exh = conflict.exhibition_a
                reason = f"展览「{priority_exh.exhibition_title}」等级为{priority_exh.exhibition_level}，优先级高于「{other_exh.exhibition_title}」{other_exh.exhibition_level}"
            else:
                if conflict.exhibition_a.start_date <= conflict.exhibition_b.start_date:
                    priority_exh = conflict.exhibition_a
                    other_exh = conflict.exhibition_b
                else:
                    priority_exh = conflict.exhibition_b
                    other_exh = conflict.exhibition_a
                reason = f"两个展览等级相同，「{priority_exh.exhibition_title}」开展日期更早，优先安排"
        else:
            if conflict.exhibition_a.start_date <= conflict.exhibition_b.start_date:
                priority_exh = conflict.exhibition_a
                other_exh = conflict.exhibition_b
            else:
                priority_exh = conflict.exhibition_b
                other_exh = conflict.exhibition_a
            reason = f"按开展日期排序，「{priority_exh.exhibition_title}」开展更早，优先安排"
        
        conflict_days = (conflict.conflict_end_date - conflict.conflict_start_date).days + 1
        suggested_action = f"建议将藏品「{conflict.artifact.artifact_name}」从「{other_exh.exhibition_title}」调剂至「{priority_exh.exhibition_title}」使用，或调整「{other_exh.exhibition_title}」的展出档期避开冲突时段（共{conflict_days}天）"
        
        suggestions.append(
            CoordinationSuggestionItem(
                priority_exhibition=priority_exh,
                other_exhibition=other_exh,
                artifact=conflict.artifact,
                conflict_days=conflict_days,
                suggested_action=suggested_action,
                reason=reason,
            )
        )
    
    return CoordinationSuggestionResponse(
        total_conflicts=len(suggestions),
        suggestions=suggestions,
    )


def transfer_artifact_schedule(
    db: Session,
    request: ScheduleTransferRequest,
) -> ScheduleTransferOut:
    artifact = get_artifact(db, request.artifact_id)
    if not artifact:
        raise ValueError(f"藏品ID {request.artifact_id} 不存在")
    
    from_exhibition = get_exhibition(db, request.from_exhibition_id)
    if not from_exhibition:
        raise ValueError(f"源展览ID {request.from_exhibition_id} 不存在")
    
    to_exhibition = get_exhibition(db, request.to_exhibition_id)
    if not to_exhibition:
        raise ValueError(f"目标展览ID {request.to_exhibition_id} 不存在")
    
    if is_exhibition_locked(from_exhibition):
        raise ValueError(f"源展览「{from_exhibition.title}」状态为「{from_exhibition.status}」，藏品锁定不可调剂")
    if is_exhibition_locked(to_exhibition):
        raise ValueError(f"目标展览「{to_exhibition.title}」状态为「{to_exhibition.status}」，藏品锁定不可调剂")
    
    to_zone = get_zone_for_exhibition(db, request.to_zone_id, request.to_exhibition_id)
    if not to_zone:
        raise ValueError(f"目标展区ID {request.to_zone_id} 不存在或不属于目标展览")
    
    from_placement = get_placement_for_exhibition(db, request.artifact_id, request.from_exhibition_id)
    if not from_placement:
        raise ValueError(f"藏品在源展览「{from_exhibition.title}」中无活跃编排记录")
    
    from_zone = get_zone(db, from_placement.zone_id)
    
    original_start = from_placement.placed_date
    original_end = from_placement.removed_date or from_exhibition.end_date
    new_end = request.new_end_date or to_exhibition.end_date
    
    if request.new_start_date >= new_end:
        raise ValueError("新档期开始日期必须早于结束日期")
    
    validation_result = validate_placement(
        db,
        request.artifact_id,
        request.to_zone_id,
        request.to_exhibition_id,
        request.new_start_date,
        request.new_end_date,
        exclude_placement_id=from_placement.id,
    )
    if not validation_result.valid:
        error_messages = "; ".join([e.message for e in validation_result.errors])
        raise ValueError(f"目标展位编排校验失败: {error_messages}")
    
    old_position = from_placement.position_code
    
    from_placement.is_active = False
    from_placement.removed_date = date.today()
    db.flush()
    
    if not has_other_active_placements(
        db, artifact.id, exclude_exhibition_id=from_exhibition.id, exclude_placement_id=from_placement.id
    ):
        artifact.status = "在库"
    
    new_placement = ExhibitPlacement(
        zone_id=request.to_zone_id,
        artifact_id=request.artifact_id,
        position_code=request.to_position_code,
        is_active=True,
        placed_date=request.new_start_date,
        removed_date=request.new_end_date,
    )
    db.add(new_placement)
    db.flush()
    
    artifact.status = "借出"
    
    transfer_record = ScheduleTransferRecord(
        artifact_id=request.artifact_id,
        from_exhibition_id=request.from_exhibition_id,
        to_exhibition_id=request.to_exhibition_id,
        from_zone_id=from_zone.id if from_zone else None,
        to_zone_id=request.to_zone_id,
        from_placement_id=from_placement.id,
        to_placement_id=new_placement.id,
        original_start_date=original_start,
        original_end_date=original_end,
        new_start_date=request.new_start_date,
        new_end_date=new_end,
        transfer_reason=request.transfer_reason,
        operator=request.operator,
    )
    db.add(transfer_record)
    db.flush()
    
    related_conflicts = (
        db.query(ScheduleConflictRecord)
        .filter(
            ScheduleConflictRecord.artifact_id == request.artifact_id,
            or_(
                and_(
                    ScheduleConflictRecord.exhibition_a_id == request.from_exhibition_id,
                    ScheduleConflictRecord.exhibition_b_id == request.to_exhibition_id,
                ),
                and_(
                    ScheduleConflictRecord.exhibition_a_id == request.to_exhibition_id,
                    ScheduleConflictRecord.exhibition_b_id == request.from_exhibition_id,
                ),
            ),
            ScheduleConflictRecord.status.in_(["待协调", "协调中"]),
        )
        .all()
    )
    for rc in related_conflicts:
        rc.status = "已协调"
        rc.resolved_at = datetime.now()
        rc.resolution = f"通过档期调剂解决：藏品从「{from_exhibition.title}」展位「{old_position}」调剂至「{to_exhibition.title}」展位「{request.to_position_code}」，新档期 {request.new_start_date} ~ {new_end}"
    
    db.commit()
    
    return ScheduleTransferOut(
        id=transfer_record.id,
        artifact_id=artifact.id,
        artifact_name=artifact.name,
        from_exhibition_id=from_exhibition.id,
        from_exhibition_title=from_exhibition.title,
        to_exhibition_id=to_exhibition.id,
        to_exhibition_title=to_exhibition.title,
        from_zone_name=from_zone.name if from_zone else None,
        to_zone_name=to_zone.name,
        original_start_date=original_start,
        original_end_date=original_end,
        new_start_date=request.new_start_date,
        new_end_date=new_end,
        transfer_reason=request.transfer_reason,
        operator=request.operator,
        created_at=transfer_record.created_at,
    )


def list_conflict_records(
    db: Session,
    status: str | None = None,
    artifact_id: int | None = None,
) -> list[ScheduleConflictOut]:
    query = db.query(ScheduleConflictRecord)
    
    if status:
        query = query.filter(ScheduleConflictRecord.status == status)
    if artifact_id:
        query = query.filter(ScheduleConflictRecord.artifact_id == artifact_id)
    
    records = query.order_by(ScheduleConflictRecord.created_at.desc()).all()
    results: list[ScheduleConflictOut] = []
    
    for record in records:
        artifact = get_artifact(db, record.artifact_id)
        placement_a = get_placement_for_exhibition(db, record.artifact_id, record.exhibition_a_id)
        placement_b = get_placement_for_exhibition(db, record.artifact_id, record.exhibition_b_id)
        
        results.append(
            ScheduleConflictOut(
                conflict_id=record.id,
                artifact=_get_artifact_info(artifact) if artifact else ConflictArtifactInfo(
                    artifact_id=record.artifact_id,
                    artifact_name="未知藏品",
                    artifact_grade="未知",
                ),
                exhibition_a=_get_exhibition_info(db, record.exhibition_a_id, placement_a),
                exhibition_b=_get_exhibition_info(db, record.exhibition_b_id, placement_b),
                conflict_start_date=record.conflict_start_date,
                conflict_end_date=record.conflict_end_date,
                status=record.status,
                resolution=record.resolution,
                created_at=record.created_at,
                resolved_at=record.resolved_at,
            )
        )
    
    return results


def resolve_conflict(
    db: Session,
    conflict_id: int,
    resolution: str,
    status: str = "已协调",
) -> ScheduleConflictOut:
    record = db.query(ScheduleConflictRecord).filter(ScheduleConflictRecord.id == conflict_id).first()
    if not record:
        raise ValueError(f"冲突记录ID {conflict_id} 不存在")
    
    record.status = status
    record.resolution = resolution
    record.resolved_at = datetime.now()
    db.commit()
    db.refresh(record)
    
    artifact = get_artifact(db, record.artifact_id)
    placement_a = get_placement_for_exhibition(db, record.artifact_id, record.exhibition_a_id)
    placement_b = get_placement_for_exhibition(db, record.artifact_id, record.exhibition_b_id)
    
    return ScheduleConflictOut(
        conflict_id=record.id,
        artifact=_get_artifact_info(artifact) if artifact else ConflictArtifactInfo(
            artifact_id=record.artifact_id,
            artifact_name="未知藏品",
            artifact_grade="未知",
        ),
        exhibition_a=_get_exhibition_info(db, record.exhibition_a_id, placement_a),
        exhibition_b=_get_exhibition_info(db, record.exhibition_b_id, placement_b),
        conflict_start_date=record.conflict_start_date,
        conflict_end_date=record.conflict_end_date,
        status=record.status,
        resolution=record.resolution,
        created_at=record.created_at,
        resolved_at=record.resolved_at,
    )


def list_transfer_records(
    db: Session,
    artifact_id: int | None = None,
    from_exhibition_id: int | None = None,
    to_exhibition_id: int | None = None,
) -> list[ScheduleTransferOut]:
    query = db.query(ScheduleTransferRecord)
    
    if artifact_id:
        query = query.filter(ScheduleTransferRecord.artifact_id == artifact_id)
    if from_exhibition_id:
        query = query.filter(ScheduleTransferRecord.from_exhibition_id == from_exhibition_id)
    if to_exhibition_id:
        query = query.filter(ScheduleTransferRecord.to_exhibition_id == to_exhibition_id)
    
    records = query.order_by(ScheduleTransferRecord.created_at.desc()).all()
    results: list[ScheduleTransferOut] = []
    
    for record in records:
        artifact = get_artifact(db, record.artifact_id)
        from_exh = get_exhibition(db, record.from_exhibition_id)
        to_exh = get_exhibition(db, record.to_exhibition_id)
        from_zone = get_zone(db, record.from_zone_id) if record.from_zone_id else None
        to_zone = get_zone(db, record.to_zone_id) if record.to_zone_id else None
        
        results.append(
            ScheduleTransferOut(
                id=record.id,
                artifact_id=record.artifact_id,
                artifact_name=artifact.name if artifact else "未知藏品",
                from_exhibition_id=record.from_exhibition_id,
                from_exhibition_title=from_exh.title if from_exh else "未知展览",
                to_exhibition_id=record.to_exhibition_id,
                to_exhibition_title=to_exh.title if to_exh else "未知展览",
                from_zone_name=from_zone.name if from_zone else None,
                to_zone_name=to_zone.name if to_zone else None,
                original_start_date=record.original_start_date,
                original_end_date=record.original_end_date,
                new_start_date=record.new_start_date,
                new_end_date=record.new_end_date,
                transfer_reason=record.transfer_reason,
                operator=record.operator,
                created_at=record.created_at,
            )
        )
    
    return results

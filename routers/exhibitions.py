from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from models import Exhibition, ExhibitionZone, ExhibitPlacement
from schemas import (
    ExhibitionCreate,
    ExhibitionUpdate,
    ExhibitionOut,
    ZoneCreate,
    ZoneOut,
    PlacementCreate,
    PlacementOut,
    PlacementWithDetails,
    ValidationResult,
    ScheduleConflictOut,
    CoordinationSuggestionResponse,
    ScheduleTransferRequest,
    ScheduleTransferOut,
    ConflictResolutionRequest,
)
from services.rules import (
    validate_placement,
    validate_exhibition_status_transition,
    check_schedule_conflict,
    detect_precious_artifact_conflicts,
    generate_coordination_suggestions,
    transfer_artifact_schedule,
    list_conflict_records,
    resolve_conflict,
    list_transfer_records,
)
from services.queries import (
    get_exhibition,
    get_zone,
    get_zone_for_exhibition,
    get_placement,
    is_exhibition_locked,
    has_other_active_placements,
    check_position_occupied,
    build_placement_with_details,
    list_zones_for_exhibition,
    list_active_placements_for_exhibition,
    set_all_placements_inactive_for_exhibition,
    set_all_artifacts_to_loaned_for_exhibition,
    get_artifact,
)

router = APIRouter(prefix="/exhibitions", tags=["展览管理"])


@router.post("/", response_model=ExhibitionOut)
def create_exhibition(data: ExhibitionCreate, db: Session = Depends(get_db)):
    if data.end_date <= data.start_date:
        raise HTTPException(status_code=400, detail="结束日期必须晚于开始日期")
    exhibition = Exhibition(**data.model_dump())
    db.add(exhibition)
    db.commit()
    db.refresh(exhibition)
    return exhibition


@router.get("/", response_model=list[ExhibitionOut])
def list_exhibitions(status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Exhibition)
    if status:
        q = q.filter(Exhibition.status == status)
    return q.all()


@router.get("/{exhibition_id}", response_model=ExhibitionOut)
def get_exhibition_endpoint(exhibition_id: int, db: Session = Depends(get_db)):
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        raise HTTPException(status_code=404, detail="展览不存在")
    return exhibition


@router.put("/{exhibition_id}", response_model=ExhibitionOut)
def update_exhibition(exhibition_id: int, data: ExhibitionUpdate, db: Session = Depends(get_db)):
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        raise HTTPException(status_code=404, detail="展览不存在")

    update_data = data.model_dump(exclude_unset=True)

    if "status" in update_data and update_data["status"] != exhibition.status:
        result = validate_exhibition_status_transition(exhibition.status, update_data["status"])
        if not result.valid:
            raise HTTPException(status_code=400, detail=[e.message for e in result.errors])

    if update_data.get("status") == "撤展":
        set_all_placements_inactive_for_exhibition(db, exhibition_id)

    if update_data.get("status") == "开展":
        set_all_artifacts_to_loaned_for_exhibition(db, exhibition_id)

    for k, v in update_data.items():
        setattr(exhibition, k, v)
    db.commit()
    db.refresh(exhibition)
    return exhibition


@router.post("/{exhibition_id}/zones", response_model=ZoneOut)
def create_zone(exhibition_id: int, data: ZoneCreate, db: Session = Depends(get_db)):
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        raise HTTPException(status_code=404, detail="展览不存在")
    if is_exhibition_locked(exhibition):
        raise HTTPException(
            status_code=400,
            detail=f"展览「{exhibition.title}」状态为「{exhibition.status}」，不可新增展区",
        )
    zone = ExhibitionZone(exhibition_id=exhibition_id, **data.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone


@router.get("/{exhibition_id}/zones", response_model=list[ZoneOut])
def list_zones(exhibition_id: int, db: Session = Depends(get_db)):
    return list_zones_for_exhibition(db, exhibition_id)


@router.post("/{exhibition_id}/zones/{zone_id}/placements", response_model=PlacementOut)
def create_placement(
    exhibition_id: int,
    zone_id: int,
    data: PlacementCreate,
    validate: bool = True,
    db: Session = Depends(get_db),
):
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        raise HTTPException(status_code=404, detail="展览不存在")

    if is_exhibition_locked(exhibition):
        raise HTTPException(
            status_code=400,
            detail=f"展览「{exhibition.title}」状态为「{exhibition.status}」，藏品锁定不许新增编排",
        )

    zone = get_zone_for_exhibition(db, zone_id, exhibition_id)
    if not zone:
        raise HTTPException(status_code=404, detail="展区不存在或不属于该展览")

    if validate:
        result = validate_placement(
            db, data.artifact_id, zone_id, exhibition_id, data.placed_date, data.removed_date
        )
        if not result.valid:
            raise HTTPException(
                status_code=409,
                detail=[{"rule": e.rule, "message": e.message} for e in result.errors],
            )

    schedule_result = check_schedule_conflict(
        db, data.artifact_id, exhibition_id, data.placed_date, data.removed_date or date(2099, 12, 31)
    )
    if not schedule_result.valid:
        raise HTTPException(
            status_code=409,
            detail=[{"rule": e.rule, "message": e.message} for e in schedule_result.errors],
        )

    if check_position_occupied(db, zone_id, data.position_code):
        raise HTTPException(status_code=409, detail=f"展位 {data.position_code} 已被占用")

    placement = ExhibitPlacement(zone_id=zone_id, **data.model_dump())
    db.add(placement)
    db.commit()
    db.refresh(placement)
    return placement


@router.get("/{exhibition_id}/placements", response_model=list[PlacementWithDetails])
def list_placements(exhibition_id: int, active_only: bool = True, db: Session = Depends(get_db)):
    placements = list_active_placements_for_exhibition(db, exhibition_id, active_only=active_only)
    return [build_placement_with_details(db, p) for p in placements]


@router.delete("/{exhibition_id}/placements/{placement_id}")
def remove_placement(exhibition_id: int, placement_id: int, db: Session = Depends(get_db)):
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        raise HTTPException(status_code=404, detail="展览不存在")
    if is_exhibition_locked(exhibition):
        raise HTTPException(
            status_code=400,
            detail=f"展览「{exhibition.title}」状态为「{exhibition.status}」，藏品锁定不可移除编排",
        )

    placement = get_placement(db, placement_id)
    if not placement:
        raise HTTPException(status_code=404, detail="展位编排不存在")

    artifact_id = placement.artifact_id

    placement.is_active = False
    placement.removed_date = date.today()
    db.flush()

    if not has_other_active_placements(
        db, artifact_id, exclude_exhibition_id=exhibition_id, exclude_placement_id=placement_id
    ):
        artifact = get_artifact(db, artifact_id)
        if artifact:
            artifact.status = "在库"

    db.commit()
    return {"message": "已撤展"}


@router.post("/{exhibition_id}/validate-placement", response_model=ValidationResult)
def validate_placement_endpoint(
    exhibition_id: int,
    zone_id: int,
    data: PlacementCreate,
    db: Session = Depends(get_db),
):
    return validate_placement(
        db, data.artifact_id, zone_id, exhibition_id, data.placed_date, data.removed_date
    )


@router.post("/{exhibition_id}/check-schedule", response_model=ValidationResult)
def check_schedule_endpoint(
    exhibition_id: int,
    artifact_id: int,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
):
    return check_schedule_conflict(db, artifact_id, exhibition_id, start_date, end_date)


@router.get("/schedule/detect-conflicts", response_model=list[ScheduleConflictOut], tags=["档期协调"])
def detect_conflicts_endpoint(
    artifact_id: int | None = None,
    auto_save: bool = True,
    db: Session = Depends(get_db),
):
    """
    检测珍贵藏品（一级、二级）的跨展览档期冲突
    - 可选指定单个藏品ID，默认检测所有珍贵藏品
    - auto_save: 是否自动保存冲突记录到数据库
    """
    try:
        return detect_precious_artifact_conflicts(db, artifact_id=artifact_id, auto_save=auto_save)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"冲突检测失败: {str(e)}")


@router.get("/schedule/coordination-suggestions", response_model=CoordinationSuggestionResponse, tags=["档期协调"])
def get_coordination_suggestions_endpoint(
    sort_by: str = Query("level", description="排序方式: level(按展览等级) 或 date(按开展日期)"),
    db: Session = Depends(get_db),
):
    """
    生成档期协调建议
    - sort_by: level - 按展览等级优先级排序；date - 按开展日期排序
    - 建议中会明确哪个展览优先使用，以及协调建议
    """
    if sort_by not in ["level", "date"]:
        raise HTTPException(status_code=400, detail="sort_by 参数只能是 'level' 或 'date'")
    try:
        return generate_coordination_suggestions(db, sort_by=sort_by)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成协调建议失败: {str(e)}")


@router.post("/schedule/transfer", response_model=ScheduleTransferOut, tags=["档期协调"])
def transfer_artifact_schedule_endpoint(
    request: ScheduleTransferRequest,
    db: Session = Depends(get_db),
):
    """
    将某件藏品的档期从一个展览调剂给另一个展览
    - 自动将源展览中的编排标记为已撤展
    - 在目标展览中创建新的编排
    - 自动更新相关冲突记录状态为已协调
    """
    try:
        return transfer_artifact_schedule(db, request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"档期调剂失败: {str(e)}")


@router.get("/schedule/conflict-records", response_model=list[ScheduleConflictOut], tags=["档期协调"])
def get_conflict_records_endpoint(
    status: str | None = Query(None, description="按状态筛选: 待协调/协调中/已协调"),
    artifact_id: int | None = None,
    db: Session = Depends(get_db),
):
    """
    查询冲突协调记录列表
    - 可按状态和藏品ID筛选
    - 按创建时间倒序排列
    """
    try:
        return list_conflict_records(db, status=status, artifact_id=artifact_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询冲突记录失败: {str(e)}")


@router.put("/schedule/conflicts/{conflict_id}/resolve", response_model=ScheduleConflictOut, tags=["档期协调"])
def resolve_conflict_endpoint(
    conflict_id: int,
    request: ConflictResolutionRequest,
    db: Session = Depends(get_db),
):
    """
    手动标记冲突记录为已协调
    - 提供协调说明和状态
    """
    try:
        return resolve_conflict(db, conflict_id, request.resolution, request.status)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新冲突记录失败: {str(e)}")


@router.get("/schedule/transfer-records", response_model=list[ScheduleTransferOut], tags=["档期协调"])
def get_transfer_records_endpoint(
    artifact_id: int | None = None,
    from_exhibition_id: int | None = None,
    to_exhibition_id: int | None = None,
    db: Session = Depends(get_db),
):
    """
    查询档期调剂历史记录
    - 可按藏品ID、源展览ID、目标展览ID筛选
    - 按创建时间倒序排列
    """
    try:
        return list_transfer_records(
            db,
            artifact_id=artifact_id,
            from_exhibition_id=from_exhibition_id,
            to_exhibition_id=to_exhibition_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询调剂记录失败: {str(e)}")

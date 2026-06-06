from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import ScheduleTransferRecord
from schemas import GradeCountStat, ZoneDensityStat, LoanFrequencyStat, CrossExhibitionLoanStat
from services.queries import (
    get_exhibition,
    get_zone,
    get_artifact,
    list_zones_for_exhibition,
    get_exhibition_grade_counts,
    get_zone_artifact_count,
    get_loan_frequency_stats,
    list_precious_artifacts,
    get_artifact_placements,
    get_artifact_transfer_count,
    get_precious_artifact_transfer_ids,
    get_all_transfer_records,
)

router = APIRouter(prefix="/statistics", tags=["统计分析"])


@router.get("/exhibition/{exhibition_id}/grade-counts", response_model=list[GradeCountStat])
def exhibition_grade_counts(exhibition_id: int, db: Session = Depends(get_db)):
    results = get_exhibition_grade_counts(db, exhibition_id)
    return [GradeCountStat(grade=r[0], count=r[1]) for r in results]


@router.get("/exhibition/{exhibition_id}/zone-density", response_model=list[ZoneDensityStat])
def exhibition_zone_density(exhibition_id: int, db: Session = Depends(get_db)):
    exhibition = get_exhibition(db, exhibition_id)
    if not exhibition:
        return []

    zones = list_zones_for_exhibition(db, exhibition_id)

    results = []
    for z in zones:
        count = get_zone_artifact_count(db, z.id)
        results.append(
            ZoneDensityStat(
                zone_id=z.id,
                zone_name=z.name,
                exhibition_title=exhibition.title,
                artifact_count=count,
            )
        )
    return results


@router.get("/loan-frequency", response_model=list[LoanFrequencyStat])
def loan_frequency(db: Session = Depends(get_db)):
    results = get_loan_frequency_stats(db)
    return [
        LoanFrequencyStat(artifact_id=r[0], artifact_name=r[1], loan_count=r[2]) for r in results
    ]


@router.get("/precious-artifacts/cross-exhibition-loan", response_model=list[CrossExhibitionLoanStat], tags=["档期协调"])
def precious_artifacts_cross_exhibition_loan(
    min_loan_count: int = 2,
    db: Session = Depends(get_db),
):
    """
    统计珍贵藏品（一级、二级）的跨展览借展频次
    - min_loan_count: 最小借展次数，默认只显示借展2次以上的藏品
    - 包含：总借展次数、跨展览次数、参与的展览列表、最近一次借展日期
    """
    precious_artifacts = list_precious_artifacts(db)

    results = []
    for artifact in precious_artifacts:
        placements = get_artifact_placements(db, artifact.id)

        if len(placements) < min_loan_count:
            continue

        exhibition_ids = set()
        exhibition_titles = set()
        last_loan_date = None

        for p in placements:
            zone = get_zone(db, p.zone_id)
            if zone:
                exhibition = get_exhibition(db, zone.exhibition_id)
                if exhibition:
                    exhibition_ids.add(exhibition.id)
                    exhibition_titles.add(exhibition.title)
                    if last_loan_date is None or p.placed_date > last_loan_date:
                        last_loan_date = p.placed_date

        transfer_count = get_artifact_transfer_count(db, artifact.id)

        results.append(
            CrossExhibitionLoanStat(
                artifact_id=artifact.id,
                artifact_name=artifact.name,
                artifact_grade=artifact.grade,
                total_loan_count=len(placements),
                cross_exhibition_count=len(exhibition_ids),
                involved_exhibitions=sorted(list(exhibition_titles)),
                last_loan_date=last_loan_date,
            )
        )

    results.sort(key=lambda x: (x.cross_exhibition_count, x.total_loan_count), reverse=True)
    return results


@router.get("/schedule-transfer/summary", tags=["档期协调"])
def schedule_transfer_summary(db: Session = Depends(get_db)):
    """
    档期调剂统计摘要
    - 总调剂次数
    - 涉及珍贵藏品数量
    - 涉及展览数量
    """
    total_transfers = db.query(func.count(ScheduleTransferRecord.id)).scalar() or 0

    precious_artifact_ids = get_precious_artifact_transfer_ids(db)
    precious_count = len(precious_artifact_ids)

    exhibition_ids = set()
    transfers = get_all_transfer_records(db)
    for t in transfers:
        exhibition_ids.add(t.from_exhibition_id)
        exhibition_ids.add(t.to_exhibition_id)

    return {
        "total_transfers": total_transfers,
        "precious_artifact_involved": precious_count,
        "exhibition_involved": len(exhibition_ids),
    }

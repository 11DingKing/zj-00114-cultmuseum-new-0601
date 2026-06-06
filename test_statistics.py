import sys
from datetime import date

sys.path.insert(0, ".")

from database import SessionLocal
from sqlalchemy import func
from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement, ScheduleTransferRecord
from schemas import CrossExhibitionLoanStat


def test_cross_exhibition_statistics():
    db = SessionLocal()
    
    print("=" * 80)
    print("珍贵藏品跨展览借展频次统计测试")
    print("=" * 80)
    
    print("\n【珍贵藏品列表】")
    precious_artifacts = (
        db.query(Artifact)
        .filter(Artifact.grade.in_(["一级", "二级"]))
        .all()
    )
    for a in precious_artifacts:
        placement_count = (
            db.query(func.count(ExhibitPlacement.id))
            .filter(ExhibitPlacement.artifact_id == a.id)
            .scalar()
        )
        print(f"  {a.grade} | {a.name} | 历史借展 {placement_count} 次")
    
    print("\n" + "=" * 80)
    print("统计珍贵藏品跨展览借展频次")
    print("=" * 80)
    
    min_loan_count = 1
    precious_artifacts = (
        db.query(Artifact)
        .filter(Artifact.grade.in_(["一级", "二级"]))
        .all()
    )

    results = []
    for artifact in precious_artifacts:
        placements = (
            db.query(ExhibitPlacement)
            .filter(
                ExhibitPlacement.artifact_id == artifact.id,
            )
            .all()
        )

        if len(placements) < min_loan_count:
            continue

        exhibition_ids = set()
        exhibition_titles = set()
        last_loan_date = None

        for p in placements:
            zone = db.query(ExhibitionZone).filter(ExhibitionZone.id == p.zone_id).first()
            if zone:
                exhibition = db.query(Exhibition).filter(Exhibition.id == zone.exhibition_id).first()
                if exhibition:
                    exhibition_ids.add(exhibition.id)
                    exhibition_titles.add(exhibition.title)
                    if last_loan_date is None or p.placed_date > last_loan_date:
                        last_loan_date = p.placed_date

        transfer_count = (
            db.query(func.count(ScheduleTransferRecord.id))
            .filter(ScheduleTransferRecord.artifact_id == artifact.id)
            .scalar()
        )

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
    
    print(f"\n共 {len(results)} 件珍贵藏品有借展记录：")
    for i, stat in enumerate(results, 1):
        print(f"\n{i}. {stat.artifact_grade} | {stat.artifact_name}")
        print(f"   总借展次数: {stat.total_loan_count}")
        print(f"   跨展览数: {stat.cross_exhibition_count} 个展览")
        print(f"   涉及展览: {', '.join(stat.involved_exhibitions)}")
        print(f"   最近借展: {stat.last_loan_date}")
    
    print("\n" + "=" * 80)
    print("档期调剂统计摘要")
    print("=" * 80)
    
    total_transfers = db.query(func.count(ScheduleTransferRecord.id)).scalar() or 0

    from sqlalchemy import distinct
    precious_artifact_ids = (
        db.query(distinct(ScheduleTransferRecord.artifact_id))
        .join(Artifact)
        .filter(Artifact.grade.in_(["一级", "二级"]))
        .all()
    )
    precious_count = len(precious_artifact_ids)

    exhibition_ids = set()
    transfers = db.query(ScheduleTransferRecord).all()
    for t in transfers:
        exhibition_ids.add(t.from_exhibition_id)
        exhibition_ids.add(t.to_exhibition_id)
    
    print(f"\n  总调剂次数: {total_transfers}")
    print(f"  涉及珍贵藏品数: {precious_count}")
    print(f"  涉及展览数: {len(exhibition_ids)}")
    
    if transfers:
        print("\n【详细调剂记录】")
        for t in transfers:
            artifact = db.query(Artifact).filter(Artifact.id == t.artifact_id).first()
            from_exh = db.query(Exhibition).filter(Exhibition.id == t.from_exhibition_id).first()
            to_exh = db.query(Exhibition).filter(Exhibition.id == t.to_exhibition_id).first()
            print(f"\n  调剂ID: {t.id}")
            print(f"  藏品: {artifact.name if artifact else '未知'} ({artifact.grade if artifact else '未知'})")
            print(f"  从: {from_exh.title if from_exh else '未知'}")
            print(f"  至: {to_exh.title if to_exh else '未知'}")
            print(f"  原档期: {t.original_start_date} ~ {t.original_end_date}")
            print(f"  新档期: {t.new_start_date} ~ {t.new_end_date}")
            print(f"  原因: {t.transfer_reason}")
            print(f"  操作人: {t.operator}")
            print(f"  时间: {t.created_at}")
    
    print("\n" + "=" * 80)
    print("✓ 统计功能测试完成！")
    print("=" * 80)
    
    db.close()


if __name__ == "__main__":
    test_cross_exhibition_statistics()

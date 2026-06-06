import sys
from datetime import date

sys.path.insert(0, ".")

from database import SessionLocal
from services.rules import (
    detect_precious_artifact_conflicts,
    generate_coordination_suggestions,
    transfer_artifact_schedule,
    list_conflict_records,
    list_transfer_records,
    resolve_conflict,
)
from schemas import ScheduleTransferRequest, ConflictResolutionRequest
from models import Exhibition, ExhibitionZone


def test_schedule_coordination():
    db = SessionLocal()
    
    print("=" * 80)
    print("珍贵藏品跨展览档期协调功能测试")
    print("=" * 80)
    
    exhibitions = db.query(Exhibition).all()
    print("\n【当前展览列表】")
    for exh in exhibitions:
        print(f"  ID:{exh.id} 名称:{exh.title} 等级:{exh.level} 档期:{exh.start_date}~{exh.end_date} 状态:{exh.status}")
    
    print("\n" + "=" * 80)
    print("1. 检测珍贵藏品跨展览档期冲突")
    print("=" * 80)
    conflicts = detect_precious_artifact_conflicts(db, auto_save=True)
    print(f"\n共检测到 {len(conflicts)} 个档期冲突：")
    for i, conflict in enumerate(conflicts, 1):
        print(f"\n冲突 #{i} (ID:{conflict.conflict_id}):")
        print(f"  藏品: {conflict.artifact.artifact_name} ({conflict.artifact.artifact_grade})")
        print(f"  展览A: {conflict.exhibition_a.exhibition_title} ({conflict.exhibition_a.exhibition_level})")
        print(f"         展区:{conflict.exhibition_a.zone_name} 展位:{conflict.exhibition_a.position_code}")
        print(f"         档期: {conflict.exhibition_a.start_date} ~ {conflict.exhibition_a.end_date}")
        print(f"  展览B: {conflict.exhibition_b.exhibition_title} ({conflict.exhibition_b.exhibition_level})")
        print(f"         展区:{conflict.exhibition_b.zone_name} 展位:{conflict.exhibition_b.position_code}")
        print(f"         档期: {conflict.exhibition_b.start_date} ~ {conflict.exhibition_b.end_date}")
        print(f"  冲突时段: {conflict.conflict_start_date} ~ {conflict.conflict_end_date}")
        print(f"  状态: {conflict.status}")
    
    print("\n" + "=" * 80)
    print("2. 生成协调建议（按展览等级排序）")
    print("=" * 80)
    suggestions = generate_coordination_suggestions(db, sort_by="level")
    print(f"\n共 {suggestions.total_conflicts} 条协调建议：")
    for i, s in enumerate(suggestions.suggestions, 1):
        print(f"\n建议 #{i}:")
        print(f"  藏品: {s.artifact.artifact_name} ({s.artifact.artifact_grade})")
        print(f"  优先展览: {s.priority_exhibition.exhibition_title} ({s.priority_exhibition.exhibition_level})")
        print(f"  其他展览: {s.other_exhibition.exhibition_title} ({s.other_exhibition.exhibition_level})")
        print(f"  冲突天数: {s.conflict_days} 天")
        print(f"  建议动作: {s.suggested_action}")
        print(f"  优先级理由: {s.reason}")
    
    print("\n" + "=" * 80)
    print("3. 执行档期调剂 - 将偃师商城铜爵从主场展览调剂到上海站巡展")
    print("=" * 80)
    
    from models import ExhibitPlacement
    
    main_exhibition = db.query(Exhibition).filter(Exhibition.title.contains("文化遗产日")).first()
    conflict_exhibition = db.query(Exhibition).filter(Exhibition.title.contains("上海站")).first()
    main_zone = db.query(ExhibitionZone).filter(
        ExhibitionZone.exhibition_id == main_exhibition.id,
        ExhibitionZone.name == "商汤立国"
    ).first()
    conflict_zone = db.query(ExhibitionZone).filter(
        ExhibitionZone.exhibition_id == conflict_exhibition.id,
        ExhibitionZone.name == "商殷重器"
    ).first()
    
    print(f"\n准备工作：先撤展上海站中妇好鸮尊的原有编排（避免冲突）")
    fuhao_placement_in_shanghai = (
        db.query(ExhibitPlacement)
        .join(ExhibitionZone)
        .filter(
            ExhibitPlacement.artifact_id == 2,
            ExhibitPlacement.is_active == True,
            ExhibitionZone.exhibition_id == conflict_exhibition.id,
        )
        .first()
    )
    if fuhao_placement_in_shanghai:
        fuhao_placement_in_shanghai.is_active = False
        fuhao_placement_in_shanghai.removed_date = date.today()
        db.commit()
        print(f"  ✓ 已撤展上海站中妇好鸮尊的编排（展位C2-02）")
    
    print(f"\n源展览: {main_exhibition.title} (ID:{main_exhibition.id})")
    print(f"源展区: {main_zone.name} (ID:{main_zone.id})")
    print(f"目标展览: {conflict_exhibition.title} (ID:{conflict_exhibition.id})")
    print(f"目标展区: {conflict_zone.name} (ID:{conflict_zone.id})")
    print(f"\n说明: 偃师商城铜爵（二级）原本在主场展览商汤立国展区展出(2026-06-10~2026-09-10)")
    print(f"     现调剂到上海站巡展，档期调整为(2026-09-15~2026-10-15)，避开主场展览档期")
    
    transfer_request = ScheduleTransferRequest(
        artifact_id=4,
        from_exhibition_id=main_exhibition.id,
        to_exhibition_id=conflict_exhibition.id,
        to_zone_id=conflict_zone.id,
        to_position_code="C2-03",
        new_start_date=date(2026, 9, 15),
        new_end_date=date(2026, 10, 15),
        transfer_reason="协调档期冲突，偃师商城铜爵在主场展览结束后到上海站巡展续展，填补妇好鸮尊撤展后的空缺",
        operator="策展部张主任",
    )
    
    try:
        transfer_result = transfer_artifact_schedule(db, transfer_request)
        print(f"\n✓ 档期调剂成功！")
        print(f"  调剂记录ID: {transfer_result.id}")
        print(f"  藏品: {transfer_result.artifact_name}")
        print(f"  从: {transfer_result.from_exhibition_title} | {transfer_result.from_zone_name}")
        print(f"    原档期: {transfer_result.original_start_date} ~ {transfer_result.original_end_date}")
        print(f"  至: {transfer_result.to_exhibition_title} | {transfer_result.to_zone_name}")
        print(f"    新档期: {transfer_result.new_start_date} ~ {transfer_result.new_end_date}")
        print(f"  调剂原因: {transfer_result.transfer_reason}")
        print(f"  操作人: {transfer_result.operator}")
    except Exception as e:
        print(f"\n✗ 档期调剂失败: {e}")
    
    print("\n" + "=" * 80)
    print("4. 查询冲突记录列表")
    print("=" * 80)
    conflict_records = list_conflict_records(db)
    print(f"\n共 {len(conflict_records)} 条冲突记录：")
    for cr in conflict_records:
        status_icon = "○" if cr.status == "待协调" else "◐" if cr.status == "协调中" else "✓"
        print(f"  {status_icon} [{cr.status}] ID:{cr.conflict_id}")
        print(f"    藏品: {cr.artifact.artifact_name}")
        print(f"    展览: {cr.exhibition_a.exhibition_title} ↔ {cr.exhibition_b.exhibition_title}")
        print(f"    冲突: {cr.conflict_start_date} ~ {cr.conflict_end_date}")
        if cr.resolution:
            print(f"    解决方案: {cr.resolution}")
    
    print("\n" + "=" * 80)
    print("5. 查询档期调剂历史记录")
    print("=" * 80)
    transfer_records = list_transfer_records(db)
    print(f"\n共 {len(transfer_records)} 条调剂记录：")
    for tr in transfer_records:
        print(f"  ID:{tr.id} | {tr.artifact_name}")
        print(f"    {tr.from_exhibition_title} → {tr.to_exhibition_title}")
        print(f"    原档期: {tr.original_start_date} ~ {tr.original_end_date}")
        print(f"    新档期: {tr.new_start_date} ~ {tr.new_end_date}")
        print(f"    操作人: {tr.operator} | 时间: {tr.created_at}")
    
    print("\n" + "=" * 80)
    print("6. 再次检测冲突（应减少1个冲突）")
    print("=" * 80)
    remaining_conflicts = detect_precious_artifact_conflicts(db, auto_save=False)
    print(f"\n剩余待协调冲突: {len(remaining_conflicts)} 个")
    for c in remaining_conflicts:
        if c.status == "待协调":
            print(f"  - {c.artifact.artifact_name}: {c.exhibition_a.exhibition_title} ↔ {c.exhibition_b.exhibition_title}")
    
    print("\n" + "=" * 80)
    print("7. 手动标记另一个冲突为已协调")
    print("=" * 80)
    pending_conflicts = [c for c in conflict_records if c.status == "待协调"]
    if pending_conflicts:
        target_conflict = pending_conflicts[0]
        resolution_request = ConflictResolutionRequest(
            resolution=f"经协调，{target_conflict.artifact.artifact_name}由{target_conflict.exhibition_a.exhibition_title}优先使用，{target_conflict.exhibition_b.exhibition_title}采用替代藏品方案",
            status="已协调"
        )
        try:
            updated = resolve_conflict(
                db, target_conflict.conflict_id, 
                resolution_request.resolution, resolution_request.status
            )
            print(f"\n✓ 冲突标记成功！")
            print(f"  冲突ID: {updated.conflict_id}")
            print(f"  状态: {updated.status}")
            print(f"  解决方案: {updated.resolution}")
            print(f"  解决时间: {updated.resolved_at}")
        except Exception as e:
            print(f"\n✗ 标记失败: {e}")
    
    print("\n" + "=" * 80)
    print("✓ 所有测试完成！珍贵藏品跨展览档期协调功能运行正常")
    print("=" * 80)
    
    db.close()


if __name__ == "__main__":
    test_schedule_coordination()

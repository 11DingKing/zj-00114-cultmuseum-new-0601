import sys
from datetime import date, timedelta

sys.path.insert(0, ".")

from database import SessionLocal, engine, Base
from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement

Base.metadata.create_all(bind=engine)


def seed():
    db = SessionLocal()

    existing = db.query(Artifact).first()
    if existing:
        print("种子数据已存在，跳过")
        db.close()
        return

    artifacts_data = [
        Artifact(
            name="司母戊鼎",
            era="商代晚期",
            excavation_site="河南安阳殷墟",
            material="青铜",
            grade="一级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
            max_display_days=90,
        ),
        Artifact(
            name="妇好鸮尊",
            era="商代晚期",
            excavation_site="河南安阳殷墟妇好墓",
            material="青铜",
            grade="一级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
            max_display_days=90,
        ),
        Artifact(
            name="二里头绿松石龙形器",
            era="夏代",
            excavation_site="河南偃师二里头遗址",
            material="绿松石",
            grade="一级",
            storage_room="B区玉石器库房",
            status="在库",
            light_sensitivity="高",
            source="馆藏",
            max_display_days=90,
        ),
        Artifact(
            name="偃师商城铜爵",
            era="商代早期",
            excavation_site="河南偃师商城遗址",
            material="青铜",
            grade="二级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
        ),
        Artifact(
            name="郑州商城陶鬲",
            era="商代中期",
            excavation_site="河南郑州商城遗址",
            material="陶",
            grade="三级",
            storage_room="C区陶器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
        ),
        Artifact(
            name="殷墟甲骨卜辞",
            era="商代晚期",
            excavation_site="河南安阳殷墟",
            material="龟甲兽骨",
            grade="一级",
            storage_room="D区甲骨库房",
            status="在库",
            light_sensitivity="高",
            source="馆藏",
            max_display_days=60,
        ),
        Artifact(
            name="妇好玉凤",
            era="商代晚期",
            excavation_site="河南安阳殷墟妇好墓",
            material="玉",
            grade="一级",
            storage_room="B区玉石器库房",
            status="在库",
            light_sensitivity="高",
            source="馆藏",
            max_display_days=90,
        ),
        Artifact(
            name="盘龙城大铜鼎",
            era="商代中期",
            excavation_site="湖北黄陂盘龙城遗址",
            material="青铜",
            grade="二级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
        ),
        Artifact(
            name="三星堆青铜面具",
            era="商代晚期",
            excavation_site="四川广汉三星堆遗址",
            material="青铜",
            grade="一级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="外借",
            loan_return_date=date(2027, 3, 1),
            max_display_days=90,
        ),
        Artifact(
            name="二里头铜牌饰",
            era="夏代",
            excavation_site="河南偃师二里头遗址",
            material="青铜镶嵌绿松石",
            grade="二级",
            storage_room="B区玉石器库房",
            status="在库",
            light_sensitivity="高",
            source="馆藏",
        ),
        Artifact(
            name="殷墟车马坑青铜构件",
            era="商代晚期",
            excavation_site="河南安阳殷墟",
            material="青铜",
            grade="三级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
        ),
        Artifact(
            name="偃师二里头陶爵",
            era="夏代",
            excavation_site="河南偃师二里头遗址",
            material="陶",
            grade="三级",
            storage_room="C区陶器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
        ),
        Artifact(
            name="金沙遗址太阳神鸟金箔",
            era="商代晚期",
            excavation_site="四川成都金沙遗址",
            material="金",
            grade="一级",
            storage_room="A区金器库房",
            status="在库",
            light_sensitivity="低",
            source="外借",
            loan_return_date=date(2026, 8, 15),
            max_display_days=90,
        ),
        Artifact(
            name="曾侯乙编钟复制件",
            era="战国",
            excavation_site="湖北随州擂鼓墩",
            material="青铜",
            grade="一级",
            storage_room="A区青铜器库房",
            status="在库",
            light_sensitivity="低",
            source="馆藏",
            max_display_days=90,
        ),
        Artifact(
            name="马王堆汉墓帛画",
            era="西汉",
            excavation_site="湖南长沙马王堆",
            material="丝帛",
            grade="一级",
            storage_room="E区纺织品库房",
            status="在库",
            light_sensitivity="高",
            source="馆藏",
            max_display_days=30,
        ),
    ]

    for a in artifacts_data:
        db.add(a)
    db.flush()

    exhibition1 = Exhibition(
        title="寻绎夏商——文化遗产日主场城市主题展览",
        theme="寻绎夏商",
        narrative_line="从夏代都邑文明到商代礼乐盛世，沿展线依次呈现：先夏探源→夏都遗珍→商汤立国→殷商辉煌→礼乐传承，系统展示夏商文明的演进脉络与辉煌成就",
        start_date=date(2026, 6, 10),
        end_date=date(2026, 9, 10),
        status="策展方案报审",
        level="A级",
    )
    db.add(exhibition1)
    db.flush()

    exhibition2 = Exhibition(
        title="长江流域青铜文明特展",
        theme="青铜文明",
        narrative_line="展示长江流域从三星堆到金沙的青铜文明发展脉络",
        start_date=date(2026, 10, 1),
        end_date=date(2027, 1, 15),
        status="策展方案报审",
        level="B级",
    )
    db.add(exhibition2)
    db.flush()

    historical_exhibition = Exhibition(
        title="2025年度馆藏精品展",
        theme="馆藏精品",
        narrative_line="2025年度馆藏精品回顾展",
        start_date=date(2025, 3, 1),
        end_date=date(2025, 6, 1),
        status="撤展",
        level="B级",
    )

    conflict_exhibition = Exhibition(
        title="夏商文明珍宝巡展（上海站）",
        theme="夏商珍宝",
        narrative_line="夏商时期珍贵文物全国巡展上海站",
        start_date=date(2026, 7, 15),
        end_date=date(2026, 10, 15),
        status="策展方案报审",
        level="A级",
    )
    db.add(historical_exhibition)
    db.flush()
    db.add(conflict_exhibition)
    db.flush()

    zones_data1 = [
        ExhibitionZone(
            exhibition_id=exhibition1.id,
            name="先夏探源",
            sequence_order=1,
            light_level="中等",
        ),
        ExhibitionZone(
            exhibition_id=exhibition1.id,
            name="夏都遗珍",
            sequence_order=2,
            light_level="弱光",
        ),
        ExhibitionZone(
            exhibition_id=exhibition1.id,
            name="商汤立国",
            sequence_order=3,
            light_level="中等",
        ),
        ExhibitionZone(
            exhibition_id=exhibition1.id,
            name="殷商辉煌",
            sequence_order=4,
            light_level="强光",
        ),
        ExhibitionZone(
            exhibition_id=exhibition1.id,
            name="礼乐传承",
            sequence_order=5,
            light_level="中等",
        ),
    ]
    for z in zones_data1:
        db.add(z)
    db.flush()

    zones_data2 = [
        ExhibitionZone(
            exhibition_id=exhibition2.id,
            name="古蜀秘境",
            sequence_order=1,
            light_level="中等",
        ),
        ExhibitionZone(
            exhibition_id=exhibition2.id,
            name="金沙遗珍",
            sequence_order=2,
            light_level="弱光",
        ),
    ]
    for z in zones_data2:
        db.add(z)
    db.flush()

    historical_zones = [
        ExhibitionZone(
            exhibition_id=historical_exhibition.id,
            name="精品展区",
            sequence_order=1,
            light_level="中等",
        ),
    ]
    for z in historical_zones:
        db.add(z)
    db.flush()

    conflict_zones = [
        ExhibitionZone(
            exhibition_id=conflict_exhibition.id,
            name="夏都瑰宝",
            sequence_order=1,
            light_level="弱光",
        ),
        ExhibitionZone(
            exhibition_id=conflict_exhibition.id,
            name="商殷重器",
            sequence_order=2,
            light_level="中等",
        ),
    ]
    for z in conflict_zones:
        db.add(z)
    db.flush()

    placements_data1 = [
        ExhibitPlacement(
            zone_id=zones_data1[0].id,
            artifact_id=artifacts_data[2].id,
            position_code="A1-01",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[0].id,
            artifact_id=artifacts_data[9].id,
            position_code="A1-02",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[1].id,
            artifact_id=artifacts_data[11].id,
            position_code="A2-01",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[2].id,
            artifact_id=artifacts_data[3].id,
            position_code="A3-01",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[2].id,
            artifact_id=artifacts_data[7].id,
            position_code="A3-02",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[3].id,
            artifact_id=artifacts_data[0].id,
            position_code="A4-01",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[3].id,
            artifact_id=artifacts_data[1].id,
            position_code="A4-02",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[3].id,
            artifact_id=artifacts_data[5].id,
            position_code="A4-03",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[4].id,
            artifact_id=artifacts_data[6].id,
            position_code="A5-01",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[4].id,
            artifact_id=artifacts_data[8].id,
            position_code="A5-02",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
        ExhibitPlacement(
            zone_id=zones_data1[4].id,
            artifact_id=artifacts_data[10].id,
            position_code="A5-03",
            is_active=True,
            placed_date=date(2026, 6, 10),
        ),
    ]
    for p in placements_data1:
        db.add(p)

    placements_data2 = [
        ExhibitPlacement(
            zone_id=zones_data2[0].id,
            artifact_id=artifacts_data[12].id,
            position_code="B1-01",
            is_active=True,
            placed_date=date(2026, 10, 1),
        ),
    ]
    for p in placements_data2:
        db.add(p)

    historical_placements = [
        ExhibitPlacement(
            zone_id=historical_zones[0].id,
            artifact_id=artifacts_data[13].id,
            position_code="H1-01",
            is_active=False,
            placed_date=date(2025, 3, 1),
            removed_date=date(2025, 6, 1),
        ),
        ExhibitPlacement(
            zone_id=historical_zones[0].id,
            artifact_id=artifacts_data[14].id,
            position_code="H1-02",
            is_active=False,
            placed_date=date(2025, 3, 1),
            removed_date=date(2025, 6, 1),
        ),
    ]
    for p in historical_placements:
        db.add(p)

    conflict_placements = [
        ExhibitPlacement(
            zone_id=conflict_zones[0].id,
            artifact_id=artifacts_data[2].id,
            position_code="C1-01",
            is_active=True,
            placed_date=date(2026, 7, 15),
        ),
        ExhibitPlacement(
            zone_id=conflict_zones[0].id,
            artifact_id=artifacts_data[5].id,
            position_code="C1-02",
            is_active=True,
            placed_date=date(2026, 7, 15),
        ),
        ExhibitPlacement(
            zone_id=conflict_zones[1].id,
            artifact_id=artifacts_data[0].id,
            position_code="C2-01",
            is_active=True,
            placed_date=date(2026, 7, 15),
        ),
        ExhibitPlacement(
            zone_id=conflict_zones[1].id,
            artifact_id=artifacts_data[1].id,
            position_code="C2-02",
            is_active=True,
            placed_date=date(2026, 7, 15),
        ),
    ]
    for p in conflict_placements:
        db.add(p)

    db.commit()
    print("种子数据写入完成：")
    print(f"  藏品：{len(artifacts_data)} 件")
    print(f"  展览：4 个（2个当前展览 + 1个历史展览 + 1个冲突测试展览）")
    print(f"  展区：{len(zones_data1) + len(zones_data2) + len(historical_zones) + len(conflict_zones)} 个")
    print(f"  展位编排：{len(placements_data1) + len(placements_data2) + len(historical_placements) + len(conflict_placements)} 条")
    print("\n边界测试场景说明：")
    print("  1. 金沙遗址太阳神鸟金箔（外借，归还日2026-08-15）- 测试外借归还日校验")
    print("  2. 曾侯乙编钟复制件（历史展出92天）- 测试一级文物展期上限校验")
    print("  3. 马王堆汉墓帛画（历史展出92天，上限30天）- 测试一级文物展期上限校验")
    print("  4. 两个并行展览 - 测试跨展览时段唯一冲突校验")
    print("  5. 夏商文明珍宝巡展（上海站）- 与主场展览时间重叠，4件珍贵藏品冲突 - 测试档期协调功能")
    print("     冲突藏品：二里头绿松石龙形器、司母戊鼎、妇好鸮尊、殷墟甲骨卜辞")
    db.close()


if __name__ == "__main__":
    seed()

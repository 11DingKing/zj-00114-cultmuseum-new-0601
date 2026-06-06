from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime


class Artifact(Base):
    __tablename__ = "artifacts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    era = Column(String(100), nullable=False)
    excavation_site = Column(String(200), nullable=False)
    material = Column(String(100), nullable=False)
    grade = Column(String(20), nullable=False)
    storage_room = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="在库")
    light_sensitivity = Column(String(10), nullable=False, default="低")
    source = Column(String(20), nullable=False, default="馆藏")
    loan_return_date = Column(Date, nullable=True)
    max_display_days = Column(Integer, nullable=True)

    placements = relationship("ExhibitPlacement", back_populates="artifact")
    conflict_records = relationship("ScheduleConflictRecord", back_populates="artifact")
    transfer_records = relationship("ScheduleTransferRecord", foreign_keys="ScheduleTransferRecord.artifact_id", back_populates="artifact")


class Exhibition(Base):
    __tablename__ = "exhibitions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    theme = Column(String(200), nullable=False)
    narrative_line = Column(Text, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="策展方案报审")
    level = Column(String(20), nullable=False, default="B级")

    zones = relationship("ExhibitionZone", back_populates="exhibition", cascade="all, delete-orphan")
    conflict_records_as_a = relationship("ScheduleConflictRecord", foreign_keys="ScheduleConflictRecord.exhibition_a_id", back_populates="exhibition_a")
    conflict_records_as_b = relationship("ScheduleConflictRecord", foreign_keys="ScheduleConflictRecord.exhibition_b_id", back_populates="exhibition_b")
    transfer_records_from = relationship("ScheduleTransferRecord", foreign_keys="ScheduleTransferRecord.from_exhibition_id", back_populates="from_exhibition")
    transfer_records_to = relationship("ScheduleTransferRecord", foreign_keys="ScheduleTransferRecord.to_exhibition_id", back_populates="to_exhibition")


class ExhibitionZone(Base):
    __tablename__ = "exhibition_zones"

    id = Column(Integer, primary_key=True, index=True)
    exhibition_id = Column(Integer, ForeignKey("exhibitions.id"), nullable=False)
    name = Column(String(200), nullable=False)
    sequence_order = Column(Integer, nullable=False)
    light_level = Column(String(10), nullable=False, default="中等")

    exhibition = relationship("Exhibition", back_populates="zones")
    placements = relationship("ExhibitPlacement", back_populates="zone", cascade="all, delete-orphan")


class ExhibitPlacement(Base):
    __tablename__ = "exhibit_placements"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("exhibition_zones.id"), nullable=False)
    artifact_id = Column(Integer, ForeignKey("artifacts.id"), nullable=False)
    position_code = Column(String(50), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    placed_date = Column(Date, nullable=False)
    removed_date = Column(Date, nullable=True)

    zone = relationship("ExhibitionZone", back_populates="placements")
    artifact = relationship("Artifact", back_populates="placements")


class ScheduleConflictRecord(Base):
    __tablename__ = "schedule_conflict_records"

    id = Column(Integer, primary_key=True, index=True)
    artifact_id = Column(Integer, ForeignKey("artifacts.id"), nullable=False)
    exhibition_a_id = Column(Integer, ForeignKey("exhibitions.id"), nullable=False)
    exhibition_b_id = Column(Integer, ForeignKey("exhibitions.id"), nullable=False)
    conflict_start_date = Column(Date, nullable=False)
    conflict_end_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="待协调")
    resolution = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    resolved_at = Column(DateTime, nullable=True)

    artifact = relationship("Artifact", back_populates="conflict_records")
    exhibition_a = relationship("Exhibition", foreign_keys=[exhibition_a_id], back_populates="conflict_records_as_a")
    exhibition_b = relationship("Exhibition", foreign_keys=[exhibition_b_id], back_populates="conflict_records_as_b")


class ScheduleTransferRecord(Base):
    __tablename__ = "schedule_transfer_records"

    id = Column(Integer, primary_key=True, index=True)
    artifact_id = Column(Integer, ForeignKey("artifacts.id"), nullable=False)
    from_exhibition_id = Column(Integer, ForeignKey("exhibitions.id"), nullable=False)
    to_exhibition_id = Column(Integer, ForeignKey("exhibitions.id"), nullable=False)
    from_zone_id = Column(Integer, ForeignKey("exhibition_zones.id"), nullable=True)
    to_zone_id = Column(Integer, ForeignKey("exhibition_zones.id"), nullable=True)
    from_placement_id = Column(Integer, ForeignKey("exhibit_placements.id"), nullable=True)
    to_placement_id = Column(Integer, ForeignKey("exhibit_placements.id"), nullable=True)
    original_start_date = Column(Date, nullable=False)
    original_end_date = Column(Date, nullable=False)
    new_start_date = Column(Date, nullable=False)
    new_end_date = Column(Date, nullable=False)
    transfer_reason = Column(Text, nullable=True)
    operator = Column(String(100), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    artifact = relationship("Artifact", back_populates="transfer_records")
    from_exhibition = relationship("Exhibition", foreign_keys=[from_exhibition_id], back_populates="transfer_records_from")
    to_exhibition = relationship("Exhibition", foreign_keys=[to_exhibition_id], back_populates="transfer_records_to")
    from_zone = relationship("ExhibitionZone", foreign_keys=[from_zone_id])
    to_zone = relationship("ExhibitionZone", foreign_keys=[to_zone_id])
    from_placement = relationship("ExhibitPlacement", foreign_keys=[from_placement_id])
    to_placement = relationship("ExhibitPlacement", foreign_keys=[to_placement_id])

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable, Optional, List
from datetime import date
from sqlalchemy.orm import Session

from models import Artifact, Exhibition, ExhibitionZone, ExhibitPlacement
from schemas import ValidationResult, ValidationError


GRADE1_MAX_DISPLAY_DAYS = 90


@runtime_checkable
class PlacementRule(Protocol):
    rule_name: str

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
        ...


@dataclass
class RuleEngine:
    rules: List[PlacementRule] = field(default_factory=list)

    def add_rule(self, rule: PlacementRule) -> "RuleEngine":
        self.rules.append(rule)
        return self

    def add_rules(self, rules: List[PlacementRule]) -> "RuleEngine":
        self.rules.extend(rules)
        return self

    def validate(
        self,
        db: Session,
        artifact_id: int,
        zone_id: int,
        exhibition_id: int,
        placed_date: date,
        removed_date: Optional[date] = None,
        exclude_placement_id: Optional[int] = None,
    ) -> ValidationResult:
        errors: List[ValidationError] = []

        artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
        if not artifact:
            errors.append(ValidationError(rule="藏品不存在", message=f"藏品ID {artifact_id} 不存在"))
            return ValidationResult(valid=False, errors=errors)

        zone = db.query(ExhibitionZone).filter(ExhibitionZone.id == zone_id).first()
        if not zone:
            errors.append(ValidationError(rule="展区不存在", message=f"展区ID {zone_id} 不存在"))
            return ValidationResult(valid=False, errors=errors)

        exhibition = db.query(Exhibition).filter(Exhibition.id == exhibition_id).first()
        if not exhibition:
            errors.append(ValidationError(rule="展览不存在", message=f"展览ID {exhibition_id} 不存在"))
            return ValidationResult(valid=False, errors=errors)

        for rule in self.rules:
            error = rule.check(
                db=db,
                artifact=artifact,
                zone=zone,
                exhibition=exhibition,
                placed_date=placed_date,
                removed_date=removed_date,
                exclude_placement_id=exclude_placement_id,
            )
            if error:
                errors.append(error)

        return ValidationResult(valid=len(errors) == 0, errors=errors)

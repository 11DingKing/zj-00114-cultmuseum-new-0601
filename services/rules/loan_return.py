from datetime import date
from typing import Optional
from sqlalchemy.orm import Session

from models import Artifact, Exhibition, ExhibitionZone
from schemas import ValidationError
from services.rule_engine import PlacementRule


class LoanReturnRule(PlacementRule):
    rule_name = "外借归还"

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
        if artifact.source != "外借" or not artifact.loan_return_date:
            return None

        actual_end_date = removed_date or exhibition.end_date

        if actual_end_date > artifact.loan_return_date:
            return ValidationError(
                rule=self.rule_name,
                message=f"藏品「{artifact.name}」为外借藏品，归还日期为 {artifact.loan_return_date}，计划展出结束日期 {actual_end_date} 超过归还日，须在归还日前撤展",
            )

        if placed_date > artifact.loan_return_date:
            return ValidationError(
                rule=self.rule_name,
                message=f"藏品「{artifact.name}」为外借藏品，归还日期为 {artifact.loan_return_date}，计划展出开始日期 {placed_date} 已在归还日之后，无法排展",
            )
        return None

from typing import List
from services.rule_engine import RuleEngine, PlacementRule
from services.rules.light_sensitivity import LightSensitivityRule
from services.rules.exhibition_locked import ExhibitionLockedRule
from services.rules.unique_timeslot import UniqueTimeslotRule
from services.rules.loan_return import LoanReturnRule
from services.rules.grade1_display_limit import Grade1DisplayLimitRule


def default_placement_rules() -> List[PlacementRule]:
    return [
        LightSensitivityRule(),
        ExhibitionLockedRule(),
        UniqueTimeslotRule(),
        LoanReturnRule(),
        Grade1DisplayLimitRule(),
    ]


def create_rule_engine(rules: List[PlacementRule] | None = None) -> RuleEngine:
    engine = RuleEngine()
    if rules is None:
        engine.add_rules(default_placement_rules())
    else:
        engine.add_rules(rules)
    return engine

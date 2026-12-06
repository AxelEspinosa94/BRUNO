import os

from app.utils.catalog_loader import load_catalog
from app.utils.rule_loader import load_rule
from core.exceptions import CatalogLoadError, ValidationError
from core.ode_bvp.ode_bvp import BVP


class BVPValidator:
    """
    Method-level validation for two-point boundary value problems.

    Rules raise ValidationError for conditions that would make the computation
    fail (e.g. no interior nodes, coefficients that are not finite on the mesh)
    and return warnings for conditions that are sufficient but not necessary
    (uniqueness, diagonal dominance). Warnings are collected in self.warnings
    and forwarded by NumericalMethod to the outcome.

    Each rule is called as rule(problem, params), where problem is the BVP
    constructor instance (same parsing and normalization as the constructor)
    and params come from the method's catalog entry.
    """

    def __init__(self):
        base = os.path.dirname(__file__)
        path = os.path.join(base, "ode_bvp_validation_catalog.json")
        self.catalog = load_catalog(path)
        self.warnings = []

    def validate(self, input_data):
        self.warnings = []

        if input_data.get("mode") != "function":
            raise ValidationError("ODE BVP only supports mode='function'.")

        calculation_mode = input_data.get("calculation_mode")
        supported = self.catalog.get("SUPPORTED_METHODS", [])
        if calculation_mode not in supported:
            raise ValidationError(
                f"Not supported method for BVP: {calculation_mode}. "
                f"Must be one of: {', '.join(supported)}."
            )

        entry = self.catalog.get(calculation_mode)
        if not isinstance(entry, dict):
            raise CatalogLoadError(
                f"Method '{calculation_mode}' is listed as supported "
                "but has no entry in the BVP validation catalog."
            )

        problem = BVP(input_data)
        params = entry.get("params", {})
        rules = self._as_list(self.catalog.get("common_rules")) + self._as_list(
            entry.get("rules")
        )

        for rule_path in rules:
            messages = load_rule(rule_path)(problem, params)
            if messages:
                self.warnings.extend(messages)

        return True

    @staticmethod
    def _as_list(rules):
        if rules is None:
            return []
        return [rules] if isinstance(rules, str) else list(rules)

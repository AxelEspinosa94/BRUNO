import importlib
import logging
from abc import ABC
from typing import Any, Dict, Protocol, TypedDict

from core.error_normalizer import ErrorNormalizer
from core.exceptions import CatalogLoadError, MethodNotFoundError, ValidationError
from core.registry import MethodRegistry

logger = logging.getLogger(__name__)


class ValidatorProtocol(Protocol):
    def validate(self, input_data: Dict[str, Any]) -> bool: ...


class ExecutorProtocol(Protocol):
    def run(self, instance: Any) -> Any: ...


class MethodInfo(TypedDict):
    classConstructor: str
    classInputValidator: str
    classExecutor: str


class NumericalMethod(ABC):
    def __init__(self, method: str, input_data: Dict[str, Any], **kwargs: Any) -> None:
        self.method: str = method
        self.input: Dict[str, Any] = input_data
        self.kwargs: Dict[str, Any] = kwargs

        try:
            self.catalog: Dict[str, MethodInfo] = MethodRegistry.load_catalog()
        except Exception as e:
            logger.exception("Failed to load method catalog.")
            raise CatalogLoadError("Could not load method catalog.") from e

        if method not in self.catalog:
            logger.error("Method '%s' not found in catalog.", method)
            raise MethodNotFoundError(f"Method '{method}' not found in catalog.")

        self.method_info: MethodInfo = self.catalog[method]

        try:
            self.constructor_class = self._load_class(
                self.method_info["classConstructor"]
            )
            self.validator_class = self._load_class(
                self.method_info["classInputValidator"]
            )
            self.executor_class = self._load_class(self.method_info["classExecutor"])
        except (KeyError, AttributeError, ModuleNotFoundError, ImportError) as e:
            logger.exception("Error loading classes for method '%s'.", method)
            raise CatalogLoadError(
                f"Invalid class configuration for method '{method}'."
            ) from e

        self.validator: ValidatorProtocol = self.validator_class()
        # Non-blocking messages collected by the validator (see validate_input)
        self.warnings: list = []
        self.executor: ExecutorProtocol = self.executor_class()
        self.method_instance: Any = self.constructor_class(self.input, **self.kwargs)

        logger.info("Initialized NumericalMethod for '%s'.", method)

    def _load_class(self, class_path: str) -> Any:
        """
        Load a class dynamically from a string like 'module.submodule.ClassName'.
        """
        module_name, class_name = class_path.rsplit(".", 1)
        module = importlib.import_module(module_name)
        return getattr(module, class_name)

    def validate_input(self) -> bool:
        """
        Delegates validation to the method-specific validator.
        Raises ValidationError if validation fails.
        """
        try:
            is_valid = self.validator.validate(self.input)
            if not is_valid:
                logger.warning(
                    "Validation returned False for method '%s'.", self.method
                )
                raise ValidationError(
                    f"Input validation failed for method '{self.method}'."
                )
            logger.debug("Input validation passed for method '%s'.", self.method)
            # Validators may expose non-blocking warnings (optional attribute)
            self.warnings = list(getattr(self.validator, "warnings", None) or [])
            for message in self.warnings:
                logger.warning("[%s] %s", self.method, message)
            return True
        except ValidationError:
            raise
        except Exception as e:
            logger.exception(
                "Unexpected error during validation for method '%s'.", self.method
            )
            raise ValidationError(
                f"Unexpected error during validation for '{self.method}'."
            ) from e

    def execute(self) -> Any:
        """
        Delegates execution to the method-specific executor.
        Raises ExecutionError on failure.
        """
        try:
            logger.info("Executing method '%s'.", self.method)
            result = self.executor.run(self.method_instance)
            logger.debug("Execution completed for method '%s'.", self.method)
            outcome = {"status": "success", "result": result}
            # Executors may also report warnings found while computing
            if isinstance(result, dict) and result.get("warnings"):
                for message in result["warnings"]:
                    logger.warning("[%s] %s", self.method, message)
                    if message not in self.warnings:
                        self.warnings.append(message)
        except Exception as e:
            logger.exception("Execution failed for method '%s'.", self.method)
            # Normalize and return the error instead of raising it
            outcome = ErrorNormalizer.normalize(
                exception=e, method_name=self.method, input_data=self.input
            )
        if self.warnings:
            outcome["warnings"] = list(self.warnings)
        return outcome

    def format_output(self, result: Any) -> Dict[str, Any]:
        """
        Standard formatting for UI output.
        """
        logger.debug("Formatting output for method '%s'.", self.method)
        return {
            "method": self.method,
            "input": self.input,
            "result": result,
        }

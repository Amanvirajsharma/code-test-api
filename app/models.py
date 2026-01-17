"""Internal data models."""

from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class Language(Enum):
    PYTHON = "python"
    CPP = "cpp"
    C = "c"


class TestStatus(Enum):
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    TIMEOUT = "timeout"
    COMPILATION_ERROR = "compilation_error"
    RUNTIME_ERROR = "runtime_error"


@dataclass
class TestCase:
    input_data: str
    expected_output: str
    name: str = ""
    timeout: float = 5.0
    
    def __post_init__(self):
        if not self.name:
            self.name = f"Test_{id(self)}"


@dataclass
class TestResult:
    test_case: TestCase
    status: TestStatus
    actual_output: str = ""
    error_message: str = ""
    execution_time: float = 0.0
    
    @property
    def passed(self) -> bool:
        return self.status == TestStatus.PASSED
    
    def to_dict(self) -> dict:
        return {
            "name": self.test_case.name,
            "status": self.status.value,
            "expected": self.test_case.expected_output,
            "actual": self.actual_output,
            "error": self.error_message if self.error_message else None,
            "execution_time_ms": round(self.execution_time * 1000, 2),
            "passed": self.passed
        }


@dataclass
class TestSuite:
    name: str
    test_cases: List[TestCase] = field(default_factory=list)
    
    def add_test(self, input_data: str, expected_output: str, 
                 name: str = "", timeout: float = 5.0) -> 'TestSuite':
        self.test_cases.append(TestCase(
            input_data=input_data,
            expected_output=expected_output,
            name=name or f"Test_{len(self.test_cases) + 1}",
            timeout=timeout
        ))
        return self


@dataclass
class TestSuiteResult:
    suite_name: str
    results: List[TestResult] = field(default_factory=list)
    total_time: float = 0.0
    
    @property
    def total_tests(self) -> int:
        return len(self.results)
    
    @property
    def passed_tests(self) -> int:
        return sum(1 for r in self.results if r.passed)
    
    @property
    def failed_tests(self) -> int:
        return self.total_tests - self.passed_tests
    
    @property
    def pass_rate(self) -> float:
        if self.total_tests == 0:
            return 0.0
        return round((self.passed_tests / self.total_tests) * 100, 2)
    
    @property
    def all_passed(self) -> bool:
        return self.passed_tests == self.total_tests
    
    def to_dict(self) -> dict:
        return {
            "suite_name": self.suite_name,
            "total_tests": self.total_tests,
            "passed": self.passed_tests,
            "failed": self.failed_tests,
            "pass_rate": self.pass_rate,
            "total_time_ms": round(self.total_time * 1000, 2),
            "all_passed": self.all_passed,
            "results": [r.to_dict() for r in self.results]
        }
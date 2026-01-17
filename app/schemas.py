"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class LanguageEnum(str, Enum):
    python = "python"
    cpp = "cpp"
    c = "c"


class StatusEnum(str, Enum):
    passed = "passed"
    failed = "failed"
    error = "error"
    timeout = "timeout"
    compilation_error = "compilation_error"
    runtime_error = "runtime_error"


# ============ Request Schemas ============

class TestCaseInput(BaseModel):
    input: str = Field(..., description="Input data for the test")
    expected: str = Field(..., description="Expected output")
    name: Optional[str] = Field(None, description="Test case name")

    class Config:
        json_schema_extra = {
            "example": {
                "input": "5",
                "expected": "10",
                "name": "Test 1"
            }
        }


class RunTestsRequest(BaseModel):
    code: str = Field(..., description="Source code to test")
    language: LanguageEnum = Field(LanguageEnum.python, description="Programming language")
    tests: List[TestCaseInput] = Field(..., description="List of test cases")
    timeout: Optional[float] = Field(5.0, ge=1.0, le=30.0, description="Timeout in seconds")

    class Config:
        json_schema_extra = {
            "example": {
                "code": "print(int(input()) * 2)",
                "language": "python",
                "tests": [
                    {"input": "5", "expected": "10", "name": "Test 1"},
                    {"input": "3", "expected": "6", "name": "Test 2"}
                ],
                "timeout": 5.0
            }
        }


class RunSingleTestRequest(BaseModel):
    code: str = Field(..., description="Source code to test")
    language: LanguageEnum = Field(LanguageEnum.python)
    input: str = Field(..., description="Input data")
    expected: str = Field(..., description="Expected output")
    timeout: Optional[float] = Field(5.0, ge=1.0, le=30.0)

    class Config:
        json_schema_extra = {
            "example": {
                "code": "#include<iostream>\nusing namespace std;\nint main(){int n;cin>>n;cout<<n*2;return 0;}",
                "language": "cpp",
                "input": "5",
                "expected": "10",
                "timeout": 5.0
            }
        }


class ValidateCodeRequest(BaseModel):
    code: str = Field(..., description="Source code to validate")
    language: LanguageEnum = Field(LanguageEnum.python)


class ExecuteCodeRequest(BaseModel):
    code: str = Field(..., description="Source code to execute")
    language: LanguageEnum = Field(LanguageEnum.python)
    input: Optional[str] = Field("", description="Standard input")
    timeout: Optional[float] = Field(5.0, ge=1.0, le=30.0)


# ============ Response Schemas ============

class TestResultResponse(BaseModel):
    name: str
    status: StatusEnum
    expected: str
    actual: str
    error: Optional[str] = None
    execution_time_ms: float
    passed: bool


class TestSuiteResultResponse(BaseModel):
    suite_name: str
    total_tests: int
    passed: int
    failed: int
    pass_rate: float
    total_time_ms: float
    all_passed: bool
    results: List[TestResultResponse]


class ValidationResponse(BaseModel):
    valid: bool
    message: str
    line: Optional[int] = None
    column: Optional[int] = None


class ExecutionResponse(BaseModel):
    success: bool
    output: str
    error: Optional[str] = None
    execution_time_ms: float


class LanguageInfo(BaseModel):
    id: str
    name: str
    version: str
    available: bool
    compiler: Optional[str] = None


class LanguagesResponse(BaseModel):
    languages: List[LanguageInfo]


class CompilerInfoResponse(BaseModel):
    cpp_compiler: Optional[str]
    c_compiler: Optional[str]
    cpp_available: bool
    c_available: bool


class HealthResponse(BaseModel):
    status: str
    version: str
    compiler: CompilerInfoResponse


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
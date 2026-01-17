"""Test API routes."""

from fastapi import APIRouter, HTTPException, status
from typing import List

from ..schemas import (
    RunTestsRequest, RunSingleTestRequest, ValidateCodeRequest,
    ExecuteCodeRequest, TestSuiteResultResponse, TestResultResponse,
    ValidationResponse, ExecutionResponse, LanguagesResponse,
    LanguageInfo, ErrorResponse
)
from ..models import Language, TestCase, TestSuite
from ..runner import runner
from ..compiler import compiler

router = APIRouter(prefix="/api", tags=["Tests"])


@router.post(
    "/run",
    response_model=TestSuiteResultResponse,
    responses={
        400: {"model": ErrorResponse},
        503: {"model": ErrorResponse}
    },
    summary="Run multiple test cases",
    description="Execute code against multiple test cases and return results"
)
async def run_tests(request: RunTestsRequest):
    """Run code against multiple test cases."""
    
    # Check compiler availability for C/C++
    language = Language(request.language.value)
    
    if language == Language.CPP and not compiler.get_info()['cpp_available']:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="C++ compiler not available on server"
        )
    
    if language == Language.C and not compiler.get_info()['c_available']:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="C compiler not available on server"
        )
    
    # Build test suite
    suite = TestSuite(name="API Test Suite")
    for i, test in enumerate(request.tests):
        suite.add_test(
            input_data=test.input,
            expected_output=test.expected,
            name=test.name or f"Test_{i+1}",
            timeout=request.timeout
        )
    
    # Run tests
    result = await runner.run_suite(request.code, suite, language)
    
    return result.to_dict()


@router.post(
    "/run/single",
    response_model=TestResultResponse,
    summary="Run single test case",
    description="Execute code against a single test case"
)
async def run_single_test(request: RunSingleTestRequest):
    """Run code against a single test case."""
    
    language = Language(request.language.value)
    
    test_case = TestCase(
        input_data=request.input,
        expected_output=request.expected,
        name="Single Test",
        timeout=request.timeout
    )
    
    result = await runner.run_code(request.code, test_case, language)
    
    return result.to_dict()


@router.post(
    "/execute",
    response_model=ExecutionResponse,
    summary="Execute code",
    description="Execute code and return output without test comparison"
)
async def execute_code(request: ExecuteCodeRequest):
    """Execute code and return output."""
    
    language = Language(request.language.value)
    
    result = await runner.execute_code(
        code=request.code,
        language=language,
        input_data=request.input or "",
        timeout=request.timeout
    )
    
    return result


@router.post(
    "/validate",
    response_model=ValidationResponse,
    summary="Validate code syntax",
    description="Check if code has valid syntax without executing"
)
async def validate_code(request: ValidateCodeRequest):
    """Validate code syntax."""
    
    language = Language(request.language.value)
    
    if language == Language.PYTHON:
        try:
            compile(request.code, '<string>', 'exec')
            return {
                "valid": True,
                "message": "Python syntax is valid"
            }
        except SyntaxError as e:
            return {
                "valid": False,
                "message": str(e),
                "line": e.lineno,
                "column": e.offset
            }
    
    elif language == Language.CPP:
        success, _, error = await compiler.compile_cpp(request.code)
        return {
            "valid": success,
            "message": "Compilation successful" if success else error
        }
    
    elif language == Language.C:
        success, _, error = await compiler.compile_c(request.code)
        return {
            "valid": success,
            "message": "Compilation successful" if success else error
        }
    
    raise HTTPException(status_code=400, detail="Unsupported language")


@router.get(
    "/languages",
    response_model=LanguagesResponse,
    summary="List supported languages",
    description="Get list of all supported programming languages"
)
async def list_languages():
    """List supported languages."""
    
    info = compiler.get_info()
    
    return {
        "languages": [
            {
                "id": "python",
                "name": "Python",
                "version": "3.x",
                "available": True,
                "compiler": None
            },
            {
                "id": "cpp",
                "name": "C++",
                "version": "C++17",
                "available": info['cpp_available'],
                "compiler": info['cpp_compiler']
            },
            {
                "id": "c",
                "name": "C",
                "version": "C11",
                "available": info['c_available'],
                "compiler": info['c_compiler']
            }
        ]
    }
"""Async test runner implementation."""

import subprocess
import tempfile
import time
import os
import sys
import asyncio
from typing import List, Tuple
from concurrent.futures import ThreadPoolExecutor

from .models import (
    Language, TestCase, TestResult, TestStatus,
    TestSuite, TestSuiteResult
)
from .compiler import compiler

# Thread pool for blocking subprocess operations
executor = ThreadPoolExecutor(max_workers=8)


class AsyncTestRunner:
    """Async test runner for code execution."""
    
    def __init__(self, default_timeout: float = 5.0):
        self.default_timeout = default_timeout
        self._compiled_cache = {}
    
    def _run_subprocess_sync(self, cmd: List[str], input_data: str, 
                              timeout: float) -> Tuple[int, str, str, float]:
        """Run subprocess synchronously (for thread pool)."""
        start_time = time.time()
        try:
            result = subprocess.run(
                cmd,
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            execution_time = time.time() - start_time
            return result.returncode, result.stdout, result.stderr, execution_time
        except subprocess.TimeoutExpired:
            return -1, "", "TIMEOUT", timeout
        except Exception as e:
            return -2, "", str(e), time.time() - start_time
    
    async def run_python_code(self, code: str, test_case: TestCase) -> TestResult:
        """Run Python code with a test case."""
        # Create temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            loop = asyncio.get_event_loop()
            returncode, stdout, stderr, exec_time = await loop.run_in_executor(
                executor,
                self._run_subprocess_sync,
                [sys.executable, temp_file],
                test_case.input_data,
                test_case.timeout
            )
            
            actual_output = stdout.strip()
            expected_output = test_case.expected_output.strip()
            
            if stderr == "TIMEOUT":
                return TestResult(
                    test_case=test_case,
                    status=TestStatus.TIMEOUT,
                    error_message=f"Execution exceeded {test_case.timeout}s",
                    execution_time=exec_time
                )
            
            if returncode != 0:
                return TestResult(
                    test_case=test_case,
                    status=TestStatus.RUNTIME_ERROR,
                    actual_output=actual_output,
                    error_message=stderr,
                    execution_time=exec_time
                )
            
            status = TestStatus.PASSED if actual_output == expected_output else TestStatus.FAILED
            
            return TestResult(
                test_case=test_case,
                status=status,
                actual_output=actual_output,
                execution_time=exec_time
            )
            
        finally:
            try:
                os.unlink(temp_file)
            except:
                pass
    
    async def run_cpp_code(self, code: str, test_case: TestCase) -> TestResult:
        """Run C++ code with a test case."""
        code_hash = hash(code)
        
        if code_hash not in self._compiled_cache:
            success, executable, error = await compiler.compile_cpp(code)
            if not success:
                return TestResult(
                    test_case=test_case,
                    status=TestStatus.COMPILATION_ERROR,
                    error_message=error,
                    execution_time=0
                )
            self._compiled_cache[code_hash] = executable
        
        executable = self._compiled_cache[code_hash]
        
        loop = asyncio.get_event_loop()
        returncode, stdout, stderr, exec_time = await loop.run_in_executor(
            executor,
            self._run_subprocess_sync,
            [executable],
            test_case.input_data,
            test_case.timeout
        )
        
        actual_output = stdout.strip()
        expected_output = test_case.expected_output.strip()
        
        if stderr == "TIMEOUT":
            return TestResult(
                test_case=test_case,
                status=TestStatus.TIMEOUT,
                error_message=f"Execution exceeded {test_case.timeout}s",
                execution_time=exec_time
            )
        
        if returncode != 0:
            return TestResult(
                test_case=test_case,
                status=TestStatus.RUNTIME_ERROR,
                actual_output=actual_output,
                error_message=stderr or f"Exit code: {returncode}",
                execution_time=exec_time
            )
        
        status = TestStatus.PASSED if actual_output == expected_output else TestStatus.FAILED
        
        return TestResult(
            test_case=test_case,
            status=status,
            actual_output=actual_output,
            execution_time=exec_time
        )
    
    async def run_c_code(self, code: str, test_case: TestCase) -> TestResult:
        """Run C code with a test case."""
        code_hash = hash(code + "_c")
        
        if code_hash not in self._compiled_cache:
            success, executable, error = await compiler.compile_c(code)
            if not success:
                return TestResult(
                    test_case=test_case,
                    status=TestStatus.COMPILATION_ERROR,
                    error_message=error,
                    execution_time=0
                )
            self._compiled_cache[code_hash] = executable
        
        executable = self._compiled_cache[code_hash]
        
        loop = asyncio.get_event_loop()
        returncode, stdout, stderr, exec_time = await loop.run_in_executor(
            executor,
            self._run_subprocess_sync,
            [executable],
            test_case.input_data,
            test_case.timeout
        )
        
        actual_output = stdout.strip()
        expected_output = test_case.expected_output.strip()
        
        if stderr == "TIMEOUT":
            return TestResult(
                test_case=test_case,
                status=TestStatus.TIMEOUT,
                error_message=f"Execution exceeded {test_case.timeout}s",
                execution_time=exec_time
            )
        
        status = TestStatus.PASSED if actual_output == expected_output else TestStatus.FAILED
        
        return TestResult(
            test_case=test_case,
            status=status,
            actual_output=actual_output,
            execution_time=exec_time
        )
    
    async def run_code(self, code: str, test_case: TestCase, 
                       language: Language) -> TestResult:
        """Run code in specified language."""
        if language == Language.PYTHON:
            return await self.run_python_code(code, test_case)
        elif language == Language.CPP:
            return await self.run_cpp_code(code, test_case)
        elif language == Language.C:
            return await self.run_c_code(code, test_case)
        else:
            return TestResult(
                test_case=test_case,
                status=TestStatus.ERROR,
                error_message=f"Unsupported language: {language}"
            )
    
    async def run_suite(self, code: str, suite: TestSuite, 
                        language: Language) -> TestSuiteResult:
        """Run all tests in a suite."""
        start_time = time.time()
        
        # Run tests concurrently
        tasks = [
            self.run_code(code, tc, language) 
            for tc in suite.test_cases
        ]
        results = await asyncio.gather(*tasks)
        
        total_time = time.time() - start_time
        
        return TestSuiteResult(
            suite_name=suite.name,
            results=list(results),
            total_time=total_time
        )
    
    async def execute_code(self, code: str, language: Language,
                           input_data: str = "", timeout: float = 5.0) -> dict:
        """Execute code and return output (without expected comparison)."""
        test_case = TestCase(
            input_data=input_data,
            expected_output="",
            timeout=timeout
        )
        
        if language == Language.PYTHON:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                loop = asyncio.get_event_loop()
                returncode, stdout, stderr, exec_time = await loop.run_in_executor(
                    executor,
                    self._run_subprocess_sync,
                    [sys.executable, temp_file],
                    input_data,
                    timeout
                )
                
                return {
                    "success": returncode == 0 and stderr != "TIMEOUT",
                    "output": stdout.strip(),
                    "error": stderr if stderr and stderr != "TIMEOUT" else None,
                    "execution_time_ms": round(exec_time * 1000, 2)
                }
            finally:
                try:
                    os.unlink(temp_file)
                except:
                    pass
        
        elif language in [Language.CPP, Language.C]:
            if language == Language.CPP:
                success, executable, error = await compiler.compile_cpp(code)
            else:
                success, executable, error = await compiler.compile_c(code)
            
            if not success:
                return {
                    "success": False,
                    "output": "",
                    "error": error,
                    "execution_time_ms": 0
                }
            
            loop = asyncio.get_event_loop()
            returncode, stdout, stderr, exec_time = await loop.run_in_executor(
                executor,
                self._run_subprocess_sync,
                [executable],
                input_data,
                timeout
            )
            
            return {
                "success": returncode == 0 and stderr != "TIMEOUT",
                "output": stdout.strip(),
                "error": stderr if stderr and stderr != "TIMEOUT" else None,
                "execution_time_ms": round(exec_time * 1000, 2)
            }
        
        return {
            "success": False,
            "output": "",
            "error": "Unsupported language",
            "execution_time_ms": 0
        }
    
    def clear_cache(self):
        """Clear compilation cache."""
        self._compiled_cache.clear()


# Global runner instance
runner = AsyncTestRunner()
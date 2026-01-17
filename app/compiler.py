"""Compiler utilities for C/C++ code."""

import subprocess
import tempfile
import os
import shutil
import asyncio
from typing import Tuple, Optional
from concurrent.futures import ThreadPoolExecutor

# Thread pool for blocking operations
executor = ThreadPoolExecutor(max_workers=4)


class Compiler:
    """Handles compilation of C/C++ code."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self.temp_dir = tempfile.mkdtemp()
        self._detect_compilers()
        self._initialized = True
    
    def _detect_compilers(self):
        """Detect available compilers."""
        self.cpp_compiler = self._find_compiler(['g++', 'clang++'])
        self.c_compiler = self._find_compiler(['gcc', 'clang'])
    
    def _find_compiler(self, candidates: list) -> Optional[str]:
        """Find first available compiler."""
        for compiler in candidates:
            try:
                result = subprocess.run(
                    [compiler, '--version'],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return compiler
            except (subprocess.SubprocessError, FileNotFoundError):
                continue
        return None
    
    def _compile_sync(self, code: str, language: str) -> Tuple[bool, str, str]:
        """Synchronous compilation."""
        if language == "cpp":
            return self._compile_cpp_sync(code)
        elif language == "c":
            return self._compile_c_sync(code)
        return False, "", "Unknown language"
    
    def _compile_cpp_sync(self, code: str) -> Tuple[bool, str, str]:
        """Compile C++ code synchronously."""
        if not self.cpp_compiler:
            return False, "", "No C++ compiler found (g++ not installed)"
        
        unique_id = f"{os.getpid()}_{id(code)}"
        source_file = os.path.join(self.temp_dir, f"main_{unique_id}.cpp")
        executable = os.path.join(self.temp_dir, f"main_{unique_id}")
        
        try:
            with open(source_file, 'w') as f:
                f.write(code)
            
            result = subprocess.run(
                [self.cpp_compiler, "-std=c++17", "-O2", "-o", executable, source_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return False, "", result.stderr
            
            return True, executable, ""
            
        except subprocess.TimeoutExpired:
            return False, "", "Compilation timeout"
        except Exception as e:
            return False, "", str(e)
    
    def _compile_c_sync(self, code: str) -> Tuple[bool, str, str]:
        """Compile C code synchronously."""
        if not self.c_compiler:
            return False, "", "No C compiler found"
        
        unique_id = f"{os.getpid()}_{id(code)}"
        source_file = os.path.join(self.temp_dir, f"main_{unique_id}.c")
        executable = os.path.join(self.temp_dir, f"mainc_{unique_id}")
        
        try:
            with open(source_file, 'w') as f:
                f.write(code)
            
            result = subprocess.run(
                [self.c_compiler, "-std=c11", "-O2", "-o", executable, source_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return False, "", result.stderr
            
            return True, executable, ""
            
        except subprocess.TimeoutExpired:
            return False, "", "Compilation timeout"
        except Exception as e:
            return False, "", str(e)
    
    async def compile_cpp(self, code: str) -> Tuple[bool, str, str]:
        """Async compile C++ code."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(executor, self._compile_cpp_sync, code)
    
    async def compile_c(self, code: str) -> Tuple[bool, str, str]:
        """Async compile C code."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(executor, self._compile_c_sync, code)
    
    def get_info(self) -> dict:
        """Get compiler information."""
        return {
            "cpp_compiler": self.cpp_compiler,
            "c_compiler": self.c_compiler,
            "cpp_available": self.cpp_compiler is not None,
            "c_available": self.c_compiler is not None
        }
    
    def cleanup(self):
        """Remove temporary files."""
        try:
            shutil.rmtree(self.temp_dir)
            self.temp_dir = tempfile.mkdtemp()
        except:
            pass


# Singleton instance
compiler = Compiler()
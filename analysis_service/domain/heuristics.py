import ast
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile

from common.contracts import Check

MAX_ARCHIVE_ENTRIES = 1000
MAX_EXPANDED_BYTES = 20 * 1024 * 1024
SOURCE_SUFFIXES = {".py", ".c", ".cpp", ".cc", ".java", ".go", ".rs", ".js", ".ts", ".cs", ".kt"}
BUILD_FILES = {
    "pyproject.toml",
    "requirements.txt",
    "CMakeLists.txt",
    "Makefile",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "go.mod",
    "Cargo.toml",
    "package.json",
}
ENTRY_FILES = {
    "main.py",
    "__main__.py",
    "app.py",
    "main.c",
    "main.cpp",
    "main.cc",
    "Main.java",
    "main.go",
    "main.rs",
    "index.js",
    "index.ts",
    "Program.cs",
    "Main.kt",
}


def inspect_zip(content: bytes) -> list[Check]:
    try:
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ARCHIVE_ENTRIES:
                return [Check(name="zip", passed=False, detail="Более 1000 записей")]
            if sum(entry.file_size for entry in entries) > MAX_EXPANDED_BYTES:
                return [Check(name="zip", passed=False, detail="Более 20 МиБ после распаковки")]
            paths = [
                PurePosixPath(entry.filename)
                for entry in entries
                if not entry.is_dir() and entry.file_size > 0
            ]
    except (BadZipFile, UnicodeError):
        return [Check(name="zip", passed=False, detail="Повреждён каталог ZIP")]

    names = {path.name for path in paths}
    has_sources = any(path.suffix.lower() in SOURCE_SUFFIXES for path in paths)
    has_structure = bool(names & (BUILD_FILES | ENTRY_FILES))
    return [
        Check(name="zip", passed=True, detail="Каталог ZIP читается, лимиты соблюдены"),
        Check(
            name="sources",
            passed=has_sources,
            detail="В ZIP есть непустой исходник"
            if has_sources
            else "В ZIP нет непустых исходников поддерживаемых языков",
        ),
        Check(
            name="structure",
            passed=has_structure,
            detail="Найден конфиг или точка входа"
            if has_structure
            else "Нет известного конфига или точки входа",
        ),
    ]


def inspect_python(content: bytes) -> Check:
    try:
        module = ast.parse(content)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return Check(name="python_syntax", passed=False, detail=f"Ошибка разбора Python: {exc}")
    if not module.body:
        return Check(name="python_syntax", passed=False, detail="Файл не содержит инструкций")
    return Check(name="python_syntax", passed=True, detail="Синтаксис Python корректен")


def inspect_artifact(filename: str, content: bytes) -> list[Check]:
    if not content:
        return [Check(name="non_empty", passed=False, detail="Файл пуст")]
    checks = [Check(name="non_empty", passed=True, detail=f"Размер файла: {len(content)} байт")]
    suffix = PurePosixPath(filename).suffix.lower()
    if suffix == ".zip":
        return checks + inspect_zip(content)
    if suffix == ".py":
        return checks + [inspect_python(content)]
    if suffix in SOURCE_SUFFIXES:
        return checks + [
            Check(
                name="source",
                passed=bool(content.strip()),
                detail="Проверено наличие содержимого в файле исходного кода",
            )
        ]
    return checks + [Check(name="format", passed=False, detail="Нужен ZIP или файл исходного кода")]

from io import BytesIO
from zipfile import ZipFile

import pytest

from analysis_service.domain.heuristics import inspect_artifact


def archive(files: dict[str, str]) -> bytes:
    stream = BytesIO()
    with ZipFile(stream, "w") as package:
        for name, content in files.items():
            package.writestr(name, content)
    return stream.getvalue()


@pytest.mark.parametrize(
    ("filename", "content", "expected"),
    [
        ("main.py", b"print(1)", True),
        ("main.py", b"def", False),
        ("main.py", b"# comment", False),
        ("main.py", b"", False),
        ("main.cpp", b"   ", False),
        ("main.cpp", b"int main() {}", True),
        ("README.md", b"# Project", False),
        ("broken.zip", b"not a zip", False),
        ("project.zip", archive({"README.md": "# Project"}), False),
        ("project.zip", archive({"src/main.py": "print(1)"}), True),
        ("project.zip", archive({"src/core.py": "print(1)"}), False),
        ("project.zip", archive({f"{index}.txt": "" for index in range(1001)}), False),
    ],
)
def test_heuristics(filename, content, expected):
    assert all(check.passed for check in inspect_artifact(filename, content)) is expected

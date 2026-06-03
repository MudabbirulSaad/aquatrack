import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "aquatrack_edge"


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def python_files(package: str) -> list[Path]:
    return sorted((ROOT / package).rglob("*.py"))


def assert_no_imports(package: str, forbidden_prefixes: tuple[str, ...]) -> None:
    violations = []
    for path in python_files(package):
        for module in imported_modules(path):
            if module.startswith(forbidden_prefixes):
                violations.append(f"{path.relative_to(ROOT)} imports {module}")
    assert not violations, "\n".join(violations)


def test_domain_does_not_import_outer_layers():
    assert_no_imports(
        "domain",
        (
            "aquatrack_edge.application",
            "aquatrack_edge.adapters",
            "aquatrack_edge.infrastructure",
            "aquatrack_edge.config",
        ),
    )


def test_application_does_not_import_adapters_infrastructure_or_config():
    assert_no_imports(
        "application",
        (
            "aquatrack_edge.adapters",
            "aquatrack_edge.infrastructure",
            "aquatrack_edge.config",
        ),
    )

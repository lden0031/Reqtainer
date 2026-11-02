import ast
from .records import ImportRecord


class ImportVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.records: list[ImportRecord] = []
        # Track whether 'import_module' was directly imported from 'importlib'
        self.has_direct_import_module: bool = False

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.records.append(
                ImportRecord(
                    module=alias.name,
                    level=0,
                    lineno=node.lineno,
                    kind="import",
                )
            )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        # Track if import_module is imported without an alias from importlib
        if node.module == "importlib" and node.level == 0:
            for alias in node.names:
                if alias.name == "import_module" and alias.asname is None:
                    self.has_direct_import_module = True

        self.records.append(
            ImportRecord(
                module=node.module or "",
                level=node.level or 0,
                lineno=node.lineno,
                kind="from",
            )
        )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        # Dynamic import arguments must be a positional string literal
        if not node.args or not isinstance(node.args[0], ast.Constant):
            self.generic_visit(node)
            return

        arg_val = node.args[0].value
        if not isinstance(arg_val, str):
            self.generic_visit(node)
            return

        kind: str | None = None
        module_name = arg_val
        level = 0

        # Case 1: __import__("name")
        if isinstance(node.func, ast.Name) and node.func.id == "__import__":
            kind = "__import__"

        # Case 2: importlib.import_module("name")
        elif (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "importlib"
            and node.func.attr == "import_module"
        ):
            kind = "importlib"

        # Case 3: import_module("name")
        elif (
            isinstance(node.func, ast.Name)
            and node.func.id == "import_module"
            and self.has_direct_import_module
        ):
            kind = "importlib"

        if kind is not None:
            # Handle relative imports in dynamic calls (e.g., ".relative_pkg")
            if kind == "importlib" and module_name.startswith("."):
                level = len(module_name) - len(module_name.lstrip("."))
                module_name = module_name[level:]

            self.records.append(
                ImportRecord(
                    module=module_name,
                    level=level,
                    lineno=node.lineno,
                    kind=kind,
                )
            )

        self.generic_visit(node)


def collect_imports(source: str, filename: str = "<unknown>") -> list[ImportRecord]:
    tree = ast.parse(source, filename=filename)
    visitor = ImportVisitor()
    visitor.visit(tree)
    visitor.records.sort(key=lambda r: r.lineno)
    return visitor.records
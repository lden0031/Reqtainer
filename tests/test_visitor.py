"""Contract tests for the raw AST import visitor.

These tests deliberately do not filter stdlib or project-local modules.
They describe collect_imports as specified for AI-assisted activity 2.
"""

from textwrap import dedent

import pytest

from reqtainer.records import ImportRecord
from reqtainer.visitor import collect_imports


def test_import_inside_function():
    source = dedent("""\
        def load_data():
            import csv
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("csv", 0, 2, "import"),
    ]


def test_imports_inside_try_and_except_blocks():
    source = dedent("""\
        try:
            import optional_backend
        except ImportError:
            import fallback_backend
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("optional_backend", 0, 2, "import"),
        ImportRecord("fallback_backend", 0, 4, "import"),
    ]


def test_aliased_imports_record_original_module_names():
    source = dedent("""\
        import numpy as np
        from package.helpers import run as execute
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("numpy", 0, 1, "import"),
        ImportRecord("package.helpers", 0, 2, "from"),
    ]


def test_importlib_import_module_with_string_literal():
    source = dedent("""\
        import importlib
        importlib.import_module("plugins.renderer")
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "import"),
        ImportRecord("plugins.renderer", 0, 2, "importlib"),
    ]


def test_relative_from_imports_preserve_level_and_module():
    source = dedent("""\
        from . import sibling
        from ..shared import helper
        from ... import settings
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("", 1, 1, "from"),
        ImportRecord("shared", 2, 2, "from"),
        ImportRecord("", 3, 3, "from"),
    ]


def test_syntax_error_propagates():
    with pytest.raises(SyntaxError):
        collect_imports("def broken(:\n    pass\n", "broken.py")


def test_multiple_plain_import_names_give_separate_records():
    records = collect_imports("import alpha, beta\n", "example.py")
    # Both names are on the same line; no tie-breaking order is specified.
    assert len(records) == 2
    assert {
        (record.module, record.level, record.lineno, record.kind)
        for record in records
    } == {
        ("alpha", 0, 1, "import"),
        ("beta", 0, 1, "import"),
    }


def test_multiple_from_import_names_give_one_module_record():
    source = "from toolkit import read, write\n"
    assert collect_imports(source, "example.py") == [
        ImportRecord("toolkit", 0, 1, "from"),
    ]


def test_repeated_imports_are_not_deduplicated():
    source = dedent("""\
        import repeated
        import another
        import repeated
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("repeated", 0, 1, "import"),
        ImportRecord("another", 0, 2, "import"),
        ImportRecord("repeated", 0, 3, "import"),
    ]


def test_importlib_variable_argument_is_ignored():
    source = dedent("""\
        import importlib
        name = "plugins.runtime"
        importlib.import_module(name)
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "import"),
    ]


def test_importlib_expression_argument_is_ignored():
    source = dedent("""\
        import importlib
        importlib.import_module("plugins." + "runtime")
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "import"),
    ]


def test_import_module_imported_directly_from_importlib():
    source = dedent("""\
        from importlib import import_module
        import_module("plugins.direct")
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "from"),
        ImportRecord("plugins.direct", 0, 2, "importlib"),
    ]


def test_importlib_relative_name_with_package_keyword():
    source = dedent("""\
        import importlib
        importlib.import_module("..helpers", package="app.plugins")
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "import"),
        ImportRecord("helpers", 2, 2, "importlib"),
    ]


def test_imports_inside_class_body_and_method_if_block():
    source = dedent("""\
        class Handler:
            import class_dependency

            def process(self):
                if True:
                    import conditional_dependency
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("class_dependency", 0, 2, "import"),
        ImportRecord("conditional_dependency", 0, 6, "import"),
    ]


def test_import_inside_nested_function():
    source = dedent("""\
        def outer():
            import outer_dependency
            def inner():
                import inner_dependency
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("outer_dependency", 0, 2, "import"),
        ImportRecord("inner_dependency", 0, 4, "import"),
    ]


def test_builtin_import_with_string_literal():
    assert collect_imports('__import__("plugins.native")\n', "example.py") == [
        ImportRecord("plugins.native", 0, 1, "__import__"),
    ]


def test_builtin_import_with_variable_argument_is_ignored():
    source = dedent("""\
        name = "plugins.native"
        __import__(name)
    """)
    assert collect_imports(source, "example.py") == []


def test_records_are_sorted_by_source_line_number():
    source = dedent("""\
        import first
        def run():
            import second
        import third
    """)
    records = collect_imports(source, "example.py")
    assert records == [
        ImportRecord("first", 0, 1, "import"),
        ImportRecord("second", 0, 3, "import"),
        ImportRecord("third", 0, 4, "import"),
    ]
    assert [record.lineno for record in records] == sorted(
        record.lineno for record in records
    )


def test_standard_library_imports_are_not_filtered():
    source = dedent("""\
        import os.path
        from pathlib import Path
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("os.path", 0, 1, "import"),
        ImportRecord("pathlib", 0, 2, "from"),
    ]


def test_calls_through_importlib_aliases_are_ignored():
    source = dedent("""\
        import importlib as il
        from importlib import import_module as load
        il.import_module("plugins.alias_attribute")
        load("plugins.alias_function")
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "import"),
        ImportRecord("importlib", 0, 2, "from"),
    ]


def test_keyword_only_module_name_is_ignored():
    source = dedent("""\
        import importlib
        from importlib import import_module
        importlib.import_module(name="plugins.keyword_attribute")
        import_module(name="plugins.keyword_function")
    """)
    assert collect_imports(source, "example.py") == [
        ImportRecord("importlib", 0, 1, "import"),
        ImportRecord("importlib", 0, 2, "from"),
    ]

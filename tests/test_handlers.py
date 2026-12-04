from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, cast

from pytest_cases import parametrize, parametrize_with_cases

from ldlite_reporting_tool.adapters.script_files import ScriptFiles
from ldlite_reporting_tool.handlers import Handlers

if TYPE_CHECKING:
    from pathlib import Path

    from ldlite_reporting_tool.adapters.output_file import OutputFile
    from ldlite_reporting_tool.adapters.postgres import PostgresDB


@dataclass
class HandlePageLoadTestCase:
    expected: list[str]
    all_files: list[str]


class HandlePageLoadTestCases:
    script_files: ClassVar = [
        "script file 1.sql",
        "Script2.sql",
        "script_3.sql",
    ]

    def case_only_sql_files(self) -> HandlePageLoadTestCase:
        return HandlePageLoadTestCase(type(self).script_files, type(self).script_files)

    def case_no_files(self) -> HandlePageLoadTestCase:
        return HandlePageLoadTestCase([], [])

    def case_non_sql_files(self) -> HandlePageLoadTestCase:
        return HandlePageLoadTestCase(
            type(self).script_files,
            [
                "ScriptX.sqlite",
                *type(self).script_files,
                "script file Y.txt",
                "sql_script_Z",
                "sql",
            ],
        )

    def case_nested_files(self) -> HandlePageLoadTestCase:
        return HandlePageLoadTestCase(
            type(self).script_files,
            [
                "subdirectory/script file X.sql",
                *type(self).script_files,
                # ".sql/ScriptY.txt", TODO: Only read files and not directories
                # ".sql/script_3.sql",
            ],
        )


class TestIntegration:
    @parametrize_with_cases("tc", cases=HandlePageLoadTestCases)
    def test_handle_page_load(self, tmp_path: Path, tc: HandlePageLoadTestCase) -> None:
        # Arrange
        uut = Handlers(
            cast("OutputFile", None),
            ScriptFiles(scripts_directory=str(tmp_path)),
            cast("PostgresDB", None),
        )
        for f in [tmp_path / s for s in tc.all_files]:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.touch()

        # Act
        actual = uut.handle_page_load()

        # Assert
        assert sorted(actual) == sorted(tc.expected)

    # TODO: Do we actually want this to run without error?
    @parametrize("sd", ["not a file path", "/path/like/but/not/real", "C:/windows/too"])
    def test_handle_page_load_bad_directory(self, sd: str) -> None:
        # Arrange
        uut = Handlers(
            cast("OutputFile", None),
            ScriptFiles(scripts_directory=sd),
            cast("PostgresDB", None),
        )

        # Act
        actual = uut.handle_page_load()

        # Assert
        assert actual == []

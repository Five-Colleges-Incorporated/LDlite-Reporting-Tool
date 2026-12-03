from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from pytest_cases import parametrize_with_cases

from ldlite_reporting_tool.adapters.script_files import ScriptFiles

if TYPE_CHECKING:
    from pathlib import Path

    from ldlite_reporting_tool.adapters.output_file import OutputFile
    from ldlite_reporting_tool.adapters.postgres import PostgresDB


@dataclass
class HandlePageLoadTestCase:
    expected: list[str]
    all_files: list[str]


class HandlePageLoadTestCases:
    def case_only_sql_files(self) -> HandlePageLoadTestCase:
        return HandlePageLoadTestCase(
            [
                "script file 1.sql",
                "Script2.sql",
                "script_3.sql",
            ],
            [
                "script file 1.sql",
                "Script2.sql",
                "script_3.sql",
            ],
        )


class TestIntegration:
    @parametrize_with_cases("tc", cases=HandlePageLoadTestCases)
    def test_handle_page_load(self, tmp_path: Path, tc: HandlePageLoadTestCase) -> None:
        from ldlite_reporting_tool.handlers import Handlers

        script_directory = tmp_path

        uut = Handlers(
            cast("OutputFile", None),
            ScriptFiles(scripts_directory=str(script_directory)),
            cast("PostgresDB", None),
        )

        # Arrange
        for f in [script_directory / s for s in tc.all_files]:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.touch()

        # Act
        actual = uut.handle_page_load()

        # Assert
        assert sorted(actual) == sorted(tc.expected)

from pathlib import Path
from typing import TYPE_CHECKING, cast

from ldlite_reporting_tool.adapters.script_files import ScriptFiles

if TYPE_CHECKING:
    from ldlite_reporting_tool.adapters.output_file import OutputFile
    from ldlite_reporting_tool.adapters.postgres import PostgresDB


class TestIntegration:
    def test_handle_page_load(self, tmp_path: Path) -> None:
        from ldlite_reporting_tool.handlers import Handlers

        script_directory = tmp_path

        uut = Handlers(
            cast("OutputFile", None),
            ScriptFiles(scripts_directory=str(script_directory)),
            cast("PostgresDB", None),
        )

        # Arrange
        expected = [
            "script file 1.sql",
            "Script2.sql",
            "script_3.sql",
        ]
        for s in expected:
            (script_directory / s).touch()

        # Act
        actual = uut.handle_page_load()

        # Assert
        assert sorted(actual) == sorted(expected)

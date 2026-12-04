"""Module for extracting and validating parameters from SQL scripts."""
from __future__ import annotations

import re
from abc import abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any, LiteralString, cast


class ParameterType(StrEnum):
    """Enumerated constants for supported parameter types."""

    Text = "TEXT"
    Date = "DATE"
    File = "SINGLE_COLUMN_CSV_NO_HEADER"
    Dropdown = "DROPDOWN"


@dataclass
class ParameterDefinition:
    """Dataclass containing the values which define a query parameter.

    Attributes:
    ----------
    arg_name : str
        The full text of the parameter as it appears in the script.
    index : int
        The position of the parameter in the script.
    defined_type : ParameterType
        The type of parameter.
    description : str
        The name/description to be displayed to users.
    required : bool
        Indicates if the parameter is required. True by default.
    selectable_values : list[str] | None
        List of possible values for dropdown parameters. None for other parameter types.
    default : any
        Default value to be assigned to the field.

    Methods:
    -------
    __lt__(val: ParameterDefinition) -> bool
        Less than comparison method for ordering parameter definitions.
    """

    arg_name: str
    index: int
    defined_type: ParameterType
    description: str
    selectable_values: list[str]
    default: Any
    required: bool = True

    def __lt__(self, val: ParameterDefinition) -> bool:
        return self.index < val.index

    @abstractmethod
    def validate(self, val: ParameterValue) -> ParameterValidationError | None:
        """Validation method to be implemented by subclasses."""

@dataclass
class TextParameterDefinition(ParameterDefinition):
    """Dataclass containing the values which define a text query parameter.

    Attributes:
    ----------
    arg_name : str
        The full text of the parameter as it appears in the script.
    index : int
        The position of the parameter in the script.
    defined_type : ParameterType
        The type of parameter.
    description : str
        The name/description to be displayed to users.
    required : bool
        Indicates if the parameter is required. True by default.
    selectable_values : None
        List of possible values for dropdown parameters. None for other parameter types.
    default : any
        Default value to be assigned to the field.

    Methods:
    -------
    validate(val: ParameterValue) -> ParameterValidationError
        Verify that the provided parameter value is a non-empty string.
    """

    default: str = ""

    def validate(self, val: ParameterValue) -> ParameterValidationError | None:
        """Verify that the provided parameter value is a non-empty string.

        Args:
            val (ParameterValue): The parameter value to validate.
        """
        if isinstance(val.value, str):
            if val.value != "":
                return None
            return ParameterValidationError(message="Parameter must not be empty",
                                            index=self.index)
        return ParameterValidationError(message="Parameter value must be a string",
                                        index=self.index)

@dataclass
class DateParameterDefinition(ParameterDefinition):
    """Dataclass containing the values which define a date query parameter.

    Attributes:
    ----------
    arg_name : str
        The full text of the parameter as it appears in the script.
    index : int
        The position of the parameter in the script.
    defined_type : ParameterType
        The type of parameter.
    description : str
        The name/description to be displayed to users.
    required : bool
        Indicates if the parameter is required. True by default.
    selectable_values : None
        List of possible values for dropdown parameters. None for other parameter types.
    default : any
        Default value to be assigned to the field.

    Methods:
    -------
    validate(val: ParameterValue) -> ParameterValidationError
        Verify that the provided parameter value representats a valid date.
    """

    default: None

    def validate(self, val: ParameterValue) -> ParameterValidationError | None:
        """Verify that the provided parameter value representats a valid date.

        Args:
            val (ParameterValue): The parameter value to validate.
        """
        try:
            if val.value != datetime.strptime(val.value, "%Y-%m-%d"):  # noqa: DTZ007
                return None
            return ParameterValidationError(message="Invalid Date", index=self.index)
        except ValueError:
            return ParameterValidationError(message="Invalid Date", index=self.index)

@dataclass
class FileParameterDefinition(ParameterDefinition):
    """Dataclass containing the values which define a file query parameter.

    Attributes:
    ----------
    arg_name : str
        The full text of the parameter as it appears in the script.
    index : int
        The position of the parameter in the script.
    defined_type : ParameterType
        The type of parameter.
    description : str
        The name/description to be displayed to users.
    required : bool
        Indicates if the parameter is required. True by default.
    selectable_values : None
        List of possible values for dropdown parameters. None for other parameter types.
    default : any
        Default value to be assigned to the field.

    Methods:
    -------
    validate(val: ParameterValue) -> ParameterValidationError
        Verify provided parameter value is a non-empty path to an existing file.
    """

    default: str = ""

    def validate(self, val: ParameterValue) -> ParameterValidationError | None:
        """Verify provided parameter value is a non-empty path to an existing file.

        Args:
            val (ParameterValue): The parameter value to validate.
        """
        if val.value == "":
            return ParameterValidationError(message="File name must not be empty",
                                            index=self.index)

        param_path = Path(val.value)
        if param_path.exists():
            return None
        return ParameterValidationError(message="File not found", index=self.index)

@dataclass
class DropdownParameterDefinition(ParameterDefinition):
    """Dataclass containing the values which define a dropdown query parameter.

    Attributes:
    ----------
    arg_name : str
        The full text of the parameter as it appears in the script.
    index : int
        The position of the parameter in the script.
    defined_type : ParameterType
        The type of parameter.
    description : str
        The name/description to be displayed to users.
    required : bool
        Indicates if the parameter is required. True by default.
    selectable_values : list[str]
        List of possible values for dropdown parameters. None for other parameter types.
    default : any
        Default value to be assigned to the field.

    Methods:
    -------
    validate(val: ParameterValue) -> ParameterValidationError
        Verify provided parameter value is among the list of selectable values.
    """

    default: str
    selectable_values: list[str]

    def validate(self, val: ParameterValue) -> ParameterValidationError | None:
        """Verify provided parameter value is among the list of selectable values.

        Args:
            val (ParameterValue): The parameter value to validate.
        """
        if val.value in self.selectable_values:
            return None
        return ParameterValidationError(message="Invalid option", index=self.index)

class ParamDefFactory:
    """Factory class for ParameterDefinition subclasses.

    Attributes:
    ----------
    _param_defs : ClassVar[dict[ParameterType, ParameterDefinition.__subclasses__]]
        A dict mapping between ParameterType values and ParameterDefinition subclasses.

    Methods:
    -------
    create_param_def(param_string: str, index: int) -> ParameterDefinition
        Takes a parameter string and index and returns a ParameterDefinition of the
        appropriate subclass
    """
    _param_defs = MappingProxyType({
                ParameterType.Text: TextParameterDefinition,
                ParameterType.Date: DateParameterDefinition,
                ParameterType.File: FileParameterDefinition,
                ParameterType.Dropdown: DropdownParameterDefinition
    })

    @classmethod
    def create_param_def(cls, param_string: str, index: int) -> ParameterDefinition:
        """Takes param string and index, returns appropriate ParameterDefinition object.

        Args:
            param_string (str): The full text of the parameter
            index (int): The index of the parameter
        """
        param_split = param_string.split("__")
        default_index = 2
        description = param_split[0]
        selectable_values = []
        param_class = cls._param_defs.get(ParameterType(param_split[1]))

        if param_class:
            defined_type = ParameterType(param_split[1])

            if defined_type == ParameterType.Dropdown:
                selectable_values = param_split[default_index:]
                if len(param_split) <= default_index:
                    msg = (f"Dropdown parameter '{param_split[0]}'"
                            "must have at least one selectable value.")
                    raise ValueError(msg)

            if len(param_split) > default_index:
                default = param_split[default_index]
            elif param_class in (TextParameterDefinition, DropdownParameterDefinition,
                                 FileParameterDefinition):
                default = ""
            elif param_class == DateParameterDefinition:
                default = None
            else:
                msg = f"Unknown parameter type {param_split[1]}."
                raise ValueError(msg)

            return param_class(
                arg_name=param_string,
                index=index,
                defined_type=defined_type,
                description=description,
                selectable_values=selectable_values,
                default=default
            )

        msg = f"Unknown parameter type {param_split[1]}."
        raise ValueError(msg)


@dataclass
class ParameterValue:
    """Dataclass for parameter values.

    Attributes:
    ----------
    index : int
        The position of the parameter in the script.
    description : str
        The name/description of the parameter to be displayed to users.
    value : any
        The value to be used for the specified parameter.

    Methods:
    -------
    __lt__(val: ParameterValue) -> bool
        Less than comparison method for ordering parameter values.
    """

    index: int
    description: str
    value: str

    def __lt__(self, val: ParameterValue) -> bool:
        return self.index < val.index


@dataclass
class ParameterValidationError:
    """Dataclass for parameter validation error messages.

    Attributes:
    ----------
    message : str
        The message describing the validation error.
    index : int
        The position of the parameter in the script.
    """

    message: str
    index: int


def get_parameters(script_text: str) -> list[ParameterDefinition]:
    """Extract a list of parameter definitions from a script's text.

    Args:
        script_text (str): The SQL script to extract parameters from.
    """
    raw_param_list = re.findall(r"\%\(.*?\)s", script_text)
    parsed_params = []

    for i, raw_param in enumerate(raw_param_list):
        param_string = raw_param[2:-2]
        parsed_params.append(
            ParamDefFactory.create_param_def(
                param_string=param_string, index=i))

    return parsed_params


def validate_parameters(
    script_text: str, parameter_vals: list[ParameterValue]
) -> list[ParameterValidationError]:
    """Validate parameter values against the parameters extracted from a script.

    Args:
        script_text (str) : SQL script to validate against.
        parameter_vals (list[ParameterValue]) : List of parameter values to validate.
    """
    parameter_def_list = get_parameters(script_text)

    validation = []
    indexes = []
    for parameter_val in parameter_vals:
        param_def = [i for i in parameter_def_list if i.index == parameter_val.index]
        if len(param_def) == 0:
            validation.append(
                ParameterValidationError(
                    message=f"No parameter found with index {parameter_val.index}",
                    index=parameter_val.index,
                )
            )
        elif parameter_val.index in indexes:
            validation.append(
                ParameterValidationError(
                    message=f"Duplicate parameter with index {parameter_val.index}",
                    index=parameter_val.index,
                )
            )
        elif len(param_def) > 1:
            validation.append(
                ParameterValidationError(
                    message="Duplicate index", index=parameter_val.index
                )
            )
        else:
            self_validation = param_def[0].validate(parameter_val)
            if self_validation is not None:
                validation.append(self_validation)

        indexes.append(parameter_val.index)
    return validation


def prepare_sql(
    script_text: str,
    param_vals: list[ParameterValue],
    param_defs: list[ParameterDefinition],
) -> tuple[list[LiteralString], dict[str, list[str]|str]]:
    """Returns a list of SQL commands and a dict mapping parameters to their values.

    Args:
        script_text (str): The SQL script to be split into a list of commands.
        param_vals (list[ParameterValue]): Values for the script's parameters.
        param_defs (list[ParameterDefinition]): Definitions for the script's parameters.
    """
    param_dict: dict[str, list[str]|str]= {}
    for param_val in param_vals:
        if param_defs[param_val.index].defined_type == ParameterType.File:
            param_path = Path(param_val.value)
            with param_path.open("r",encoding="UTF-8") as filereader:
                lines = [x.strip() for x in filereader]
            param_dict[param_defs[param_val.index].arg_name] = lines
        else:
            param_dict[param_defs[param_val.index].arg_name] = param_val.value

    commands = [cast("LiteralString",
                     x.strip()) for x in script_text.split(";") if x.strip()]

    return commands, param_dict

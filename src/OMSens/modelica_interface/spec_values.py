# Checks for the values of an experiment specification before they are written into an OMC script or
#   into a command line. The specification is a JSON file that may come from someone else, so a value
#   must never be able to add statements to the script or commands to the command line.
# Std
import math
import re

# A Modelica class name: identifiers joined by dots, for example "Modelica.Blocks.Examples.PID_Controller"
_class_name_regex = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")
# A Modelica variable name: as a class name, and each identifier can have array subscripts, for
#   example "body.r[1]" or "m[2,3].x"
_variable_name_regex = re.compile(
    r"[A-Za-z_][A-Za-z0-9_]*(\[[0-9]+(,[0-9]+)*\])?"
    r"(\.[A-Za-z_][A-Za-z0-9_]*(\[[0-9]+(,[0-9]+)*\])?)*")


class InvalidSpecValueException(ValueError):
    pass


def numberValue(value, value_name):
    # Returns the value as an int or a float. Strings are accepted only if they are a number
    if isinstance(value, bool):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a number"))
    if isinstance(value, int):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a number"))
    if not math.isfinite(number):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a finite number"))
    return number


def integerValue(value, value_name):
    # Returns the value as an int. Floats and strings are accepted only if they are a whole number
    number = numberValue(value, value_name)
    if number != int(number):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a whole number"))
    return int(number)


def classNameValue(value, value_name):
    if not isinstance(value, str) or not _class_name_regex.fullmatch(value):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a Modelica class name"))
    return value


def variableNameValue(value, value_name):
    if not isinstance(value, str) or not _variable_name_regex.fullmatch(value):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a Modelica variable name"))
    return value


def filePathValue(value, value_name):
    # The path is written between double quotes in the script, so it can't have a double quote or a
    #   line break. Backslashes are replaced by the callers, see ModelicaModelBuilder.mosScriptString
    if not isinstance(value, str) or value == "" or any(c == '"' or ord(c) < 32 for c in value):
        raise InvalidSpecValueException(_errorStr(value, value_name, "a file path"))
    return value


def _errorStr(value, value_name, expected):
    return "The value {0!r} of \"{1}\" is not {2}.".format(value, value_name, expected)

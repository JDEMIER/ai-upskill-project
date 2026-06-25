"""Simple calculator tool."""

from typing import Any


def calculator(expression: str) -> dict[str, Any]:
    """
    Evaluate a mathematical expression.

    Args:
        expression: Math expression, for example "2 + 2" or "10 * 5".

    Returns:
        Dict with result or error.
    """
    try:
        result = eval(expression, {"__builtins__": {}}, {})

        return {
            "success": True,
            "result": result,
            "expression": expression,
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error),
            "expression": expression,
        }


CALCULATOR_SCHEMA = {
    "name": "calculator",
    "description": "Evaluate mathematical expressions. Use for arithmetic calculations.",
    "parameters": {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": (
                    "Mathematical expression to evaluate, "
                    "for example '2 + 2' or '10 * 5'"
                ),
            }
        },
        "required": ["expression"],
    },
}


if __name__ == "__main__":
    print(calculator("2 + 2"))
    print(calculator("10 * 5 + 3"))
    print(calculator("invalid"))

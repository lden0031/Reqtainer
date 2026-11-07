import math


def evaluate_expression(expression: str) -> float:
    """Evaluates basic arithmetic expressions safely using standard library."""
    allowed_names = {"sqrt": math.sqrt, "pow": math.pow, "pi": math.pi}
    code = compile(expression, "<string>", "eval")
    for name in code.co_names:
        if name not in allowed_names:
            raise NameError(f"Use of {name} is not allowed")
    return float(eval(code, {"__builtins__": {}}, allowed_names))
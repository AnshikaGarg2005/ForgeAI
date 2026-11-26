"""Bounded operations available to generated agents."""

import ast
import datetime
import json
import math
import operator
import urllib.request
from urllib.parse import urlencode

from pydantic import Field

from .schema import Record


class Lookup(Record):
    source: str
    column: str
    value: str


class Calculation(Record):
    expression: str = Field(min_length=1, max_length=120)


class Coordinates(Record):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class DateArgs(Record):
    pass


class Result(Record):
    value: dict | list | str | float
    citations: list[str] = []


ARGS = {
    "csv_lookup": Lookup,
    "calculator": Calculation,
    "current_date": DateArgs,
    "weather": Coordinates,
}
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def calculate(expr):
    def visit(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            v = float(n.value)
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = visit(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        elif isinstance(n, ast.BinOp) and type(n.op) in OPS:
            v = OPS[type(n.op)](visit(n.left), visit(n.right))
        else:
            raise ValueError("unsupported arithmetic")
        if not math.isfinite(v) or abs(v) > 1e15:
            raise ValueError("arithmetic limit")
        return v

    return visit(ast.parse(expr, mode="eval").body)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("redirect denied")


def execute(call, allow, chunks):
    if call.name not in allow:
        raise PermissionError("tool outside agent allowlist")
    a = ARGS[call.name].model_validate(call.arguments)
    if isinstance(a, Lookup):
        hits = [
            c
            for c in chunks
            if c.row and c.source == a.source and c.row.get(a.column) == a.value
        ][:25]
        return Result(value=[c.row for c in hits], citations=[c.id for c in hits])
    if isinstance(a, Calculation):
        return Result(value=calculate(a.expression))
    if isinstance(a, DateArgs):
        return Result(
            value=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        )
    url = "https://api.open-meteo.com/v1/forecast?" + urlencode(
        dict(**a.model_dump(), current="temperature_2m")
    )
    with urllib.request.build_opener(NoRedirect).open(url, timeout=8) as r:
        return Result(value=json.loads(r.read(32000))["current"])

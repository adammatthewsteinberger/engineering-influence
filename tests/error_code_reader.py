"""Reads every error code the application can raise, and the HTTP statuses it can carry, from the source.

A code is often not a literal at the raise: it is a parameter, a variable, or a value built from a stage name
(``SCREENPLAY_{stage}_INVALID``). This reader follows each one back through the calls that pass it, so the frozen list
in ``tests/contracts/snapshots/error_codes.json`` and the table in ``docs/INTERACTIONS.md`` hold the same codes.
"""

import ast
from collections import defaultdict
from pathlib import Path
from typing import Any

from engineering_influence.services.screenplay_recipes import ScreenplayRecipes

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "engineering_influence"
Modules = dict[Path, tuple[ast.Module, dict[ast.AST, ast.AST]]]


def parsed_modules() -> Modules:
    """Every source module's tree, and the parent of each node in it."""
    found: Modules = {}
    for path in sorted(SOURCE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        found[path] = (tree, parents)
    return found


def call_name(call: ast.Call) -> str:
    return getattr(call.func, "id", getattr(call.func, "attr", ""))


def enclosing_function(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> Any:
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    return None


def positional_index(function: Any, name: str) -> int | None:
    """Where a parameter sits among the arguments a caller passes by position (self excluded), or None if keyword-only."""
    names = [arg.arg for arg in function.args.args]
    names = names[1:] if names[:1] == ["self"] else names
    return names.index(name) if name in names else None


def literal_values(expr: ast.expr) -> set[object]:
    if isinstance(expr, ast.Constant):
        return {expr.value}
    if isinstance(expr, ast.IfExp):
        return literal_values(expr.body) | literal_values(expr.orelse)
    return set()


def default_values(function: Any, name: str) -> set[object]:
    """The value a parameter takes when a caller leaves it out, or nothing when it has no default."""
    args = function.args
    positional = [arg.arg for arg in args.args]
    if name in positional:
        offset = len(positional) - len(args.defaults)
        index = positional.index(name)
        if index >= offset:
            return literal_values(args.defaults[index - offset])
    keyword = [arg.arg for arg in args.kwonlyargs]
    if name in keyword and args.kw_defaults[keyword.index(name)] is not None:
        return literal_values(args.kw_defaults[keyword.index(name)])
    return set()


def calls_to(
    name: str, param: str, index: int | None, modules: Modules, module: Path
) -> list[tuple[ast.Call, Path]]:
    """The calls to a function named ``name``: in its own module if there are any, otherwise anywhere in the source."""
    own = [
        (c, module)
        for c in ast.walk(modules[module][0])
        if isinstance(c, ast.Call) and call_name(c) == name
    ]
    if own:
        return own
    return [
        (c, path)
        for path, (tree, _) in modules.items()
        for c in ast.walk(tree)
        if isinstance(c, ast.Call)
        and call_name(c) == name
        and (any(k.arg == param for k in c.keywords) or (index is not None and index < len(c.args)))
    ]


def parameter_values(
    function: Any, name: str, module: Path, modules: Modules, depth: int
) -> set[object] | None:
    """What a parameter can be, from every call that passes it or leaves it to its default."""
    index = positional_index(function, name)
    found: set[object] = set()
    for call, call_module in calls_to(function.name, name, index, modules, module):
        given = next((k.value for k in call.keywords if k.arg == name), None)
        if given is None and index is not None and index < len(call.args):
            given = call.args[index]
        if given is None:
            found |= default_values(function, name)
            continue
        values = resolve(
            given,
            enclosing_function(call, modules[call_module][1]),
            call_module,
            modules,
            depth + 1,
        )
        if values is None:
            return None
        found |= values
    return found or None


def assigned_values(
    function: Any, name: str, module: Path, modules: Modules, depth: int
) -> set[object] | None:
    found: set[object] = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == name for t in node.targets
        ):
            values = resolve(node.value, function, module, modules, depth + 1)
            if values is None:
                return None
            found |= values
    return found or None


def final_code_values(modules: Modules) -> set[object] | None:
    """The codes a stage's check can raise: the constants its implementations return, and for an f-string such as
    ``SCREENPLAY_{stage}_INVALID`` one code for each stage of the screenplay plan."""
    stages = ScreenplayRecipes().plan().stages
    found: set[object] = set()
    for tree, _ in modules.values():
        for node in ast.walk(tree):
            if not (isinstance(node, ast.FunctionDef) and node.name == "final_code"):
                continue
            for ret in ast.walk(node):
                if isinstance(ret, ast.Return) and isinstance(ret.value, ast.Constant):
                    found.add(ret.value.value)
                if isinstance(ret, ast.Return) and isinstance(ret.value, ast.JoinedStr):
                    prefix, suffix = ret.value.values[0].value, ret.value.values[2].value
                    found |= {f"{prefix}{stage.upper()}{suffix}" for stage in stages}
    return found or None


def resolve(
    expr: ast.expr, function: Any, module: Path, modules: Modules, depth: int = 0
) -> set[object] | None:
    """The literal values an expression can take, or None when the test cannot read them from the source."""
    if depth > 6:
        return None
    if isinstance(expr, ast.Constant):
        return {expr.value}
    if isinstance(expr, ast.IfExp):
        body = resolve(expr.body, function, module, modules, depth + 1)
        orelse = resolve(expr.orelse, function, module, modules, depth + 1)
        return None if body is None or orelse is None else body | orelse
    if isinstance(expr, ast.Attribute) and expr.attr == "code":
        return set()  # a code forwarded from a caught error: counted where that error is raised
    if isinstance(expr, ast.Call) and call_name(expr) == "final_code":
        return final_code_values(modules)
    if isinstance(expr, ast.Name) and function is not None:
        if expr.id in [arg.arg for arg in function.args.args + function.args.kwonlyargs]:
            return parameter_values(function, expr.id, module, modules, depth)
        return assigned_values(function, expr.id, module, modules, depth)
    return None


def error_statuses() -> tuple[dict[str, set[int]], list[str]]:
    """Each code the source raises, with the HTTP statuses it can carry, and the raises the test could not read."""
    modules = parsed_modules()
    found: dict[str, set[object]] = defaultdict(set)
    unresolved: list[str] = []
    for path, (tree, parents) in modules.items():
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and call_name(node) == "ApplicationError"):
                continue
            keywords = {k.arg: k.value for k in node.keywords}
            function = enclosing_function(node, parents)
            codes = (
                resolve(keywords["code"], function, path, modules) if "code" in keywords else None
            )
            statuses = (
                resolve(keywords["http_status"], function, path, modules)
                if "http_status" in keywords
                else {400}
            )
            if codes is None or statuses is None:
                unresolved.append(f"{path.relative_to(ROOT)}:{node.lineno}")
                continue
            for code in codes:
                found[str(code)] |= statuses
    return {
        code: {int(status) for status in statuses} for code, statuses in found.items()
    }, unresolved

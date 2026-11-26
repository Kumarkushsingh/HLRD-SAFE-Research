"""Bounded, read-only proof for shallow copies of the verified route-arc mapping.

Only the unshadowed builtin dict(context[exact_key]) assignment is exposed as
its source mapping, and only when both the copy and its shared values remain
read-only. No executable code, keys, members or grounded data are rewritten.
"""
from __future__ import annotations
import ast
import copy

VERSION = 'grounded_route_arc_dict_copy_54296_v1'
MAPS = frozenset({'route_arcs'})
CONTEXTS = frozenset({'context', 'data', 'verified_context'})
READ_METHODS = frozenset({'get', 'items', 'keys', 'values'})
PURE_READS = frozenset({'isinstance', 'hasattr', 'len', 'list', 'tuple', 'set', 'sorted', 'sum', 'any', 'all', 'enumerate', 'zip'})


def unshadowed(name, tree, allowed_definition=None):
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.decorator_list:
            return False
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)) and n.id == name:
            return False
        if isinstance(n, ast.Attribute) and isinstance(n.ctx, (ast.Store, ast.Del)) and isinstance(n.value, ast.Name) and n.value.id == name:
            return False
        if isinstance(n, ast.Attribute) and n.attr in {'__globals__', '__code__', '__dict__', '__defaults__', '__kwdefaults__'}:
            return False
        if isinstance(n, ast.arg) and n.arg == name:
            return False
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name and n is not allowed_definition:
            return False
        if isinstance(n, ast.ImportFrom) and n.module == 'builtins':
            return False
        if isinstance(n, ast.alias) and (n.name in {'*', 'builtins'} or (n.asname or n.name.split('.')[0]) == name):
            return False
        if isinstance(n, ast.ExceptHandler) and n.name == name and n is not allowed_definition:
            return False
        if isinstance(n, (ast.Global, ast.Nonlocal)) and name in n.names:
            return False
        if isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name == name and n is not allowed_definition:
            return False
        if isinstance(n, ast.MatchMapping) and n.rest == name:
            return False
        if isinstance(n, ast.Name) and n.id in {'__builtins__', 'builtins', 'globals', 'locals', 'eval', 'exec', 'vars', 'getattr', 'delattr', '__import__'}:
            return False
    return True


def source_map(node):
    if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
            and isinstance(node.value, ast.Name) and node.value.id in CONTEXTS
            and isinstance(node.slice, ast.Constant) and node.slice.value in MAPS):
        return node.value.id, node.slice.value
    return None


def _readonly(scope, tree, calls, contexts):
    """Track mapping aliases, entry aliases and values yielded by map views."""
    nodes = list(ast.walk(scope))
    parents = {child: parent for parent in nodes for child in ast.iter_child_nodes(parent)}
    maps = set(MAPS)
    values = set()

    def family(n):
        if isinstance(n, ast.Name):
            return 'map' if n.id in maps else 'value' if n.id in values else None
        if source_map(n) or id(n) in calls:
            return 'map'
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and isinstance(n.func.value, ast.Name) and n.func.value.id in contexts
                and n.func.attr == 'get' and n.args and isinstance(n.args[0], ast.Constant)
                and n.args[0].value in MAPS):
            return 'map'
        if isinstance(n, ast.Subscript) and family(n.value):
            return 'value'
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Attribute) and family(n.func.value):
                return 'value' if n.func.attr in READ_METHODS else None
            if isinstance(n.func, ast.Name) and n.func.id in PURE_READS and any(family(a) for a in n.args):
                return 'value'
        if isinstance(n, (ast.Tuple, ast.List, ast.Set)) and any(family(e) for e in n.elts):
            return 'value'
        if isinstance(n, ast.Dict) and any(family(e) for e in n.values):
            return 'value'
        if isinstance(n, ast.IfExp) and (family(n.body) or family(n.orelse)):
            return 'value'
        if isinstance(n, ast.BoolOp) and any(family(v) for v in n.values):
            return 'value'
        if isinstance(n, ast.Starred):
            return family(n.value)
        if isinstance(n, (ast.GeneratorExp, ast.ListComp, ast.SetComp)) and family(n.elt):
            return 'value'
        if isinstance(n, ast.DictComp) and (family(n.key) or family(n.value)):
            return 'value'
        return None

    # Fixed point terminates because it can only add names from this AST.
    while True:
        previous = maps.copy(), values.copy()
        for n in nodes:
            if isinstance(n, (ast.Assign, ast.AnnAssign)):
                targets = n.targets if isinstance(n, ast.Assign) else [n.target]
                kind = family(n.value)
                for target in targets:
                    if isinstance(target, ast.Name) and kind:
                        (maps if kind == 'map' else values).add(target.id)
            if isinstance(n, (ast.For, ast.comprehension)):
                iterator = n.iter
                if (isinstance(iterator, ast.Call) and isinstance(iterator.func, ast.Attribute)
                        and family(iterator.func.value) == 'map'):
                    if iterator.func.attr == 'items' and isinstance(n.target, (ast.Tuple, ast.List)) and len(n.target.elts) == 2:
                        if isinstance(n.target.elts[1], ast.Name):
                            values.add(n.target.elts[1].id)
                    elif iterator.func.attr == 'values' and isinstance(n.target, ast.Name):
                        values.add(n.target.id)
            if isinstance(n, (ast.For, ast.comprehension)) and family(n.iter):
                values.update(t.id for t in ast.walk(n.target) if isinstance(t, ast.Name))
        if previous == (maps, values):
            break

    definitions = {}
    for n in nodes:
        # A shallow copy has the same entries but a distinct outer identity.
        # Erasing it is invalid when program control can observe that identity.
        if (isinstance(n, ast.Compare) and any(isinstance(op, (ast.Is, ast.IsNot)) for op in n.ops)
                and any(family(v) == 'map' for v in [n.left, *n.comparators])):
            return False
        bound_name = (n.name if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) else
                      n.rest if isinstance(n, ast.MatchMapping) else
                      (n.asname or n.name.split('.')[0]) if isinstance(n, ast.alias) else None)
        if bound_name in maps | values | contexts:
            return False
        if isinstance(n, (ast.Global, ast.Nonlocal)) and set(n.names) & (maps | values | contexts):
            return False
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)) and n.id in maps | values:
            parent = parents.get(n)
            if not isinstance(parent, (ast.Assign, ast.AnnAssign)):
                cursor = parent
                while isinstance(cursor, (ast.Tuple, ast.List)):
                    cursor = parents.get(cursor)
                if not (n.id in values and n.id not in maps and isinstance(cursor, (ast.For, ast.comprehension))
                        and family(cursor.iter)):
                    return False
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in contexts:
            parent = parents.get(n)
            if not (isinstance(parent, (ast.Subscript, ast.Attribute)) and parent.value is n
                    or isinstance(parent, ast.Call) and n in parent.args
                    or isinstance(parent, ast.Compare) and any(isinstance(op, (ast.In, ast.NotIn)) for op in parent.ops)
                    or isinstance(parent, ast.UnaryOp) and isinstance(parent.op, ast.Not)):
                return False
        # Nested callable/class objects can retain mappings through defaults,
        # closures or class attributes. They are outside this bounded proof.
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)) and n is not scope:
            return False
        if isinstance(n, (ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr, ast.Match)):
            return False
        if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Delete, ast.NamedExpr)):
            targets = n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]
            if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
                if family(n.value) and any(not isinstance(t, ast.Name) for t in targets):
                    return False
                # Retained/packed views could leak mutable mapped lists through
                # a subsequent iterator. Direct items()/values() loops above
                # are tracked; opaque view containers remain unsupported.
                if any(isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute)
                       and v.func.attr in {'items', 'values'} and family(v.func.value) == 'map'
                       for v in ast.walk(n.value)):
                    return False
            for target in targets:
                if isinstance(target, (ast.Subscript, ast.Attribute)) and family(target.value):
                    return False
                if isinstance(target, (ast.Subscript, ast.Attribute)) and isinstance(target.value, ast.Name) and target.value.id in contexts:
                    return False
                if isinstance(target, ast.Name) and target.id in contexts:
                    return False
                if isinstance(target, ast.Name) and target.id in maps | values:
                    definitions[target.id] = definitions.get(target.id, 0) + 1
                    if definitions[target.id] > 1 or not isinstance(n, (ast.Assign, ast.AnnAssign)):
                        return False
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)) and n.id in contexts:
            return False  # Includes loop/comprehension targets and walrus rebinding.
        if isinstance(n, ast.Return) and family(n.value):
            return False  # No mutable map/value escape through a return bundle.
        if isinstance(n, ast.Call):
            if id(n) in calls:
                continue
            if isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id in contexts:
                if n.func.attr != 'get' or n.keywords:
                    return False
            if isinstance(n.func, ast.Attribute) and family(n.func.value):
                if family(n.func.value) != 'map' or n.func.attr not in READ_METHODS or n.keywords:
                    return False
            elif any(family(a) for a in [*n.args, *(k.value for k in n.keywords)]):
                if not (isinstance(n.func, ast.Name) and n.func.id in PURE_READS and unshadowed(n.func.id, tree)):
                    return False
            for argument in [*n.args, *(k.value for k in n.keywords)]:
                if isinstance(argument, ast.Name) and argument.id in contexts:
                    if isinstance(n.func, ast.Name) and n.func.id in PURE_READS and unshadowed(n.func.id, tree):
                        continue
                    from hlrd_safe.coding.transparent_access import proves_context_access
                    helpers = [h for h in tree.body if isinstance(h, ast.FunctionDef) and isinstance(n.func, ast.Name) and h.name == n.func.id]
                    if len(helpers) != 1 or not unshadowed(helpers[0].name, tree, helpers[0]):
                        return False
                    # The reused access proof is restricted to leaf getters:
                    # generated callees cannot hide side effects behind another
                    # helper definition or a rebound exception constructor.
                    safe_callees = {'len', 'isinstance', 'hasattr', 'KeyError', 'ValueError', 'TypeError', 'RuntimeError'}
                    if any(isinstance(c, ast.Call) and not (
                            isinstance(c.func, ast.Name) and c.func.id in safe_callees
                            and unshadowed(c.func.id, tree)) for c in ast.walk(helpers[0])):
                        return False
                    keys = {a.value for a in ast.walk(n) if isinstance(a, ast.Constant) and isinstance(a.value, str)}
                    keys.add('candidate_hubs')
                    # A mandatory getter called only for validation may read a
                    # loop-selected key and discard its result. Reuse its
                    # existing fail-closed accessor proof, not its name.
                    if isinstance(parents.get(n), ast.Expr) and isinstance(n.func, ast.Name):
                        from hlrd_safe.coding.mandatory_context_access import is_mandatory_context_accessor
                        getter_definitions = [h for h in tree.body if isinstance(h, ast.FunctionDef) and h.name == n.func.id]
                        if (len(getter_definitions) == 1 and len(n.args) == 2 and not n.keywords
                                and n.args[0] is argument and is_mandatory_context_accessor(getter_definitions[0], tree)):
                            continue
                    if not any(proves_context_access(n, argument, ast.Constant(value=k), tree) for k in keys):
                        return False
    return True



def _helpers(tree):
    result = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            result.setdefault(node.name, []).append(node)
    return result


def _leaf_helper(call, tree, helpers, arity):
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.keywords:
        return None
    definitions = helpers.get(call.func.id, [])
    if len(definitions) != 1 or len(call.args) != arity:
        return None
    h = definitions[0]
    args = h.args
    params = [*args.posonlyargs, *args.args]
    if (h.decorator_list or len(params) != arity or args.defaults or args.kwonlyargs
            or args.vararg or args.kwarg or not unshadowed(h.name, tree, h)):
        return None
    return h, [p.arg for p in params]


def _getter(call, tree, helpers):
    """Only a leaf exact-key getter, with an optional explicit missing-key raise."""
    resolved = _leaf_helper(call, tree, helpers, 2)
    if resolved is None:
        return None
    h, names = resolved
    ctx, key = names
    body = list(h.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body.pop(0)
    if len(body) == 2:
        guard, ret = body
        test = guard.test if isinstance(guard, ast.If) else None
        if not (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name)
                and test.left.id == key and len(test.ops) == len(test.comparators) == 1
                and isinstance(test.ops[0], ast.NotIn) and isinstance(test.comparators[0], ast.Name)
                and test.comparators[0].id == ctx and not guard.orelse and len(guard.body) == 1):
            return None
        error = guard.body[0]
        if not (isinstance(error, ast.Raise) and error.cause is None
                and isinstance(error.exc, ast.Call) and isinstance(error.exc.func, ast.Name)
                and error.exc.func.id in {'KeyError', 'ValueError', 'TypeError', 'RuntimeError'}
                and unshadowed(error.exc.func.id, tree) and not error.exc.keywords):
            return None
        for argument in error.exc.args:
            if any(not isinstance(n, (ast.Constant, ast.JoinedStr, ast.FormattedValue, ast.Name, ast.Load))
                   or isinstance(n, ast.Name) and n.id not in names for n in ast.walk(argument)):
                return None
    elif len(body) == 1:
        ret = body[0]
    else:
        return None
    value = ret.value if isinstance(ret, ast.Return) else None
    if not (isinstance(value, ast.Subscript) and isinstance(value.value, ast.Name)
            and value.value.id == ctx and isinstance(value.slice, ast.Name) and value.slice.id == key):
        return None
    return call.args


def _copy_argument(call, tree, helpers):
    """Recognize only builtin dict(value) or a single-return helper doing that."""
    if not isinstance(call, ast.Call) or call.keywords or len(call.args) != 1:
        return None
    if isinstance(call.func, ast.Name) and call.func.id == 'dict':
        return call.args[0] if unshadowed('dict', tree) else None
    resolved = _leaf_helper(call, tree, helpers, 1)
    if resolved is None:
        return None
    helper, names = resolved
    body = list(helper.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body.pop(0)
    if len(body) != 1 or not isinstance(body[0], ast.Return):
        return None
    value = body[0].value
    if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'dict'
            and len(value.args) == 1 and not value.keywords and isinstance(value.args[0], ast.Name)
            and value.args[0].id == names[0] and unshadowed('dict', tree)):
        return call.args[0]
    return None


def expose_readonly_route_arc_copies(tree):
    """Return a validation-only AST. Unsupported or mutable copies stay rejected.

    Work on a clone so failed proofs cannot partially rewrite another check's
    view. Each admitted mapping, its original alias and its shared arc entries
    must remain read-only; no generated source or context data is edited.
    """
    original = tree
    # Solver-parameter setters are unrelated to arc data. Admit only the real
    # builtin applied to Params of a locally constructed gurobipy model.
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    for node in (n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == 'setattr'):
        call = parents.get(node)
        if not (isinstance(node.ctx, ast.Load) and isinstance(call, ast.Call)
                and call.func is node and _solver_parameter_setter(call, tree)):
            return original
    changed = False
    trial = copy.deepcopy(tree)
    helpers = _helpers(trial)
    for scope in trial.body:
        if not isinstance(scope, ast.FunctionDef) or scope.name != 'build_compact_hlrd_model' or scope.decorator_list:
            continue
        contexts = {p.arg for p in [*scope.args.posonlyargs, *scope.args.args]} & CONTEXTS
        definitions = {}
        for node in ast.walk(scope):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                definitions[node.id] = definitions.get(node.id, 0) + 1
        aliases = {}
        copies = {}
        roots = set()

        def root(value):
            source = source_map(value)
            if source and source[0] in contexts:
                return value
            if isinstance(value, ast.Name):
                return aliases.get(value.id)
            if isinstance(value, ast.Call):
                args = _getter(value, trial, helpers)
                if args is not None:
                    ctx, key = args
                    if isinstance(ctx, ast.Name) and ctx.id in contexts and isinstance(key, ast.Constant) and key.value == 'route_arcs':
                        return ast.copy_location(ast.Subscript(value=copy.deepcopy(ctx), slice=copy.deepcopy(key), ctx=ast.Load()), value)
            return None

        for statement in scope.body:
            if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
                continue
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            if len(targets) != 1 or not isinstance(targets[0], ast.Name) or definitions.get(targets[0].id) != 1:
                continue
            value = statement.value
            direct = root(value)
            if direct is not None:
                statement.value = copy.deepcopy(direct)
                aliases[targets[0].id] = direct
                roots.add(direct.value.id)
                continue
            argument = _copy_argument(value, trial, helpers)
            source = root(argument) if argument is not None else None
            if source is not None:
                replacement = ast.copy_location(ast.Call(func=ast.Name(id='dict', ctx=ast.Load()),
                    args=[copy.deepcopy(source)], keywords=[]), value)
                statement.value = replacement
                copies[id(replacement)] = source
                aliases[targets[0].id] = source
                roots.add(source.value.id)
        if not copies:
            continue
        if not unshadowed('dict', trial) or not _readonly(scope, trial, copies, roots):
            return original

        class Expose(ast.NodeTransformer):
            def visit_Call(self, node):
                if id(node) in copies:
                    return ast.copy_location(copy.deepcopy(copies[id(node)]), node)
                return self.generic_visit(node)
        Expose().visit(scope)
        changed = True
    return ast.fix_missing_locations(trial) if changed else original


def _solver_parameter_setter(call, tree):
    if len(call.args) != 3 or call.keywords or not unshadowed('setattr', tree):
        return False
    target = call.args[0]
    if not (isinstance(target, ast.Attribute) and target.attr == 'Params'
            and isinstance(target.value, ast.Name)):
        return False
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    scope = parents.get(call)
    while scope is not None and not isinstance(scope, ast.FunctionDef):
        scope = parents.get(scope)
    if scope is None or scope.name != 'build_compact_hlrd_model':
        return False
    model = target.value.id
    assignments = [n for n in ast.walk(scope) if isinstance(n, ast.Name)
                   and isinstance(n.ctx, (ast.Store, ast.Del)) and n.id == model]
    if len(assignments) != 1:
        return False
    assignment = parents.get(assignments[0])
    value = assignment.value if isinstance(assignment, ast.Assign) else None
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
            and value.func.attr == 'Model' and isinstance(value.func.value, ast.Name)):
        return False
    alias = value.func.value.id
    imports = [n for n in tree.body if isinstance(n, ast.Import)
               for a in n.names if a.name == 'gurobipy' and (a.asname or a.name) == alias]
    alias_bindings = [n for n in ast.walk(tree) if isinstance(n, ast.alias)
                      and (n.asname or n.name.split('.')[0]) == alias]
    if len(imports) != 1 or len(alias_bindings) != 1:
        return False
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)) and n.id == alias:
            return False
        if isinstance(n, ast.arg) and n.arg == alias:
            return False
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == alias:
            return False
        if isinstance(n, ast.Attribute) and isinstance(n.ctx, (ast.Store, ast.Del)) and isinstance(n.value, ast.Name) and n.value.id == alias:
            return False
    return True

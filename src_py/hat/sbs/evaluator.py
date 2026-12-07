from hat.sbs import common
from hat.sbs import parser


def evaluate_modules(modules: dict[str, parser.AstModule]
                     ) -> dict[common.Ref, common.Type]:
    """Evaluate modules."""
    refs = dict(_builtin_refs)

    for module in modules.values():
        for ast_type_def in module.type_defs.values():
            if ast_type_def.args:
                continue

            ref = common.Ref(module.name, ast_type_def.name)
            refs[ref] = _resolve_ref(modules, ref, [])

    refs = {ref: _inline_type(refs, t, {ref})
            for ref, t in refs.items()}

    return refs


def _resolve_ref(modules: dict[str, parser.AstModule],
                 ref: common.Ref,
                 args: list[common.Type]
                 ) -> common.Type:
    if ref in _builtin_arg_refs:
        ast_type_def = _builtin_arg_refs[ref]

    else:
        ast_type_def = modules[ref.module].type_defs[ref.name]

    if len(args) != len(ast_type_def.args):
        raise Exception("number of arguments doesn't match type definition")

    mappings = dict(zip((common.Ref(None, arg)
                         for arg in ast_type_def.args),
                        args))
    return _resolve_type(modules, ref.module, ast_type_def.type, mappings)


def _resolve_type(modules: dict[str, parser.AstModule],
                  module: str | None,
                  ast_type: parser.AstType,
                  mappings: dict[common.Ref, common.Type]
                  ) -> common.Type:
    ref = common.Ref(ast_type.module, ast_type.name)
    args = [_resolve_type(modules, module, arg, mappings)
            for arg in ast_type.args]
    entries = [(entry.name,
                _resolve_type(modules, module, entry.type, mappings))
               for entry in ast_type.entries]

    if ref in mappings:
        if args:
            raise Exception("substituted types don't support arguments")

        return mappings[ref]

    if ref in _builtin_refs:
        if args:
            raise Exception("simple builtin types don't have arguments")

        return ref

    if ref in _builtin_arg_refs:
        return _resolve_ref(modules, ref, args)

    if ref == common.Ref(None, 'Array'):
        if len(args) != 1:
            raise Exception('Array requires one argument')

        return common.ArrayType(args[0])

    if ref == common.Ref(None, 'Record'):
        if not entries:
            raise Exception('Record requires at least one entry')

        return common.RecordType(entries)

    if ref == common.Ref(None, 'Choice'):
        if not entries:
            raise Exception('Choice requires at least one entry')

        return common.ChoiceType(entries)

    if not ref.module:
        ref = ref._replace(module=module)

    if not args:
        return ref

    return _resolve_ref(modules, ref, args)


def _inline_type(refs: dict[common.Ref, common.Type],
                 t: common.Type,
                 parent_refs: set[common.Ref]
                 ) -> common.Type:
    if isinstance(t, common.Ref):
        if t in parent_refs or t not in refs:
            return t

        return _inline_type(refs, refs[t], {*parent_refs, t})

    if isinstance(t, common.ArrayType):
        return common.ArrayType(_inline_type(refs, t.t, parent_refs))

    if isinstance(t, common.RecordType):
        return common.RecordType(_inline_entries(refs, t.entries, parent_refs))

    if isinstance(t, common.ChoiceType):
        return common.ChoiceType(_inline_entries(refs, t.entries, parent_refs))

    return t


def _inline_entries(refs: dict[common.Ref, common.Type],
                    entries: list[tuple[str, common.Type]],
                    parent_refs: set[common.Ref]
                    ) -> list[tuple[str, common.Type]]:
    return [(name, _inline_type(refs, t, parent_refs))
            for name, t in entries]


_builtin_refs: dict[common.Ref, common.Type] = {
    common.Ref(None, 'None'): common.NoneType(),
    common.Ref(None, 'Boolean'): common.BooleanType(),
    common.Ref(None, 'Integer'): common.IntegerType(),
    common.Ref(None, 'Float'): common.FloatType(),
    common.Ref(None, 'String'): common.StringType(),
    common.Ref(None, 'Bytes'): common.BytesType()}


_builtin_arg_refs: dict[common.Ref, parser.AstTypeDef] = {
    common.Ref(None, type_def.name): type_def
    for type_def in parser.parse("""
        module Builtin

        Optional(a) = Choice {
            none: None
            value: a
        }
    """).type_defs.values()}

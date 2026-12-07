import pathlib
import typing

from hat import json
from hat import util

from hat.sbs import common
from hat.sbs import evaluator
from hat.sbs import parser
from hat.sbs.serializer import Serializer, DefaultSerializer


class Repository:
    """SBS schema repository.

    Supported initialization arguments:
        * string containing sbs schema
        * file path to .sbs file
        * path to directory recursively searched for .sbs files
        * other repository

    """

    def __init__(self,
                 *args: typing.Union['Repository', pathlib.Path, str]):
        self._modules = {}
        self._refs = {}

        self._add_modules(_parse_args(args))

    def encode(self,
               name: str | common.Ref,
               value: common.Data, *,
               serializer: type[Serializer] = DefaultSerializer
               ) -> util.Bytes:
        """Encode value."""
        ref = _parse_name(name) if isinstance(name, str) else name
        return serializer.encode(self._refs, ref, value)

    def decode(self,
               name: str | common.Ref,
               data: util.Bytes, *,
               serializer: type[Serializer] = DefaultSerializer
               ) -> common.Data:
        """Decode data."""
        ref = _parse_name(name) if isinstance(name, str) else name
        return serializer.decode(self._refs, ref, data)

    def to_json(self) -> json.Data:
        """Export repository content as json serializable data.

        Entire repository content is exported as json serializable data.
        New repository can be created from the exported content by using
        :meth:`Repository.from_json`.

        """
        return [parser.module_to_json(module)
                for module in self._modules.values()]

    @staticmethod
    def from_json(data: pathlib.Path | json.Data) -> 'Repository':
        """Create new repository from content exported as json serializable
        data.

        Creates a new repository from content of another repository that was
        exported by using :meth:`Repository.to_json`.

        """
        if isinstance(data, pathlib.Path):
            data = json.decode_file(data)

        repo = Repository()
        repo._add_modules(parser.module_from_json(i) for i in data)

        return repo

    def _add_modules(self, modules):
        for module in modules:
            if module.name in self._modules:
                raise Exception(f'duplicate module name {module.name}')

            self._modules[module.name] = module

        self._refs = evaluator.evaluate_modules(self._modules)


def _parse_args(args):
    for arg in args:
        if isinstance(arg, pathlib.Path):
            for path in ((i for i in arg.rglob('*.sbs') if i.is_file())
                         if arg.is_dir() else [arg]):
                yield parser.parse(path.read_text('utf-8'))

        elif isinstance(arg, Repository):
            yield from arg._modules.values()

        elif isinstance(arg, str):
            yield parser.parse(arg)

        else:
            raise ValueError('unsupported arg')


def _parse_name(name):
    segments = name.split('.', 1)
    module = segments[0] if len(segments) > 1 else None
    return common.Ref(module, segments[-1])

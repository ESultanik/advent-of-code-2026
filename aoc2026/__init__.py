import inspect
import re
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from functools import update_wrapper, wraps
from importlib import import_module
from inspect import Parameter, Signature, isabstract
from pathlib import Path
from pkgutil import iter_modules
from tempfile import NamedTemporaryFile
from typing import Any, ClassVar, NewType, Self, get_origin, override


class Example[T]:
    def __init__(self, input_str: str, result: T, skip: bool = False, **kwargs: Any) -> None:
        self.input_str: str = input_str
        self.result: T = result
        self.skip: bool = skip
        self.kwargs: dict[str, Any] = kwargs


class Challenge[T]:
    def __init__(
        self,
        day: int,
        part: int,
        func: Callable[..., T],
        examples: Iterable[Example[T]] = (),
    ) -> None:
        self.day: int = day
        self.part: int = part
        self.func: Callable[..., T] = func
        self.examples: list[Example[T]] = list(examples)
        self.__name__: str = getattr(func, "__name__", repr(func))
        update_wrapper(self, func)

    def __call__(self, *args: Any, **kwargs: Any) -> T:
        return self.func(*args, **kwargs)

    def validate(self, example: Example[T]) -> None:
        with NamedTemporaryFile("w", delete_on_close=False) as tmpfile:
            tmpfile.write(example.input_str)
            tmpfile.close()
            result = self.func(Path(tmpfile.name), **example.kwargs)
        if result != example.result:
            raise ValueError(
                f"Day {self.day} Part {self.part} {self.__name__}: example "
                f"expected {example.result!r} but got {result!r}"
            )

    def validate_examples(self) -> None:
        for e in self.examples:
            if not e.skip:
                self.validate(e)

    @override
    def __str__(self) -> str:
        return self.__name__


CHALLENGES: dict[int, dict[int, Challenge[Any]]] = {}


class ChallengeWrapper(ABC):
    wrappers: ClassVar[list[type[ChallengeWrapper]]] = []

    def __init__(self, func: Callable[..., Any], signature: Signature) -> None:
        self.func: Callable[..., Any] = func
        self.signature: Signature = signature
        update_wrapper(self, func)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if not isabstract(cls):
            ChallengeWrapper.wrappers.append(cls)

    @abstractmethod
    def __call__(self) -> Callable[..., Any]:
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def wrap(cls, func: Callable[..., Any], signature: Signature) -> Self | None:
        raise NotImplementedError


class SingleParamChallengeWrapper[T](ChallengeWrapper, ABC):
    def __init__(self, func: Callable[..., Any], signature: Signature, param: Parameter) -> None:
        super().__init__(func=func, signature=signature)
        self.param: Parameter = param

    @override
    def __call__(self) -> Callable[..., Any]:
        @wraps(self.func)
        def wrapper(path: Path, **kwargs: Any) -> Any:
            return self.func(self.convert(path), **kwargs)

        return wrapper

    @abstractmethod
    def convert(self, path: Path) -> T:
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def validate(cls, param: Parameter) -> bool:
        raise NotImplementedError

    @classmethod
    @override
    def wrap(cls, func: Callable[..., Any], signature: Signature) -> Self | None:
        required_args = [
            param for param in signature.parameters.values() if param.default is Parameter.empty
        ]
        if len(required_args) != 1 or not cls.validate(required_args[0]):
            return None
        return cls(func=func, signature=signature, param=required_args[0])


class PathWrapper(SingleParamChallengeWrapper[str | Path]):
    @classmethod
    @override
    def validate(cls, param: Parameter) -> bool:
        return (
            param.name == "path"
            or param.annotation is Path
            or (param.annotation is str and param.name != "data")
        )

    @override
    def convert(self, path: Path) -> str | Path:
        if self.param.annotation is str:
            return str(path)
        return path


class LinesWrapper(SingleParamChallengeWrapper[list[str]]):
    @override
    def convert(self, path: Path) -> list[str]:
        with path.open() as f:
            return f.readlines()

    @classmethod
    @override
    def validate(cls, param: Parameter) -> bool:
        annotation = param.annotation
        return param.name == "lines" or annotation is list or get_origin(annotation) is list


class DataWrapper(SingleParamChallengeWrapper[str]):
    @override
    def convert(self, path: Path) -> str:
        return path.read_text()

    @classmethod
    @override
    def validate(cls, param: Parameter) -> bool:
        return param.name == "data" and param.annotation in (Parameter.empty, str)


_last_day: int | None = None
_last_example: str | None = None

NoResult = NewType("NoResult", object)
NO_RESULT = NoResult(object())


class challenge:
    """Decorator that registers a function as one part of a day's puzzle.

    Use ``@challenge(day=N)`` for each new part. Use ``@challenge.next(result=...)`` for a
    part that reuses the input of the previous ``@example`` with a different expected result.
    """

    def __init__(self, day: int, part: int | None = None) -> None:
        global _last_day
        self.parts: dict[int, Challenge[Any]] = CHALLENGES.setdefault(day, {})
        if part is None:
            part = len(self.parts)
        elif part in self.parts:
            raise ValueError(
                f"Day {day} part {part} is already assigned to {self.parts[part].__name__}"
            )
        self.day: int = day
        self.part: int = part
        _last_day = day

    def __call__[T](self, func: Callable[..., T]) -> Challenge[T]:
        signature = inspect.signature(func)
        for wrapper_type in ChallengeWrapper.wrappers:
            wrapped = wrapper_type.wrap(func=func, signature=signature)
            if wrapped is not None:
                registered = Challenge[T](day=self.day, part=self.part, func=wrapped())
                self.parts[self.part] = registered
                return registered
        raise TypeError(f"Unexpected parameter: {func!s}{signature!s}")

    @staticmethod
    def next_part[T](
        result: T | NoResult = NO_RESULT, skip: bool = False, **kwargs: Any
    ) -> Callable[[Callable[..., T]], Challenge[T]]:
        if _last_day is None:
            raise ValueError("@challenge.next_part can only be used after a previous @challenge")
        last_day = _last_day
        if result is NO_RESULT:
            if skip:
                raise ValueError(
                    "`@challenge.next_part(skip=True)` can only be used if also provided a `result`"
                )
            return challenge(day=last_day)
        else:
            if _last_example is None:
                raise ValueError("@challenge.next_part can only be used after a previous @example")
            last_example = _last_example

            def wrapper(func: Callable[..., T]) -> Challenge[T]:
                registered = challenge(day=last_day)(func)
                return example(last_example, result=result, skip=skip, **kwargs)(registered)  # type: ignore

        return wrapper


def example[T](
    input_str: str, result: T, skip: bool = False, **kwargs: Any
) -> Callable[[Challenge[T]], Challenge[T]]:
    global _last_example
    _last_example = input_str

    def wrapper(func: Challenge[T]) -> Challenge[T]:
        if not isinstance(func, Challenge):
            raise TypeError(
                "@example can only be used on a Challenge "
                f"or a function annotated with @challenge, not {func!r}"
            )
        new_example = Example(input_str=input_str, result=result, skip=skip, **kwargs)
        func.examples = [new_example, *func.examples]
        return func

    return wrapper


def regex[T](
    pattern: re.Pattern[str] | str,
) -> Callable[[Callable[[list[re.Match[str] | None]], T]], Callable[[list[str]], T]]:
    compiled = re.compile(pattern)

    def wrapper(func: Callable[[list[re.Match[str] | None]], T]) -> Callable[[list[str]], T]:
        @wraps(func)
        def converter(lines: list[str]) -> T:
            return func([compiled.match(line) for line in lines])

        return converter

    return wrapper


# Import every module in this package so that their @challenge decorators run.
package_dir = Path(__file__).resolve().parent
for _, module_name, _ in iter_modules([str(package_dir)]):
    if module_name != "__main__":
        import_module(f"{__name__}.{module_name}")

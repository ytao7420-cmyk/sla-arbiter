"""Minimal genlayer stub for contract unit tests. Not used on-chain."""

from __future__ import annotations

from typing import Any, Callable, Generic, TypeVar, Iterator

K = TypeVar("K")
V = TypeVar("V")


def allow_storage(cls):
    return cls


class Address(str):
    pass


class u256(int):
    def __add__(self, other):
        return u256(int(self) + int(other))


class DynArray(list, Generic[V]):
    pass


class TreeMap(dict, Generic[K, V]):
    pass


class _Message:
    sender_address = Address("0x" + "11" * 20)


class _Web:
    pages: dict[str, str] = {}
    fail_urls: set[str] = set()

    @classmethod
    def render(cls, url: str, mode: str = "text") -> str:
        if url in cls.fail_urls:
            raise RuntimeError("render failed")
        if url not in cls.pages:
            raise RuntimeError("unknown url")
        return cls.pages[url]


class _Nondet:
    web = _Web
    next_prompt_result: Any = None
    prompts: list[str] = []

    @classmethod
    def exec_prompt(cls, prompt: str) -> str:
        cls.prompts.append(prompt)
        result = cls.next_prompt_result
        if callable(result):
            return result(prompt)
        if result is None:
            raise RuntimeError("no prompt result configured")
        return result


class _Eq:
    last_fn: Callable | None = None
    last_principle: str | None = None
    override: Any = None

    @classmethod
    def prompt_comparative(cls, fn: Callable, principle: str):
        cls.last_fn = fn
        cls.last_principle = principle
        if cls.override is not None:
            return cls.override
        return fn()

    @classmethod
    def prompt_non_comparative(cls, *args, **kwargs):
        raise AssertionError("SLAArbiter must not use non-comparative consensus as the settlement path")

    @classmethod
    def strict_eq(cls, *args, **kwargs):
        raise AssertionError("SLAArbiter must not settle a verdict with strict_eq")


class _Public:
    @staticmethod
    def write(fn):
        return fn

    @staticmethod
    def view(fn):
        return fn


class Contract:
    """Zero-initialize annotated storage fields the way GenVM would."""

    def __new__(cls, *args, **kwargs):
        inst = object.__new__(cls)
        annotations = {}
        for base in reversed(cls.__mro__):
            annotations.update(getattr(base, "__annotations__", {}) or {})
        for name, typ in annotations.items():
            typ_name = typ if isinstance(typ, str) else getattr(getattr(typ, "__origin__", typ), "__name__", getattr(typ, "__name__", ""))
            origin = typ if isinstance(typ, str) else getattr(typ, "__origin__", typ)
            if typ is Address or origin is Address or typ_name in ("Address",):
                setattr(inst, name, Address("0x" + "00" * 20))
            elif typ is u256 or origin is u256 or typ_name in ("u256",) or str(typ_name).startswith("u256"):
                setattr(inst, name, u256(0))
            elif origin is TreeMap or typ is TreeMap or str(typ_name).startswith("TreeMap"):
                setattr(inst, name, TreeMap())
            elif origin is DynArray or typ is DynArray or str(typ_name).startswith("DynArray"):
                setattr(inst, name, DynArray())
            elif typ is str or typ_name in ("str",):
                setattr(inst, name, "")
            elif typ is bool or typ_name in ("bool",):
                setattr(inst, name, False)
        return inst


class gl:
    Contract = Contract
    message = _Message
    nondet = _Nondet
    eq_principle = _Eq
    public = _Public


def reset_stub(*, sender: str | None = None) -> None:
    gl.message.sender_address = Address(sender or ("0x" + "11" * 20))
    _Web.pages = {}
    _Web.fail_urls = set()
    _Nondet.next_prompt_result = None
    _Nondet.prompts = []
    _Eq.last_fn = None
    _Eq.last_principle = None
    _Eq.override = None

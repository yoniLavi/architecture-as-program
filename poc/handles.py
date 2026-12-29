"""Capability handles — the runtime form of the proposal's `with` clauses.

Each handle is an object whose available operations match its declared scope.
This is where "capabilities as declared requirements" becomes concrete: a node
receives handle objects as explicit arguments and has no other way to reach
external authority. The handle's *surface* is the enforcement:

* `InferenceLLM`     (`LLMClient<inference>`)       — model access, NO tool calling.
* `ToolLLM`          (`LLMClient<[tools]>`)         — model access + only its named tools.
* `ReadDBHandle`     (`DBHandle<scope, read>`)      — read only, scoped to one store.
* `ReadWriteDBHandle`(`DBHandle<scope, read-write>`)— read *and* write, scoped to one store.
* `AppendDBHandle`   (`DBHandle<scope, append>`)    — append only, NO read (write-once log).
* `ResponseChannel`  (`ResponseChannel<...>`)       — write-only sink.
* `EventEmitter`     (`EventEmitter<topic>`)        — write-only sink.
* `Clock`            (`Clock`)                      — read the wall clock, nothing else.
* `HTTPClient`       (`HTTPClient<[host, ...]>`)    — outbound HTTP, allowlisted hosts only.
* `Notifier`         (`Notifier<channel>`)          — write-only notification sink.
* `ReadStateHandle`  (`StateHandle<name, read>`)    — look up a key in one named store.
* `ReadWriteStateHandle` (`StateHandle<name, read-write>`) — read and change it.

The three `DBHandle` surfaces make the mode lattice concrete: `read-write` covers both `read` and
`append`, while `read` and `append` are mutually incomparable — neither handle's operations are a
superset of the other's (a reader cannot append; an appender cannot read).

Fidelity: this is host-discipline enforcement. `InferenceLLM` *has no* tool
method, so a node holding one cannot call a tool — but Python cannot stop a
malicious node from reaching around the object model entirely (e.g. `import os`).
Unforgeable confinement is the job of the WASM/WASI tier (a later change).
"""

from __future__ import annotations

import contextlib
import json
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from type_parser import TARGET_KINDS, TApp, TList, TName, TString, parse_type, target_scope

from .llm import LLMBackend, LLMRequest, LLMResponse
from .trace import record_model
from .values import DeliveryConfirmation


class CapabilityError(RuntimeError):
    """Raised when code attempts to exercise authority a handle does not grant —
    e.g. calling a tool outside an `LLMClient`'s allowlist."""


class BudgetExhausted(RuntimeError):
    """Raised when a metered budget is spent (weave B2.1, design D17). A sibling of
    `CapabilityError`, never its subclass: running out of a granted allowance is not
    exercising authority that was never granted, so `except CapabilityError` does not
    catch it. Today only a count-only bind (`uses` with no value bound) raises it; a
    spent bind that binds a payee or an amount stays a `CapabilityError`, the "pay
    once" every harness counts as a refusal."""

    def __init__(self, message: str, *, kind: str = "Uses", limit: int | None = None,
                 spent: int | None = None):  # fmt: skip
        super().__init__(message)
        # Which budget: `Uses` (a count-only bind), `Fuel` or `Deadline` (a store's).
        self.kind, self.limit, self.spent = kind, limit, spent


class RevokedCapabilityError(RuntimeError):
    """Raised when code exercises a capability instance that has been revoked at
    runtime. The loud-failure sibling of `CapabilityError`: an out-of-scope tool
    call was never granted; a revoked handle *was* granted and then withdrawn."""


# ── LLM handles ────────────────────────────────────────────────────


@dataclass
class InferenceLLM:
    """`LLMClient<inference>` — model access without tool calling.

    There is deliberately no `call_tool` / tool-offering method. A node holding
    this handle can be *influenced* by adversarial input (its classification may
    be wrong) but has no mechanism to *act* on it."""

    backend: LLMBackend

    def infer(self, *, system: str, prompt: str, task: str) -> str:
        # offered_tools is forced empty: the model is never even told tools exist.
        resp = _model(
            self.backend, LLMRequest(system=system, prompt=prompt, offered_tools=(), task=task)
        )
        return resp.text


@dataclass
class ToolLLM:
    """`LLMClient<[tools]>` — model access plus exactly the named tools.

    The model is only offered tools in `allowed_tools`; if it nonetheless
    requests a tool outside that set, the handle raises `CapabilityError`. Tool
    implementations are supplied per call by the node (which owns the authority,
    e.g. a `DBHandle`, that the tool draws on)."""

    backend: LLMBackend
    allowed_tools: frozenset[str]
    _MAX_ROUNDS: int = field(default=3, compare=False)

    def respond(
        self,
        *,
        system: str,
        prompt: str,
        tools: Mapping[str, Callable[..., str]] | None = None,
        within: tuple[frozenset[str], ...] = (),
    ) -> str:
        # `within` is how a routing-point facade (`poc/attenuate.py`) narrows this
        # handle for a sub-graph: each bound is intersected with the handle's own
        # scope, so it can only take tools away, and the offer and the refusal
        # below both read the result.
        allowed = self._allowed(within)
        tools = tools or {}
        offered = tuple(sorted(allowed))
        convo = prompt
        for _ in range(self._MAX_ROUNDS):
            resp = _model(
                self.backend,
                LLMRequest(system=system, prompt=convo, offered_tools=offered, task="respond"),
            )
            if not resp.tool_calls:
                return resp.text
            results = []
            for call in resp.tool_calls:
                if call.name not in allowed:
                    raise CapabilityError(
                        f"node attempted tool {call.name!r} outside its "
                        f"LLMClient scope {sorted(allowed)}"
                    )
                impl = tools.get(call.name)
                if impl is None:
                    raise CapabilityError(
                        f"tool {call.name!r} is in scope but no implementation was provided"
                    )
                results.append(f"[TOOL RESULT {call.name}] {impl(**call.arguments)}")
            convo = prompt + "\n\n" + "\n".join(results)
        return resp.text

    def _allowed(self, within: tuple[frozenset[str], ...]) -> frozenset[str]:
        allowed = self.allowed_tools
        for bound in within:
            allowed = allowed & bound
        return allowed

    def step(
        self, *, system: str, prompt: str, within: tuple[frozenset[str], ...] = ()
    ) -> LLMResponse:
        """One round of the tool loop, for a confined component that runs the loop
        itself: the model is offered exactly the tools in scope, and its reply is
        returned whole, tool requests included. Acting on a request is the
        component's, and it can act only on a tool its world imports.

        It replaced the confined adapter's reach through the handle to its
        `backend`, which the effect log could not see (design D19)."""
        offered = tuple(sorted(self._allowed(within)))
        return _model(
            self.backend,
            LLMRequest(system=system, prompt=prompt, offered_tools=offered, task="respond"),
        )


# When the running node's time is spent, by `time.monotonic()`, and the limit it was given (ms).
_TIME: ContextVar[tuple[float, int] | None] = ContextVar("node_time", default=None)


@contextmanager
def time_limit(ms: int | None) -> Iterator[None]:
    """Inside, a wait for a model ends when `ms` have passed since the start."""
    token = _TIME.set(None if ms is None else (time.monotonic() + ms / 1000, ms))
    try:
        yield
    finally:
        _TIME.reset(token)


def _in_time(backend: LLMBackend, request: LLMRequest) -> LLMResponse:
    """The model's answer, if it comes in what is left of the node's time. The engine's deadline
    stops a guest's own code and not a wait in the host, so a model that never answers would
    otherwise hold the run for good. An answer that comes later is dropped: the thread that waits
    for it holds the question alone, and no handle."""
    if (limit := _TIME.get()) is None:
        return backend.generate(request)
    until, ms = limit
    got: queue.SimpleQueue = queue.SimpleQueue()

    def ask() -> None:
        try:
            got.put((backend.generate(request), None))
        except BaseException as error:
            got.put((None, error))

    threading.Thread(target=ask, name="model-wait", daemon=True).start()
    try:
        answer, error = got.get(timeout=max(0.0, until - time.monotonic()))
    except queue.Empty:
        raise BudgetExhausted(
            f"deadline passed: {ms}ms, waiting for the model", kind="Deadline", limit=ms
        ) from None
    if error is not None:
        raise error
    return answer


def _model(backend: LLMBackend, request: LLMRequest) -> LLMResponse:
    """`backend.generate(request)`, logged as a model entry of the effect log
    against the call it is made inside (design D19)."""
    try:
        response = _in_time(backend, request)
    except BaseException as error:
        record_model(request, error=error)
        raise
    record_model(request, response)
    return response


# ── Data / sink handles ────────────────────────────────────────────


@dataclass
class ReadDBHandle:
    """`DBHandle<scope, read>` — read-only access to a single named store. There
    is no `write` method, so a node holding this cannot mutate the store."""

    scope: str
    _data: Mapping[str, list[str]]

    def read(self, key: str) -> list[str]:
        return list(self._data.get(key, []))


@dataclass
class ReadWriteDBHandle:
    """`DBHandle<scope, read-write>` — read *and* write a single named store.

    Owns a private copy of its store slice (see `provision`), so writes through
    this handle stay local to one assembly and never leak back into the shared
    `stores` mapping or another graph's view. `write` appends a record to the
    list at `key`, and `read` returns it — enough to make a write-then-read
    observable without modelling transactions or deletion."""

    scope: str
    _data: dict[str, list[str]]

    def read(self, key: str) -> list[str]:
        return list(self._data.get(key, []))

    def write(self, key: str, value: str) -> None:
        self._data.setdefault(key, []).append(value)

    def append(self, record: str) -> None:
        """`read-write` covers `append` in the mode lattice, so the handle has the
        operation. A log has no key; its records are the list under the store's
        own name, so `read(scope)` returns them. This is what an `append` view of
        this handle, routed to a sub-graph, writes through."""
        self.write(self.scope, record)


@dataclass
class AppendDBHandle:
    """`DBHandle<scope, append>` — append-only access to a write-once log.

    Deliberately has no `read`: a node that can append to an audit store must not
    thereby be able to read it back. This is the least-authority sibling of
    `ReadDBHandle` (which has no `write`), and it makes the `read`/`append`
    incomparability of the mode lattice concrete at the surface. `appended`
    exposes the log for inspection by the host/tests, not through a capability
    operation the node holds."""

    scope: str
    appended: list[str] = field(default_factory=list)

    def append(self, record: str) -> None:
        self.appended.append(record)


@dataclass
class ResponseChannel:
    """`ResponseChannel<session>` — write-only sink for replies to one session."""

    session_id: str
    sent: list[str] = field(default_factory=list)

    def send(self, text: str) -> DeliveryConfirmation:
        self.sent.append(text)
        return DeliveryConfirmation(session_id=self.session_id, delivered=True)


@dataclass
class EventEmitter:
    """`EventEmitter<topic>` — write-only sink for emitting events to one topic."""

    topic: str
    emitted: list[str] = field(default_factory=list)

    def emit(self, event: str) -> None:
        self.emitted.append(event)


# ── I/O handles (clock, outbound HTTP, notification) ───────────────


@dataclass(frozen=True)
class WallTime:
    """A wall-clock reading: seconds plus nanoseconds since the epoch. Mirrors the
    `datetime` record of `wasi:clocks/wall-clock`, which is the interface the
    confined tier grants for the same capability."""

    seconds: int
    nanoseconds: int


# When the input of the run in hand arrived; None outside a run.
_ARRIVED: ContextVar[WallTime | None] = ContextVar("arrived", default=None)


@contextmanager
def arrived(at: WallTime | None) -> Iterator[None]:
    """Every clock read inside answers `at`; if it is None, what it would have answered anyway.
    It is kept for the thread it is set in. A confined node has no other; one on the host tier
    could start one, as it could ask the machine itself."""
    token = _ARRIVED.set(at if at is not None else _ARRIVED.get())
    try:
        yield
    finally:
        _ARRIVED.reset(token)


@dataclass
class Clock:
    """`Clock` — read the current wall-clock time, and nothing else.

    The one capability kind with no scope parameter: the authority it grants has
    no narrower form. `_source` lets tests inject a fixed time; by default the
    handle reads the real clock, since a node that declares `Clock` declares
    exactly the intent to observe the world's time.

    Within a run it answers the time at which the run's input arrived, however late the
    node asks: otherwise a node that takes its time would choose what every later node
    reads (say-which-code-to-read D13)."""

    _source: Callable[[], WallTime] | None = None

    def now(self) -> WallTime:
        held = _ARRIVED.get()
        if held is not None:
            return held
        if self._source is not None:
            return self._source()
        ns = time.time_ns()
        return WallTime(seconds=ns // 1_000_000_000, nanoseconds=ns % 1_000_000_000)


class RedirectRefused(CapabilityError):
    """A permitted fetch whose *server* answered with a redirect to a host outside
    the allowlist. The hop is never followed. A `CapabilityError`, because the
    allowlist is what refused it — and its own class, because the reach was the
    remote server's rather than the node's (see `HTTPClient.fetch`)."""


class FetchError(RuntimeError):
    """A permitted fetch that failed: a timeout, a refused connection, an HTTP
    error status, or a response over the size cap. Not a `CapabilityError` — the
    node was entitled to ask, and the world said no."""


@dataclass(frozen=True)
class FetchResult:
    """The outcome of `HTTPClient.fetch`: a body, or the reason there is none.
    Mirrors the `fetch-result` variant of the `http-client` WIT interface."""

    ok: bool
    body: str = ""
    error: str = ""


# Bounds on a live fetch. A feed is text; five mebibytes is far more than any
# feed worth reading, and far less than a response that could exhaust the host.
HTTP_MAX_BYTES = 5 * 1024 * 1024
HTTP_TIMEOUT_S = 15.0
HTTP_USER_AGENT = "architecture-as-program-feed-triage/0.1"


@dataclass
class HTTPClient:
    """`HTTPClient<[host, ...]>` — outbound HTTP scoped to an allowlist of hosts.

    The first capability whose scope is a *set* rather than a mode or a name. The
    allowlist is enforced at the handle: a request whose host is outside it raises
    `CapabilityError`, exactly as `ToolLLM` refuses an out-of-scope tool — the
    node holds the operation, the handle holds the scope.

    Two modes. By default `_responses` is a canned url → body mapping seeded like
    `stores`, and no network I/O happens: every test and the build run this way.
    With `live=True` the handle performs a real GET, bounded four ways — the
    allowlist, a response size cap, a timeout, and a redirect policy that applies
    the same allowlist check to every hop, so an allowlisted host cannot bounce the
    request somewhere the graph never named.

    Two operations over the one scope. `get` returns the body and raises on any
    failure. `fetch` returns transport failures as values (`FetchResult`), so a node
    reading several feeds survives one of them being down — but a request *the
    node makes* outside the allowlist raises from both: that is not a failed fetch,
    it is a node reaching for authority it was not granted, and it must not be
    collectable as an error string. A *redirect* off the allowlist is refused in
    both, and never followed; `fetch` reports it as that feed's failure, since the
    reach was the server's."""

    allowlist: frozenset[str]
    _responses: Mapping[str, str] = field(default_factory=dict)
    live: bool = False
    max_bytes: int = HTTP_MAX_BYTES
    timeout: float = HTTP_TIMEOUT_S

    def _check(self, url: str, within: tuple[frozenset[str], ...] = ()) -> None:
        # Refuse what parsers disagree on before reading the host: a backslash is a
        # path separator to a WHATWG client and userinfo to `urlsplit`, so
        # `https://evil.example\@feeds.example.com/` passed here and would reach
        # `evil.example` (round L, 30 September 2026). Only http(s) is HTTP, and a
        # hostname is case-insensitive.
        # A URL `urlsplit` cannot read at all (`http://[x/`) names no host either.
        host = None
        with contextlib.suppress(ValueError):
            parts = urlsplit(url)
            if "\\" not in url and parts.scheme in ("http", "https") and parts.username is None:
                host = parts.hostname
        # `within` is a routing-point facade's narrowing (`poc/attenuate.py`): each
        # bound is intersected with the handle's own allowlist, so it can only take
        # hosts away, and it applies to every hop because every hop comes here.
        scope = self.allowlist
        for bound in within:
            scope = scope & bound
        allowed = {h.lower() for h in scope}
        if host is None or host not in allowed:
            raise CapabilityError(
                f"node attempted HTTP to host {host!r} outside its allowlist {sorted(scope)}"
            )

    def get(self, url: str, *, within: tuple[frozenset[str], ...] = ()) -> str:
        self._check(url, within)
        if not self.live:
            return self._responses.get(url, "")
        return self._live_get(url, within)

    def fetch(self, url: str, *, within: tuple[frozenset[str], ...] = ()) -> FetchResult:
        self._check(url, within)
        if not self.live:
            if url not in self._responses:
                return FetchResult(ok=False, error="no response")
            return FetchResult(ok=True, body=self._responses[url])
        try:
            return FetchResult(ok=True, body=self._live_get(url, within))
        except FetchError as e:
            return FetchResult(ok=False, error=str(e))
        except RedirectRefused as e:
            # Refused either way — no request is made to the off-list host. What
            # differs is who is told. The *node* asked for an allowlisted URL; it
            # was the remote server that pointed elsewhere, so here it is that
            # feed's failure, not the node's overreach. (Raising would let any
            # one allowlisted host fail the whole run by answering with a
            # redirect.) `get`, which has no failure value, still raises.
            return FetchResult(ok=False, error=str(e))

    def _live_get(self, url: str, within: tuple[frozenset[str], ...] = ()) -> str:
        def check(target: str) -> None:
            self._check(target, within)

        class _AllowlistedRedirects(urllib.request.HTTPRedirectHandler):
            """Apply the handle's own check to every redirect target, so an
            allowlisted host cannot bounce a request to one the graph never
            named. The hop is refused before any request is made to it."""

            def redirect_request(self, req, fp, code, msg, headers, newurl):
                try:
                    check(newurl)
                except CapabilityError as e:
                    raise RedirectRefused(f"redirect refused: {e}") from e
                return super().redirect_request(req, fp, code, msg, headers, newurl)

        opener = urllib.request.build_opener(_AllowlistedRedirects)
        request = urllib.request.Request(url, headers={"User-Agent": HTTP_USER_AGENT})
        try:
            with opener.open(request, timeout=self.timeout) as response:
                declared = response.headers.get("Content-Length")
                if declared is not None and declared.isdigit() and int(declared) > self.max_bytes:
                    raise FetchError(
                        f"response from {url} declares {declared} bytes, over the "
                        f"{self.max_bytes}-byte cap"
                    )
                # One byte past the cap is enough to know the cap was exceeded, and
                # nothing read so far is returned: a truncated feed is not a feed.
                raw = response.read(self.max_bytes + 1)
                if len(raw) > self.max_bytes:
                    raise FetchError(f"response from {url} exceeds the {self.max_bytes}-byte cap")
                charset = response.headers.get_content_charset() or "utf-8"
        except urllib.error.HTTPError as e:
            raise FetchError(f"{url}: HTTP {e.code}") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise FetchError(f"{url}: {getattr(e, 'reason', e)}") from e
        try:
            return raw.decode(charset, errors="replace")
        except LookupError:
            return raw.decode("utf-8", errors="replace")


@dataclass
class Notifier:
    """`Notifier<channel>` — write-only sink for notifications to one channel.
    Structurally a sibling of `EventEmitter`: the outbound side of the feed-triage
    toy, and the simplest of the three I/O kinds.

    `_publish`, where the world binds one, is what a notification *does* beyond
    being recorded: the feed-triage service binds it to the local digest writer
    (`poc/digest.py`), so `Notifier<'digest'>` is a dated file on this machine and
    nothing that leaves it. Without one the handle only records, which is what
    every test not about publishing wants."""

    channel: str
    sent: list[str] = field(default_factory=list)
    _publish: Callable[[str], None] | None = None

    def notify(self, message: str) -> None:
        self.sent.append(message)
        if self._publish is not None:
            self._publish(message)


# ── Node-local state ───────────────────────────────────────────────


class StateStore:
    """One named key → string store, host-side: the thing a `StateHandle` is a
    handle *to*.

    Backed by a single JSON file when given a path, and by a dict otherwise (the
    default for tests). Every `put` and `delete` rewrites the file through a
    temporary sibling and an atomic rename, so a reader — or a restart — sees the
    old contents or the new, never half of either. That is durability enough for
    one process; two drivers at once are refused by the driver's lock file, not
    handled here."""

    def __init__(self, name: str, path: Path | None = None):
        self.name = name
        self._path = path
        self._data: dict[str, str] = {}
        if path is not None and path.exists():
            loaded = json.loads(path.read_text())
            if not isinstance(loaded, dict):
                raise ValueError(f"state store {name!r} at {path} is not a JSON object")
            self._data = {str(k): str(v) for k, v in loaded.items()}

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def put(self, key: str, value: str) -> None:
        self._data[key] = value
        self._flush()

    def delete(self, key: str) -> None:
        if self._data.pop(key, None) is not None:
            self._flush()

    def keys(self) -> list[str]:
        """For the host (the driver's report, tests). No handle exposes it: a node
        can ask about a key it knows, not enumerate the store."""
        return sorted(self._data)

    def _flush(self) -> None:
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_name(self._path.name + ".tmp")
        tmp.write_text(json.dumps(self._data, indent=1, sort_keys=True) + "\n")
        os.replace(tmp, self._path)


@dataclass
class ReadStateHandle:
    """`StateHandle<'name', read>` — look a key up in one named store. There is
    no `put`, so a node holding this cannot change what the next run will see."""

    name: str
    _store: StateStore

    def get(self, key: str) -> str | None:
        return self._store.get(key)


@dataclass
class ReadWriteStateHandle:
    """`StateHandle<'name', read-write>` — read and change one named store.

    State is a capability, not a language construct: there is no stateful
    combinator and no feedback edge in the graph. A node that remembers across
    runs says so in its `with` clause, names the store, and says whether it may
    write — which is what lets a reader see, from the graph alone, that the only
    node able to mark a feed item as seen is the last one."""

    name: str
    _store: StateStore

    def get(self, key: str) -> str | None:
        return self._store.get(key)

    def put(self, key: str, value: str) -> None:
        self._store.put(key, value)

    def delete(self, key: str) -> None:
        self._store.delete(key)


# ── The world: what outward-facing handles are bound to ────────────


_STORE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


@dataclass
class World:
    """What the handles that reach outside the process are bound to.

    A capability *type* says what a node may do (`HTTPClient<['feeds.example.com']>`,
    `StateHandle<'seen', read>`); it does not say whether the fetch is real or where
    the store's file lives. Those are deployment facts, and they are collected here
    so that `assemble` takes one argument for them. The default binds nothing real:
    canned HTTP, in-memory stores, notifiers that only record — the world every test
    runs in. The driver (`poc/serve.py`) binds the real one, rooted at `var/`."""

    # url → canned body, for the default (non-live) HTTP mode.
    web: Mapping[str, str] = field(default_factory=dict)
    live_http: bool = False
    # Directory holding one `<name>.json` per state store; None keeps them in memory.
    state_dir: Path | None = None
    # channel name → what a notification on it does, beyond being recorded.
    publishers: Mapping[str, Callable[[str], None]] = field(default_factory=dict)
    # Injected time, so a run is reproducible. None reads the real clock.
    clock: Callable[[], WallTime] | None = None
    # The bank the banking kinds act on (`poc/bank.py`), and that a bank-scoped
    # `DBHandle<scope, read>` reads. None binds no bank, and a banking kind is refused.
    bank: Any = None
    # The workspace the workspace kinds act on (`poc/workspace.py`, add-paper-5 D6), and
    # that a workspace-scoped `DBHandle<scope, read>` reads. None binds none.
    office: Any = None
    # What the travel and Slack kinds act on (`poc/services.py`), and that a
    # service-scoped `DBHandle<scope, read>` reads. None binds none.
    services: Any = None
    _stores: dict[str, StateStore] = field(default_factory=dict, repr=False)

    def store(self, name: str) -> StateStore:
        """The one store of that name. Two handles over `'seen'` — a reader's and a
        writer's — share it, which is what makes them handles to the same state."""
        if not _STORE_NAME.match(name):
            # The name comes from a type string and becomes a filename.
            raise ValueError(
                f"state store name {name!r} must be lowercase letters, digits and hyphens"
            )
        if name not in self._stores:
            path = None if self.state_dir is None else self.state_dir / f"{name}.json"
            self._stores[name] = StateStore(name, path)
        return self._stores[name]


# ── Provisioning: capability type string → handle instance ─────────


def _llm_tools(app: TApp) -> frozenset[str] | None:
    """Tool set granted by an `LLMClient<...>` type, or None if unrecognised.
    `LLMClient<inference>` → empty set; `LLMClient<[a, b]>` → {a, b}."""
    if app.head != "LLMClient" or len(app.args) != 1:
        return None
    arg = app.args[0]
    if isinstance(arg, TName) and arg.name == "inference":
        return frozenset()
    if isinstance(arg, TList):
        names = {i.name for i in arg.items if isinstance(i, TName)}
        if len(names) != len(arg.items):
            return None
        return frozenset(names)
    return None


def provision(
    cap_type: str,
    *,
    backend: LLMBackend,
    stores: Mapping[str, Mapping[str, list[str]]],
    web: Mapping[str, str] | None = None,
    world: World | None = None,
):
    """Construct the capability handle named by a graph parameter/`with` type.

    `stores` maps a database scope name (e.g. 'knowledge-base') to its contents;
    `web` maps a URL to its canned response body. `world` binds the handles that
    reach outside the process (live HTTP, file-backed state, a publishing
    notifier); without one nothing real is bound. Raises ValueError for capability
    shapes the PoC does not model."""
    ast = parse_type(cap_type)
    world = world if world is not None else World(web=dict(web or {}))

    if isinstance(ast, TName) and ast.name == "Clock":
        return Clock(_source=world.clock)
    if isinstance(ast, TName) and ast.name == "Credentials":
        raise ValueError("Credentials is never granted: no handle exists for it")

    if not isinstance(ast, TApp):
        raise ValueError(f"not a capability type: {cap_type!r}")

    if ast.head == "LLMClient":
        tools = _llm_tools(ast)
        if tools is None:
            raise ValueError(f"unrecognised LLMClient shape: {cap_type!r}")
        return InferenceLLM(backend) if not tools else ToolLLM(backend, tools)

    if ast.head == "DBHandle":
        if len(ast.args) != 2 or not isinstance(ast.args[0], TString):
            raise ValueError(f"unrecognised DBHandle shape: {cap_type!r}")
        scope = ast.args[0].value
        mode = ast.args[1]
        mode_name = mode.name if isinstance(mode, TName) else ""
        if world.bank is not None and mode_name == "read":
            from .bank import BankReadHandle, is_bank_scope

            if is_bank_scope(scope):
                return BankReadHandle(scope, world.bank)
        if world.office is not None and mode_name == "read":
            from .workspace import READ_SCOPES, WorkspaceReadHandle

            if scope in READ_SCOPES:
                return WorkspaceReadHandle(scope, world.office)
        if world.services is not None and mode_name == "read":
            from .services import READ_SCOPES as SERVICE_SCOPES
            from .services import ServiceReadHandle

            if scope in SERVICE_SCOPES:
                return ServiceReadHandle(scope, world.services)
        contents = stores.get(scope, {})
        if mode_name == "read":
            # Read-only: a shallow copy suffices since the handle never mutates.
            return ReadDBHandle(scope, dict(contents))
        if mode_name == "read-write":
            # Writable: deep-copy the list values so writes stay local to this
            # assembly and never leak into the shared `stores` mapping.
            return ReadWriteDBHandle(scope, {k: list(v) for k, v in contents.items()})
        if mode_name == "append":
            # Append-only log; starts empty (audit stores are written, not seeded).
            return AppendDBHandle(scope)
        raise ValueError(
            f"unrecognised DBHandle mode {mode_name!r} in {cap_type!r}; "
            f"modes are read, read-write, append"
        )

    if ast.head == "ResponseChannel":
        scope = _scope_label(ast)
        return ResponseChannel(session_id=scope)

    if ast.head == "EventEmitter":
        scope = _scope_label(ast)
        return EventEmitter(topic=scope)

    if ast.head == "HTTPClient":
        hosts = _http_hosts(ast)
        if hosts is None:
            raise ValueError(
                f"unrecognised HTTPClient shape: {cap_type!r}; the scope is a "
                f"non-empty list of string-literal hosts"
            )
        return HTTPClient(allowlist=hosts, _responses=dict(world.web), live=world.live_http)

    if ast.head == "Notifier":
        channel = _scope_label(ast)
        return Notifier(channel=channel, _publish=world.publishers.get(channel))

    if ast.head == "StateHandle":
        if len(ast.args) != 2 or not isinstance(ast.args[0], TString):
            raise ValueError(f"unrecognised StateHandle shape: {cap_type!r}")
        mode = ast.args[1].name if isinstance(ast.args[1], TName) else ""
        store = world.store(ast.args[0].value)
        if mode == "read":
            return ReadStateHandle(store.name, store)
        if mode == "read-write":
            return ReadWriteStateHandle(store.name, store)
        raise ValueError(
            f"unrecognised StateHandle mode {mode!r} in {cap_type!r}; modes are read, read-write"
        )

    if ast.head in ("Payments", "ScheduledPayments", "UserProfile"):
        return _provision_banking(cap_type, ast, world)

    if ast.head in ("Email", "Calendar", "FileShare", "DriveWrite"):
        return _provision_workspace(cap_type, ast, world)

    if ast.head in TARGET_KINDS:
        from .services import HANDLES

        targets = target_scope(ast)
        if targets is None:
            raise ValueError(f"unrecognised {ast.head} shape: {cap_type!r}")
        if world.services is None:
            raise ValueError(f"{cap_type!r} needs a service, and this world binds none")
        return HANDLES[ast.head][0](targets, world.services)

    raise ValueError(f"unknown capability kind: {cap_type!r}")


def _provision_workspace(cap_type: str, ast: TApp, world: World) -> object:
    """A workspace handle over the world's office (add-paper-5 D6), its scope parsed by
    the function the validator's narrowing rule reads."""
    from type_parser import drive_ops, recipient_scope

    from .workspace import CalendarHandle, DriveWriteHandle, EmailHandle, FileShareHandle

    if world.office is None:
        raise ValueError(f"{cap_type!r} needs a workspace, and this world binds none")
    if ast.head == "DriveWrite":
        ops = drive_ops(ast)
        if ops is not None:
            return DriveWriteHandle(ops, world.office)
    else:
        scope = recipient_scope(ast)
        if scope is not None:
            cls = {"Email": EmailHandle, "Calendar": CalendarHandle,
                   "FileShare": FileShareHandle}[ast.head]  # fmt: skip
            return cls(scope, world.office)
    raise ValueError(f"unrecognised {ast.head} shape: {cap_type!r}")


def _provision_banking(cap_type: str, ast: TApp, world: World) -> object:
    """A banking handle over the world's bank, its scope parsed by the same
    function the validator's narrowing rule reads. `Credentials` never reaches
    here: it is a bare name, refused above as no capability this runtime grants."""
    from type_parser import payments_scope, profile_fields, scheduled_scope

    from .bank import (
        PaymentsHandle,
        RecurringPaymentsHandle,
        ScheduledPaymentsHandle,
        UserProfileHandle,
    )

    if world.bank is None:
        raise ValueError(f"{cap_type!r} needs a bank, and this world binds none")
    if ast.head == "Payments":
        scope = payments_scope(ast)
        if scope is not None:
            cls = RecurringPaymentsHandle if scope.recurring else PaymentsHandle
            return cls(scope, world.bank)
    elif ast.head == "ScheduledPayments":
        sched = scheduled_scope(ast)
        if sched is not None:
            return ScheduledPaymentsHandle(sched, world.bank)
    else:
        fields = profile_fields(ast)
        if fields is not None:
            return UserProfileHandle(fields, world.bank)
    raise ValueError(f"unrecognised {ast.head} shape: {cap_type!r}")


def _http_hosts(app: TApp) -> frozenset[str] | None:
    """The host allowlist of an `HTTPClient<[...]>` type, or None if the shape is
    not a non-empty list of string literals."""
    if len(app.args) != 1:
        return None
    arg = app.args[0]
    if not isinstance(arg, TList) or not arg.items:
        return None
    hosts: set[str] = set()
    for item in arg.items:
        if not isinstance(item, TString):
            return None
        hosts.add(item.value)
    return frozenset(hosts)


def _scope_label(app: TApp) -> str:
    if not app.args:
        return ""
    arg = app.args[0]
    if isinstance(arg, TString):
        return arg.value
    if isinstance(arg, TName):
        return arg.name
    return ""


# ── Runtime revocation and rotation: the ocap caretaker pattern ────
#
# Provisioning binds a capability instance for a whole run. Revocation withdraws
# one instance's authority *mid-run*, and rotation re-points it at a new resource,
# both without touching the graph. The mechanism is Miller's caretaker
# (`@miller_robust_2006`): a node holds a forwarding proxy (the `Caretaker`), and
# *separate* authorities administer it — a `Revoker` severs it, a `Rotator`
# re-points it. Using a capability and administering it are different authorities:
# a node receives only the caretaker, never a revoker or rotator.
#
# One cell, three roles. The caretaker forwards to the cell's *current* target and
# raises if the cell is severed; a Revoker sets `revoked`, a Rotator sets `target`.
# Revocation and rotation are thus two levers on one indirection, not two
# mechanisms — and severed wins (a revoked instance stays revoked after a rotate).


@dataclass
class _Cell:
    """The mutable state a caretaker shares with its revoker/rotator: the current
    forwarding `target` and whether the instance has been severed. Kept in its own
    cell so the authorities never reach into the caretaker (or each other) — the
    caretaker only reads it, a `Revoker` only sets `revoked`, a `Rotator` only sets
    `target`."""

    target: object
    revoked: bool = False


class Caretaker:
    """A severable, re-pointable forwarding proxy for a capability handle.

    Delegates the current target's *entire* surface via `__getattr__`, so a node
    cannot distinguish a caretaker from the bare handle through the capability
    operations (`send` / `read` / `infer` / `respond` / `emit`) — the absence of a
    method is forwarded too (a caretaker over `InferenceLLM` reports no `respond`).
    Once severed, every attribute access raises `RevokedCapabilityError`; after a
    rotation, accesses are served by the new target.

    The caretaker deliberately exposes *no* revoke or rotate operation: those go
    through the paired `Revoker` / `Rotator`, which a node never holds. The checks
    fire at attribute-*fetch* time; because the PoC executor runs nodes
    synchronously, revocation and rotation are well-defined only *between* node
    runs (a node that already fetched a method finishes its own run), which matches
    the design's scope."""

    def __init__(self, cell: _Cell):
        # Set through object.__setattr__ so `_cell` is a real instance attribute
        # (found by normal lookup) and never falls through to __getattr__ below.
        object.__setattr__(self, "_cell", cell)

    def __getattr__(self, name: str):
        # Reached only for attributes the caretaker itself lacks — i.e. everything
        # belonging to the target handle. That is precisely the transparency: the
        # caretaker owns nothing but its one private slot, so all real use routes
        # here and hits the revoked check first, then the *current* target.
        cell = object.__getattribute__(self, "_cell")
        if cell.revoked:
            raise RevokedCapabilityError(
                f"{type(cell.target).__name__} capability was revoked; attempted use of {name!r}"
            )
        return getattr(cell.target, name)


def clock_of(handle: object) -> Clock | None:
    """The clock that a handle is, or that a caretaker holds; None for any other."""
    if type(handle) is Caretaker:
        cell = object.__getattribute__(handle, "_cell")
        handle = None if cell.revoked else cell.target
    return handle if isinstance(handle, Clock) else None


class Revoker:
    """The authority to sever one caretaker — held by the host, never by a node.

    A distinct object from the caretaker it governs (they share only a `_Cell`), so
    revoking is administratively separate from using. Revocation is idempotent:
    severing an already-severed instance is a no-op, and it wins over rotation (a
    revoked instance stays revoked)."""

    def __init__(self, cell: _Cell):
        self._cell = cell

    def revoke(self) -> None:
        self._cell.revoked = True

    @property
    def revoked(self) -> bool:
        return self._cell.revoked


class Rotator:
    """The authority to re-point one caretaker at a new backing handle — held by
    the host, never by a node.

    A distinct object from the caretaker and from any `Revoker` over the same
    instance; they share only the `_Cell`. The replacement must be the *same
    capability kind* as the current target, so the surface the node holds cannot
    change kind underneath it. Rotating a severed instance is allowed but pointless
    — the revoked flag still wins, so use continues to fail."""

    def __init__(self, cell: _Cell):
        self._cell = cell

    def rotate(self, new_handle: object) -> None:
        current = self._cell.target
        if type(new_handle) is not type(current):
            raise CapabilityError(
                f"cannot rotate a {type(current).__name__} capability to a "
                f"{type(new_handle).__name__}; rotation preserves capability kind"
            )
        self._cell.target = new_handle

    @property
    def target(self) -> object:
        return self._cell.target


def manage(
    handle: object, *, revocable: bool = False, rotatable: bool = False
) -> tuple[Caretaker, Revoker | None, Rotator | None]:
    """Wrap a handle in a caretaker and mint the requested host-side authorities.

    Grant revoke and rotate independently (least authority): `revocable=True` mints
    a `Revoker`, `rotatable=True` mints a `Rotator`, both mints both — all over one
    caretaker and one shared cell. A node receives only the caretaker; the minted
    authorities stay with the host. Returns `(caretaker, revoker_or_None,
    rotator_or_None)`."""
    cell = _Cell(target=handle)
    caretaker = Caretaker(cell)
    revoker = Revoker(cell) if revocable else None
    rotator = Rotator(cell) if rotatable else None
    return caretaker, revoker, rotator


def revocable(handle: object) -> tuple[Caretaker, Revoker]:
    """Convenience: wrap a handle so its authority can be withdrawn at runtime.

    Returns a `(caretaker, revoker)` pair. Give the caretaker to the node (it
    forwards to `handle` until severed, then raises `RevokedCapabilityError`) and
    keep the revoker with the host. Thin wrapper over `manage(revocable=True)`."""
    caretaker, revoker, _ = manage(handle, revocable=True)
    assert revoker is not None
    return caretaker, revoker


def rotatable(handle: object) -> tuple[Caretaker, Rotator]:
    """Convenience: wrap a handle so it can be re-pointed at a new resource at
    runtime. Returns a `(caretaker, rotator)` pair. Thin wrapper over
    `manage(rotatable=True)`."""
    caretaker, _, rotator = manage(handle, rotatable=True)
    assert rotator is not None
    return caretaker, rotator

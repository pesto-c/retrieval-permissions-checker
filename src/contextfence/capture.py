"""Capture the context a real pipeline hands to the model, through the framework's own tracing hooks.

    with LlamaIndexCapture() as capture:
        report = audit_pipeline(lambda who, q: my_engine_for(who).query(q), queries, authorize, capture)

Nothing in the pipeline changes. Framework imports happen on entry, so the base package needs neither.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from typing import Any, Self

from .core import Context, Principal, Query, Report, audit


class _Capture:
    def __init__(self) -> None:
        self._active = False
        self.clear()

    def clear(self) -> None:
        self.final_items: list[tuple[str, list[str]]] | None = None
        self.stages: list[tuple[str, list[str]]] = []
        self.model_input: list[str] = []

    def context(self) -> Context:
        if not self._active:
            raise RuntimeError("use the capture inside its `with` block")
        if self.final_items is None:
            raise RuntimeError("capture saw no context: did the pipeline reach answer generation or prompt building?")
        texts = [t for t, _ in self.final_items]
        return Context(texts, trace=[*self.stages, ("final", texts)], sources=[s for _, s in self.final_items])


class LlamaIndexCapture(_Capture):
    """Records the nodes passed to response synthesis (after retrieval and all post-processors).

    source_key=None takes each node's source document id; otherwise the named metadata field.
    """

    def __init__(self, source_key: str | None = None) -> None:
        super().__init__()
        self.source_key = source_key

    def _sources(self, node) -> list[str]:
        value = node.ref_doc_id if self.source_key is None else node.metadata.get(self.source_key)
        if isinstance(value, list | tuple):
            return [str(v) for v in value]
        return [str(value)] if value is not None else []

    def __enter__(self) -> Self:
        from llama_index.core.instrumentation import get_dispatcher
        from llama_index.core.instrumentation.event_handlers import BaseEventHandler
        from llama_index.core.instrumentation.events.retrieval import RetrievalEndEvent
        from llama_index.core.instrumentation.events.synthesis import GetResponseStartEvent
        from llama_index.core.instrumentation.span_handlers import BaseSpanHandler
        from llama_index.core.response_synthesizers.base import BaseSynthesizer
        from llama_index.core.schema import MetadataMode

        capture = self

        def texts(nodes):
            return [n.node.get_content(metadata_mode=MetadataMode.LLM) for n in nodes]

        class Spans(BaseSpanHandler[Any]):
            @classmethod
            def class_name(cls) -> str:
                return "ContextfenceSpans"

            def new_span(self, id_, bound_args, instance=None, parent_span_id=None, tags=None, **kwargs):
                nodes = bound_args.arguments.get("nodes")
                if isinstance(instance, BaseSynthesizer) and nodes is not None and capture.final_items is None:
                    capture.final_items = [(text, capture._sources(n.node)) for text, n in zip(texts(nodes), nodes)]

            def prepare_to_exit_span(self, id_, bound_args, instance=None, result=None, **kwargs):
                return None

            def prepare_to_drop_span(self, id_, bound_args, instance=None, err=None, **kwargs):
                return None

        class Events(BaseEventHandler):
            @classmethod
            def class_name(cls) -> str:
                return "ContextfenceEvents"

            def handle(self, event, **kwargs) -> None:
                if isinstance(event, RetrievalEndEvent) and not capture.stages:
                    capture.stages.append(("search", texts(event.nodes)))
                elif isinstance(event, GetResponseStartEvent):
                    capture.model_input.extend(event.text_chunks)

        self._dispatcher = get_dispatcher()
        self._spans, self._events = Spans(), Events()
        self._dispatcher.add_span_handler(self._spans)
        self._dispatcher.add_event_handler(self._events)
        self._active = True
        return self

    def __exit__(self, *exc) -> None:
        self._dispatcher.span_handlers.remove(self._spans)
        self._dispatcher.event_handlers.remove(self._events)
        self._active = False


class HaystackCapture(_Capture):
    """Records the documents given to a component, by default the last one in a run that takes `documents`
    (usually the prompt builder). Wraps, and keeps calling, whatever tracer was already enabled.

    source_key="source_id" suits split documents; None takes each document's own id.
    """

    def __init__(self, source_key: str | None = "source_id", component: str | None = None) -> None:
        super().__init__()
        self.source_key, self.component = source_key, component

    def _record(self, component: str, documents: list) -> None:
        items = []
        for d in documents:
            value = d.id if self.source_key is None else d.meta.get(self.source_key)
            items.append((d.content or "", [str(value)] if value is not None else []))
        self.stages.append((component, [t for t, _ in items]))
        if self.component in (None, component):
            self.final_items = items

    def __enter__(self) -> Self:
        from haystack import tracing

        capture = self
        previous = tracing.tracer.actual_tracer

        class TapSpan(tracing.Span):
            def __init__(self, inner, tags):
                self.inner, self.name = inner, (tags or {}).get("haystack.component.name")

            def set_tag(self, key, value):
                self.inner.set_tag(key, value)

            def set_content_tag(self, key, value):
                if key == "haystack.component.input" and isinstance(value, dict) and isinstance(value.get("documents"), list):
                    capture._record(self.name, value["documents"])
                self.inner.set_content_tag(key, value)  # the team's tracer decides whether to keep content

            def raw_span(self):
                return self.inner.raw_span()

            def get_correlation_data_for_logs(self):
                return self.inner.get_correlation_data_for_logs()

        class Tap(tracing.Tracer):
            @contextmanager
            def trace(self, operation_name, tags=None, parent_span=None):
                parent = parent_span.inner if isinstance(parent_span, TapSpan) else parent_span
                with previous.trace(operation_name, tags=tags, parent_span=parent) as inner:
                    yield TapSpan(inner, tags)

            def current_span(self):
                return previous.current_span()

        self._previous = previous
        tracing.enable_tracing(Tap())
        self._active = True
        return self

    def __exit__(self, *exc) -> None:
        from haystack import tracing

        tracing.enable_tracing(self._previous)
        self._active = False


class _Traced:
    disposable = False  # audit only reads

    def __init__(self, ask: Callable[[Principal, str], Any], capture: _Capture) -> None:
        self.ask, self.capture = ask, capture

    def context_for(self, who: Principal, query: str) -> Context:
        self.capture.clear()
        self.ask(who, query)
        return self.capture.context()


def audit_pipeline(
    ask: Callable[[Principal, str], Any],
    queries: list[Query],
    authorize: Callable[[Principal, str], bool | None],
    capture: _Capture,
    min_useful_rate: float = 0.5,
) -> Report:
    """Run `ask(principal, question)` for each query and audit the context the pipeline actually built."""
    return audit(_Traced(ask, capture), queries, authorize, min_useful_rate)

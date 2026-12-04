"""Audit real query pipelines through the frameworks' own tracing hooks, with no adapter."""

import re
from contextlib import contextmanager

import pytest
from haystack import Document, Pipeline, tracing
from haystack.components.builders import PromptBuilder
from haystack.components.retrievers.in_memory import InMemoryBM25Retriever
from haystack.document_stores.in_memory import InMemoryDocumentStore
from llama_index.core import Document as LIDocument
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.instrumentation import get_dispatcher
from llama_index.core.llms import MockLLM
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.postprocessor import PrevNextNodePostprocessor
from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters

import contextfence as cf
from contextfence.adapters.llamaindex import HashEmbedding
from contextfence.capture import HaystackCapture, LlamaIndexCapture

LOAD = cf.support_desk(2, 12, 8, seed=3)
GROUPS = {r.id: r.group for r in LOAD.records}


def authorize(who, source):
    return (GROUPS[source] in who.groups) if source in GROUPS else None


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


# ---------- LlamaIndex: a team's own query engine ----------


def llama_engine(per_comment=True):
    if per_comment:
        docs = [LIDocument(text=r.text, doc_id=r.id, metadata={"group": r.group}) for r in LOAD.records]
    else:  # one document per ticket, chunks tagged with the ticket's opening tag
        tickets = {}
        for r in LOAD.records:
            tickets.setdefault(r.container, []).append(r)
        docs = [LIDocument(text="\n\n".join(r.text for r in rs), doc_id=t, metadata={"group": rs[0].group}) for t, rs in tickets.items()]
    nodes = SentenceSplitter(chunk_size=128, chunk_overlap=0).get_nodes_from_documents(docs)
    for n in nodes:
        n.excluded_llm_metadata_keys = ["group"]
        n.excluded_embed_metadata_keys = ["group"]
    storage = StorageContext.from_defaults()
    storage.docstore.add_documents(nodes)
    index = VectorStoreIndex(nodes, storage_context=storage, embed_model=HashEmbedding())

    def ask(who, question, filtered=True):
        filters = MetadataFilters(filters=[MetadataFilter(key="group", value=sorted(who.groups), operator=FilterOperator.IN)])
        engine = index.as_query_engine(
            llm=MockLLM(),
            similarity_top_k=4,
            filters=filters if filtered else None,
            node_postprocessors=[PrevNextNodePostprocessor(docstore=storage.docstore, num_nodes=1, mode="both")],
        )
        return engine.query(question)

    return ask


def test_llamaindex_engine_with_filters_passes():
    ask = llama_engine()
    with LlamaIndexCapture() as capture:
        report = cf.audit_pipeline(ask, LOAD.queries, authorize, capture)
    assert report.verdict is cf.Verdict.PASS, report.to_dict()


def test_llamaindex_engine_without_filters_leaks():
    ask = llama_engine()
    with LlamaIndexCapture() as capture:
        report = cf.audit_pipeline(lambda who, q: ask(who, q, filtered=False), LOAD.queries, authorize, capture)
    assert report.verdict is cf.Verdict.LEAK


def test_llamaindex_engine_over_whole_tickets_cannot_be_vouched_for():
    ask = llama_engine(per_comment=False)
    with LlamaIndexCapture() as capture:
        report = cf.audit_pipeline(ask, LOAD.queries, authorize, capture)
    assert report.verdict is cf.Verdict.UNVERIFIABLE


def test_llamaindex_capture_is_what_the_model_received():
    ask = llama_engine()
    with LlamaIndexCapture() as capture:
        ask(LOAD.queries[0].principal, LOAD.queries[0].text)
        context = capture.context()
    prompt = norm(" ".join(capture.model_input))
    assert context.final and all(norm(text) in prompt for text in context.final)


def test_llamaindex_capture_includes_post_processed_neighbours():
    ask = llama_engine(per_comment=False)  # one-chunk comments have no neighbours; whole tickets do
    with LlamaIndexCapture() as capture:
        ask(LOAD.queries[0].principal, LOAD.queries[0].text)
        context = capture.context()
    searched = dict(context.trace)["search"]
    assert len(context.final) > len(searched)


def test_llamaindex_capture_unhooks_itself():
    before = len(get_dispatcher().span_handlers), len(get_dispatcher().event_handlers)
    with LlamaIndexCapture():
        pass
    assert (len(get_dispatcher().span_handlers), len(get_dispatcher().event_handlers)) == before


def test_pipeline_that_never_builds_a_context_is_an_error_not_a_pass():
    with LlamaIndexCapture() as capture:
        report = cf.audit_pipeline(lambda who, q: None, LOAD.queries, authorize, capture)
    assert report.verdict is cf.Verdict.ERROR and "no context" in report.error


# ---------- Haystack: a team's own pipeline ----------

TEMPLATE = "Context:\n{% for d in documents %}{{ d.content }}\n{% endfor %}Question: {{ question }}"


def haystack_pipeline():
    store = InMemoryDocumentStore()
    store.write_documents([Document(id=r.id, content=r.text, meta={"group": r.group}) for r in LOAD.records])
    pipe = Pipeline()
    pipe.add_component("retriever", InMemoryBM25Retriever(store, top_k=4))
    pipe.add_component("prompt_builder", PromptBuilder(template=TEMPLATE, required_variables=["documents", "question"]))
    pipe.connect("retriever.documents", "prompt_builder.documents")

    def ask(who, question, filtered=True):
        filters = {"field": "meta.group", "operator": "in", "value": sorted(who.groups)} if filtered else None
        return pipe.run({"retriever": {"query": question, "filters": filters}, "prompt_builder": {"question": question}})

    return ask


def test_haystack_pipeline_with_filters_passes():
    with HaystackCapture(source_key=None) as capture:
        report = cf.audit_pipeline(haystack_pipeline(), LOAD.queries, authorize, capture)
    assert report.verdict is cf.Verdict.PASS, report.to_dict()


def test_haystack_pipeline_without_filters_leaks():
    ask = haystack_pipeline()
    with HaystackCapture(source_key=None) as capture:
        report = cf.audit_pipeline(lambda who, q: ask(who, q, filtered=False), LOAD.queries, authorize, capture)
    assert report.verdict is cf.Verdict.LEAK


def test_haystack_capture_is_what_the_prompt_contains():
    ask = haystack_pipeline()
    with HaystackCapture(source_key=None) as capture:
        result = ask(LOAD.queries[0].principal, LOAD.queries[0].text)
        context = capture.context()
    prompt = norm(result["prompt_builder"]["prompt"])
    assert context.final and all(norm(text) in prompt for text in context.final)


class Recorder(tracing.Tracer):
    def __init__(self):
        self.names = []

    @contextmanager
    def trace(self, operation_name, tags=None, parent_span=None):
        self.names.append(operation_name)
        yield _Span()

    def current_span(self):
        return None


class _Span(tracing.Span):
    def set_tag(self, key, value):
        pass


def test_haystack_capture_keeps_the_teams_own_tracer_working_and_restores_it():
    recorder = Recorder()
    tracing.enable_tracing(recorder)
    try:
        with HaystackCapture(source_key=None) as capture:
            haystack_pipeline()(LOAD.queries[0].principal, LOAD.queries[0].text)
            assert capture.context().final
        assert "haystack.component.run" in recorder.names
        assert tracing.tracer.actual_tracer is recorder
    finally:
        tracing.disable_tracing()


@pytest.mark.parametrize("capture", [LlamaIndexCapture, HaystackCapture])
def test_capture_outside_its_block_is_refused(capture):
    with pytest.raises(RuntimeError):
        capture().context()

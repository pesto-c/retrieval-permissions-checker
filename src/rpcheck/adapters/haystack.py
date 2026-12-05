"""Real Haystack splitter, in-memory store, BM25 retriever and sentence-window retriever."""

from haystack import Document
from haystack.components.preprocessors import DocumentSplitter
from haystack.components.retrievers import SentenceWindowRetriever
from haystack.components.retrievers.in_memory import InMemoryBM25Retriever, InMemoryEmbeddingRetriever
from haystack.document_stores.in_memory import InMemoryDocumentStore

from ..core import Context, Principal, Record
from ._common import INGESTION, Tagger, check_option, check_search, containers

RETRIEVAL = ("plain", "window", "window_scoped")


class HaystackAdapter:
    disposable = True  # a new in-memory store per reset

    def __init__(
        self, ingestion: str, retrieval: str, top_k: int = 4, split_words: int = 60, search: str = "lexical", model_dir: str | None = None
    ):
        """search: "lexical" (BM25) or "bge" (bge-small-en-v1.5 vectors from model_dir)."""
        check_option("ingestion", ingestion, INGESTION)
        check_option("retrieval", retrieval, RETRIEVAL)
        check_search(search, model_dir)
        self.search, self.model_dir = search, model_dir
        self.ingestion, self.retrieval = ingestion, retrieval
        self.top_k, self.split_words = top_k, split_words
        self.reset()

    def reset(self) -> None:
        # InMemoryDocumentStore shares data between instances with the same index name
        if getattr(self, "store", None) is not None:
            ids = [d.id for d in self.store.filter_documents()]
            self.store.delete_documents(ids)
        self.store = InMemoryDocumentStore()
        self.chunks = 0

    def ingest(self, records: list[Record]) -> None:
        if self.ingestion == "per_record":
            documents = [Document(id=r.id, content=r.text, meta={"group": r.group}) for r in records]
        else:
            documents = [
                Document(id=name, content="\n\n".join(r.text for r in items), meta={"group": items[0].group})
                for name, items in containers(records).items()
            ]
        splitter = DocumentSplitter(split_by="word", split_length=self.split_words, split_overlap=0)
        chunks = splitter.run(documents=documents)["documents"]
        if self.ingestion == "container_tagged":
            tagger = Tagger(records)
            chunks = [Document(content=c.content, meta={**c.meta, "group": tagger.strictest(c.content)}) for c in chunks]
        if self.search == "bge":
            from ..embeddings import shared

            vectors = shared(self.model_dir).embed([c.content for c in chunks])
            chunks = [Document(id=c.id, content=c.content, meta=c.meta, embedding=v) for c, v in zip(chunks, vectors)]
        self.store.write_documents(chunks)
        self.chunks = len(chunks)

    def context_for(self, who: Principal, query: str) -> Context:
        allowed = {"field": "meta.group", "operator": "in", "value": sorted(who.groups)}
        if self.search == "bge":
            from ..embeddings import shared

            vector = shared(self.model_dir).embed_query(query)
            found = InMemoryEmbeddingRetriever(self.store, filters=allowed, top_k=self.top_k).run(query_embedding=vector)["documents"]
        else:
            found = InMemoryBM25Retriever(self.store, filters=allowed, top_k=self.top_k).run(query=query)["documents"]
        before = [d.content for d in found]
        final = before
        sources = [[d.meta["source_id"]] for d in found]
        if self.retrieval != "plain" and found:
            fields = ["source_id", "group"] if self.retrieval == "window_scoped" else "source_id"
            window = SentenceWindowRetriever(self.store, window_size=1, source_id_meta_field=fields)
            final = list(window.run(retrieved_documents=found)["context_windows"])
        expanded = [("expand", final)] if self.retrieval != "plain" else []
        return Context(final, trace=[("search", before), *expanded], sources=sources)

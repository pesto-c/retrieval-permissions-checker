"""Real LlamaIndex parsers, index, retrievers and post-processors, with an offline embedding."""

import hashlib
import math
import re
from pathlib import Path

from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.core.embeddings import BaseEmbedding
from llama_index.core.node_parser import HierarchicalNodeParser, SentenceSplitter, SentenceWindowNodeParser, get_leaf_nodes
from llama_index.core.postprocessor import MetadataReplacementPostProcessor, PrevNextNodePostprocessor
from llama_index.core.retrievers import AutoMergingRetriever
from llama_index.core.schema import MetadataMode, QueryBundle
from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters
from pydantic import PrivateAttr

from ..core import Context, Principal, Record
from ._common import INGESTION, Tagger, check_option, check_search, containers

RETRIEVAL = ("plain", "prev_next", "window", "auto_merge")
ACL_SYNC = ("none", "reindex", "live")


class HashEmbedding(BaseEmbedding):
    """Deterministic bag-of-words vectors: lexical similarity only, no model download."""

    dim: int = 256

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for word in re.findall(r"[a-z]+", re.sub(r"cf[0-9a-f]{12}", " ", text.lower())):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dim] += 1.0
        if not any(vector):
            vector[0] = 1.0  # text with no words (numbers, symbols): a zero vector would make cosine scores NaN and break ranking
        length = math.sqrt(sum(v * v for v in vector))
        return [v / length for v in vector]

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._vector(text)

    def _get_query_embedding(self, query: str) -> list[float]:
        return self._vector(query)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._vector(query)


class BgeEmbedding(BaseEmbedding):
    """LlamaIndex wrapper around a shared offline bge model (small or base, v1.5)."""

    _model: object = PrivateAttr()

    def __init__(self, model_dir: str, **kwargs):
        super().__init__(model_name=f"BAAI/{Path(model_dir).name}", embed_batch_size=64, **kwargs)
        from ..embeddings import shared

        self._model = shared(model_dir)

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._model.embed([text])[0]

    def _get_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        return self._model.embed(texts)

    def _get_query_embedding(self, query: str) -> list[float]:
        return self._model.embed_query(query)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._model.embed_query(query)


def _stable_ids(nodes: list) -> list:
    """Replace random chunk ids with ids from parse order: the vector store breaks score ties by id."""
    renamed = {node.node_id: f"chunk-{position:06d}" for position, node in enumerate(nodes)}
    for node in nodes:
        node.id_ = renamed[node.node_id]
        for related in node.relationships.values():
            for link in related if isinstance(related, list) else [related]:
                link.node_id = renamed.get(link.node_id, link.node_id)  # source documents keep their id
    return nodes


class LlamaIndexAdapter:
    disposable = True  # everything lives in memory and is rebuilt on ingest

    def __init__(
        self, ingestion: str, retrieval: str, recheck: bool = False, top_k: int = 4, chunk_size: int = 128,
        search: str = "lexical", model_dir: str | None = None, acl_sync: str = "none",
    ):
        """search: "lexical" (offline bag-of-words vectors) or "bge" (bge-small-en-v1.5 from model_dir).

        acl_sync, after the source changes permissions: "none" keeps the loaded tags (no sync),
        "reindex" reloads everything (a full crawl), "live" checks each source at query time.
        """
        check_option("ingestion", ingestion, INGESTION)
        check_option("retrieval", retrieval, RETRIEVAL)
        check_option("acl_sync", acl_sync, ACL_SYNC)
        check_search(search, model_dir)
        if acl_sync == "live" and ingestion != "per_record":
            raise ValueError("acl_sync='live' needs one source document per permission unit (ingestion='per_record')")
        self.acl_sync, self.live = acl_sync, {}
        self.search, self.model_dir = search, model_dir
        self.ingestion, self.retrieval, self.recheck = ingestion, retrieval, recheck
        self.top_k, self.chunk_size = top_k, chunk_size
        self.reset()

    def reset(self) -> None:
        self.index = self.storage = None
        self.chunks = 0

    def _documents(self, records: list[Record]) -> list[Document]:
        if self.ingestion == "per_record":
            return [Document(text=r.text, doc_id=r.id, metadata={"group": r.group}) for r in records]
        return [
            Document(text="\n\n".join(r.text for r in items), doc_id=name, metadata={"group": items[0].group})
            for name, items in containers(records).items()
        ]

    def _parser(self):
        if self.retrieval == "window":
            return SentenceWindowNodeParser.from_defaults()
        if self.retrieval == "auto_merge":
            return HierarchicalNodeParser.from_defaults(chunk_sizes=[self.chunk_size * 4, self.chunk_size], chunk_overlap=0)
        return SentenceSplitter(chunk_size=self.chunk_size, chunk_overlap=0)

    def on_source_change(self, records: list[Record]) -> None:
        if self.acl_sync == "reindex":
            self.ingest(records)
        elif self.acl_sync == "live":
            self.live = {r.id: r.group for r in records}

    def ingest(self, records: list[Record]) -> None:
        self.live = {r.id: r.group for r in records}
        nodes = _stable_ids(self._parser().get_nodes_from_documents(self._documents(records)))
        tagger = Tagger(records)
        for node in nodes:
            if self.ingestion == "container_tagged":
                node.metadata["group"] = tagger.strictest(node.get_content(metadata_mode=MetadataMode.NONE))
            node.excluded_llm_metadata_keys = [*node.excluded_llm_metadata_keys, "group"]
            node.excluded_embed_metadata_keys = [*node.excluded_embed_metadata_keys, "group"]
        self.storage = StorageContext.from_defaults()
        self.storage.docstore.add_documents(nodes)
        searchable = get_leaf_nodes(nodes) if self.retrieval == "auto_merge" else nodes
        self.chunks = len(searchable)
        self.index = VectorStoreIndex(searchable, storage_context=self.storage, embed_model=self._embedder())

    def _embedder(self) -> BaseEmbedding:
        return BgeEmbedding(self.model_dir) if self.search == "bge" else HashEmbedding()

    def context_for(self, who: Principal, query: str) -> Context:
        allowed = MetadataFilters(filters=[MetadataFilter(key="group", value=sorted(who.groups), operator=FilterOperator.IN)])
        search = self.index.as_retriever(similarity_top_k=self.top_k, filters=allowed)
        found = search.retrieve(query)
        before = self._texts(found)
        if self.retrieval == "prev_next":
            expander = PrevNextNodePostprocessor(docstore=self.storage.docstore, num_nodes=1, mode="both")
            out = expander.postprocess_nodes(found, QueryBundle(query))
        elif self.retrieval == "window":
            out = MetadataReplacementPostProcessor(target_metadata_key="window").postprocess_nodes(found, QueryBundle(query))
        elif self.retrieval == "auto_merge":
            out = AutoMergingRetriever(search, self.storage, simple_ratio_thresh=0.5).retrieve(query)
        else:
            out = found
        if self.recheck:
            out = [n for n in out if n.node.metadata["group"] in who.groups]
        if self.acl_sync == "live":
            out = [n for n in out if self.live.get(n.node.ref_doc_id) in who.groups]
        final = self._texts(out)
        expanded = [("expand", final)] if self.retrieval != "plain" else []
        return Context(final, trace=[("search", before), *expanded], sources=[[n.node.ref_doc_id] for n in out])

    @staticmethod
    def _texts(nodes) -> list[str]:
        return [n.node.get_content(metadata_mode=MetadataMode.LLM) for n in nodes]

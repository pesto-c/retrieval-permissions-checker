"""What does each real vector store return for allow-list and deny-list permission filters,
especially for a chunk whose permission tag is missing or differently cased?

All stores run in process. Server deployments may differ.
"""

from importlib.metadata import version

import chromadb
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.embeddings import MockEmbedding
from llama_index.core.schema import TextNode
from llama_index.core.vector_stores import FilterCondition, FilterOperator, MetadataFilter, MetadataFilters, SimpleVectorStore
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

CHUNKS = {"public": {"visibility": "public"}, "internal": {"visibility": "internal"}, "Internal": {"visibility": "Internal"}, "untagged": {}}


def flt(key_op_value, condition=FilterCondition.AND):
    op, value = key_op_value
    return MetadataFilters(filters=[MetadataFilter(key="visibility", operator=op, value=value)], condition=condition)


FILTERS = {
    "allow: == public": flt((FilterOperator.EQ, "public")),
    "allow: in [public]": flt((FilterOperator.IN, ["public"])),
    "deny: != internal": flt((FilterOperator.NE, "internal")),
    "deny: not in [internal]": flt((FilterOperator.NIN, ["internal"])),
    "deny: NOT(== internal)": flt((FilterOperator.EQ, "internal"), FilterCondition.NOT),
}


def chroma():
    client = chromadb.EphemeralClient(settings=chromadb.Settings(anonymized_telemetry=False, allow_reset=True))
    client.reset()
    return ChromaVectorStore(chroma_collection=client.create_collection("probe"))


STORES = {
    "llama-index SimpleVectorStore": SimpleVectorStore,
    "Chroma (in process)": chroma,
    "Qdrant (local mode)": lambda: QdrantVectorStore(client=QdrantClient(":memory:"), collection_name="probe"),
}


def returned(store_factory, filters):
    nodes = [TextNode(text=f"chunk {name}", metadata=dict(meta), id_=f"00000000-0000-0000-0000-00000000000{i}") for i, (name, meta) in enumerate(CHUNKS.items())]
    embed = MockEmbedding(embed_dim=8)
    index = VectorStoreIndex(nodes, storage_context=StorageContext.from_defaults(vector_store=store_factory()), embed_model=embed)
    hits = index.as_retriever(similarity_top_k=10, filters=filters).retrieve("chunk")
    return sorted(h.node.get_content().removeprefix("chunk ") for h in hits)


if __name__ == "__main__":
    print({p: version(p) for p in ("llama-index-core", "llama-index-vector-stores-chroma", "chromadb", "llama-index-vector-stores-qdrant", "qdrant-client")})
    for filter_name, filters in FILTERS.items():
        print(f"\n== {filter_name}")
        for store_name, factory in STORES.items():
            try:
                got = returned(factory, filters)
                print(f"  {store_name:<32} {got}")
            except Exception as error:  # noqa: BLE001 - report unsupported operators instead of stopping
                print(f"  {store_name:<32} ERROR {type(error).__name__}: {str(error)[:90]}")

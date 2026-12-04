"""How much do leak rates depend on how many tickets contain an internal note?"""

import statistics

import contextfence as cf
from contextfence.adapters.haystack import HaystackAdapter
from contextfence.adapters.llamaindex import LlamaIndexAdapter

SETUPS = {
    "llama-index tagged tickets + prev/next (top_k 5)": lambda: LlamaIndexAdapter("container_tagged", "prev_next", top_k=5),
    "llama-index tagged tickets + window (top_k 5)": lambda: LlamaIndexAdapter("container_tagged", "window", top_k=5),
    "haystack tagged tickets + window (top_k 3)": lambda: HaystackAdapter("container_tagged", "window", top_k=3),
}

if __name__ == "__main__":
    print("| setup | tickets with internal notes | share of CUSTOMER queries that leaked (mean of 3 seeds) |")
    print("|---|---|---|")
    for name, make in SETUPS.items():
        for share in (0.05, 0.2, 0.6):
            rates = []
            for seed in range(3):
                load = cf.support_desk(3, 40, 30, seed=seed, internal_rate=share)
                customers = sum(q.principal.name.startswith("customer") for q in load.queries)
                rates.append(cf.run(make(), load, seed=seed).leaking_queries / customers)  # agents may see everything
            print(f"| {name} | {share:.0%} | {statistics.mean(rates):.0%} |", flush=True)

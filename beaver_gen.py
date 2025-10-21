import os
import pickle
import random

OUTDIR = "/triples"
NUM_TRIPLES = 1000

os.makedirs(OUTDIR, exist_ok=True)

def gen_triples(n):
    triples = []
    for _ in range(n):
        a = random.randint(0,1)
        b = random.randint(0,1)
        c = a & b
        triples.append((a,b,c))
    return triples

if __name__ == "__main__":
    triples = gen_triples(NUM_TRIPLES)
    # разделим секреты между party0 и party1
    shares0 = []
    shares1 = []
    for (a,b,c) in triples:
        # для каждого значения создаём случайный шар для party0, а party1 = value - party0 (mod 2)
        a0 = random.randint(0,1)
        a1 = (a - a0) % 2
        b0 = random.randint(0,1)
        b1 = (b - b0) % 2
        c0 = random.randint(0,1)
        c1 = (c - c0) % 2
        shares0.append((a0,b0,c0))
        shares1.append((a1,b1,c1))
    with open(os.path.join(OUTDIR, "triples_party0.pkl"), "wb") as f:
        pickle.dump(shares0, f)
    with open(os.path.join(OUTDIR, "triples_party1.pkl"), "wb") as f:
        pickle.dump(shares1, f)
    print(f"Saved {NUM_TRIPLES} beaver triples shares to {OUTDIR}")

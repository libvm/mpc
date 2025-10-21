import os
import pickle
import time
import random
from threading import Thread
from flask import Flask, request, jsonify
import torch
import torch.distributed as dist
import subprocess

MASTER_ADDR = os.environ.get("MASTER_ADDR", "ttp")
MASTER_PORT = os.environ.get("MASTER_PORT", "29500")
RANK = int(os.environ.get("RANK", "0"))
WORLD_SIZE = int(os.environ.get("WORLD_SIZE", "3"))
TRIPLES_DIR = "/triples"
MOD = 2**61-1

app = Flask(__name__)

# функция генерации троек при старте
def ensure_triples():
    if not os.path.exists(os.path.join(TRIPLES_DIR, "triples_party0.pkl")):
        print("Triples not found — generating via beaver_gen.py")
        subprocess.run(["python", "beaver_gen.py"], check=True)

@app.route("/get_triples/<int:party_rank>", methods=["GET"])
def get_triples(party_rank):
    # возвращаем файл шаров соответствующей стороны
    fname = os.path.join(TRIPLES_DIR, f"triples_party{party_rank}.pkl")
    if not os.path.exists(fname):
        return jsonify({"error":"no triples"}), 404
    with open(fname, "rb") as f:
        data = pickle.load(f)
    return jsonify({"num_triples": len(data)})

def start_flask():
    app.run(host="0.0.0.0", port=8000)

def init_dist():
    os.environ['MASTER_ADDR'] = MASTER_ADDR
    os.environ['MASTER_PORT'] = MASTER_PORT
    dist.init_process_group(backend="gloo", rank=RANK, world_size=WORLD_SIZE)
    print("TTP: torch.distributed initialized")

def main_loop():
    ensure_triples()
    print("TTP ready. Waiting for parties to place their shares...")
    req0 = os.path.join(TRIPLES_DIR, "request_party0.pkl")
    req1 = os.path.join(TRIPLES_DIR, "request_party1.pkl")
    while True:
        if os.path.exists(req0) and os.path.exists(req1):
            print("TTP: found request files, processing...")
            with open(req0, "rb") as f:
                share0 = pickle.load(f)
            with open(req1, "rb") as f:
                share1 = pickle.load(f)
            a0 = int(share0["a_share"]) % MOD
            b0 = int(share0["b_share"]) % MOD
            a1 = int(share1["a_share"]) % MOD
            b1 = int(share1["b_share"]) % MOD

            # Восстанавливаем a и b в TTP
            a = (a0 + a1) % MOD
            b = (b0 + b1) % MOD
            d = (a - b) % MOD

            half = MOD // 2
            signed_d = d if d <= half else d - MOD
            sign = 1 if signed_d > 0 else 0
            print(f"TTP: a={a} b={b} d={signed_d} sign={sign}")

            s0 = random.randint(0,1)
            s1 = (sign - s0) % 2
            with open(os.path.join(TRIPLES_DIR, "result_party0.pkl"), "wb") as f:
                pickle.dump({"sign_share": s0}, f)
            with open(os.path.join(TRIPLES_DIR, "result_party1.pkl"), "wb") as f:
                pickle.dump({"sign_share": s1}, f)

            os.remove(req0)
            os.remove(req1)
            print("TTP: result written to triples/result_party{0,1}.pkl")
        time.sleep(0.5)


if __name__ == "__main__":
    print("Starting TTP...")
    Thread(target=start_flask, daemon=True).start()
    init_dist()
    main_loop()
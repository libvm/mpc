import os
import pickle
import sys
import time
import random
import torch
import torch.distributed as dist

MOD = 2**61 - 1
TRIPLES_DIR = "/triples"

def init_dist(rank, world_size):
    os.environ['MASTER_ADDR'] = os.environ.get('MASTER_ADDR', 'ttp')
    os.environ['MASTER_PORT'] = os.environ.get('MASTER_PORT', '29500')
    dist.init_process_group(backend="gloo", rank=rank, world_size=world_size)
    print(f"Party {rank}: torch.distributed initialized")

def send_tensor(tensor, dst):
    dist.send(tensor=tensor, dst=dst)
    print(f"Party {dist.get_rank()}: sent tensor to rank {dst}")

def recv_tensor(src):
    tensor = torch.zeros(1, dtype=torch.long)
    dist.recv(tensor=tensor, src=src)
    print(f"Party {dist.get_rank()}: received tensor from rank {src}")
    return tensor

def safe_remove(path):
    try:
        if os.path.exists(path):
            os.remove(path)
            print(f"Party {dist.get_rank()}: removed stale file {path}")
    except Exception as e:
        print(f"Party {dist.get_rank()}: warning removing {path}: {e}")

def main(rank, world_size):
    init_dist(rank, world_size)

    if rank == 1:
        a_plain = 42
        b_plain = None
    elif rank == 2:
        a_plain = None
        b_plain = 100
    else:
        raise ValueError("This script must be run as party rank 1 or 2")

    if rank == 1:
        # party0 создаёт доли для a
        a0 = random.randint(0, MOD - 1)
        a1 = (a_plain - a0) % MOD

        send_tensor(torch.tensor([a1], dtype=torch.long), dst=2)

        b0_tensor = recv_tensor(src=2)
        b0 = int(b0_tensor.item())

        a_share, b_share = a0, b0

    elif rank == 2:
        # party1 создаёт доли для b
        b1 = random.randint(0, MOD - 1)
        b0 = (b_plain - b1) % MOD

        a1_tensor = recv_tensor(src=1)
        a1 = int(a1_tensor.item())

        send_tensor(torch.tensor([b0], dtype=torch.long), dst=1)

        a_share, b_share = a1, b1

    print(f"Party {rank}: local shares -> a_share={a_share}, b_share={b_share}")
    req_fname = os.path.join(TRIPLES_DIR, f"request_party{rank-1}.pkl")
    res_fname = os.path.join(TRIPLES_DIR, f"result_party{rank-1}.pkl")

    # удаляем старые результаты
    safe_remove(res_fname)

    with open(req_fname, "wb") as f:
        pickle.dump({"a_share": a_share, "b_share": b_share}, f)
    print(f"Party {rank}: wrote request file {req_fname}")

    print(f"Party {rank}: waiting for result file {res_fname} ...")
    while not os.path.exists(res_fname):
        time.sleep(0.2)

    with open(res_fname, "rb") as f:
        data = pickle.load(f)

    s_share = int(data["sign_share"]) % 2
    print(f"Party {rank}: received sign_share={s_share}")

    print(f"Party {rank}: ended. Full result is not revealed")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python party.py <0|1>")
        sys.exit(1)
    party_id = int(sys.argv[1])
    rank = 1 + party_id
    WORLD_SIZE = int(os.environ.get("WORLD_SIZE", "3"))
    main(rank, WORLD_SIZE)

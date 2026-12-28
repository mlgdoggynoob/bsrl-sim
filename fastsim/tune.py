"""Find the fastest training settings on this PC, whatever its graphics card, and save them for python -m fastsim.train --auto 1.

    python -m fastsim.tune [--secs 12] [--quick 1]
Tries one setting at a time (CUDA graphs, CPU threads, battles, minibatch size, bf16, torch.compile; never a minibatch so large that an
update has under about 20 gradient steps, which learned much slower), keeps a change when decisions a second
go up by 3 % or more, and prints what a larger network would cost. Runs that do not fit in memory are skipped. Works on any
NVIDIA card PyTorch supports and on the CPU alone. Writes $SIM_WORK/fast/tuned.json."""
import argparse, json, math, os, shutil, time
import torch
from fastsim import train as T


def cpu():
    try: return open("/proc/cpuinfo").read()
    except OSError: return ""


def machine():
    c = torch.cuda.is_available(); g = torch.cuda.get_device_properties(0) if c else None
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30 if hasattr(os, "sysconf") else 0      # Windows has neither call
    return dict(card=g.name if c else "none (CPU)", vram=round(g.total_memory / 2 ** 30, 1) if c else 0, bf16=torch.cuda.is_bf16_supported() if c else "amx_bf16" in cpu(), cores=len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(), ram=round(ram, 1), torch=torch.__version__)


def big(envs, steps=24):
    """the largest minibatch that leaves about 20 gradient steps an update"""
    return 2 ** int(math.log2(envs * steps / 4))


def presets(m):
    """where the search starts and which steps it tries; more battles need more video memory (about 0.6 GB per 1,000 at 32 steps, twice that while updating)"""
    v, c = m["vram"], m["cores"]; top = 512 if v < 5 else 1024 if v < 9 else 2048 if v < 20 else 4096
    start = dict(threads=max(1, c - 2 if v and c > 4 else c), envs=min(512, top), mb=big(min(512, top)), amp=int(m["bf16"]), compile=0, graph=0)
    tries = dict(threads=sorted({max(1, c // 2), max(1, c - 2), c}), envs=[e for e in (128, 256, 512, 1024, 2048, 4096) if e <= top], mb=[1024, 2048, 4096, 8192, 16384], amp=[0, 1] if m["bf16"] else [0], compile=[0, 1] if v else [0], graph=[0, 1] if v else [0])
    return start, tries


def speed(s, secs, extra=()):
    """decisions a second with settings s (the first update, which warms everything up, is not counted); 0 when it does not fit"""
    argv = ["--run", "_tune", "--minutes", "1000", "--snap-min", "1e9", "--save-min", "1e9", "--secs", str(secs), *extra] + [x for k, v in s.items() for x in ("--" + k, str(v))]
    try: return T.train(T.args(argv), quiet=True)
    except (RuntimeError, MemoryError) as e:
        if "memory" not in str(e).lower() and not s["compile"]: raise      # torch.compile needs Triton, which Windows does not have
        return 0.0
    finally:
        if torch.cuda.is_available(): torch.cuda.empty_cache()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--secs", type=float, default=12); ap.add_argument("--quick", type=int, default=0, help="1: only the starting point"); a = ap.parse_args(); m = machine(); print(json.dumps(m))
    s, tries = presets(m); seen = {}; key = lambda s: tuple(sorted(s.items()))
    def go(s):
        if key(s) not in seen: seen[key(s)] = speed(s, a.secs); print("%8.0f decisions/s  %s" % (seen[key(s)], s), flush=True)
        return seen[key(s)]
    best = go(s)
    if not a.quick:
        for k in ("graph", "threads", "envs", "mb", "amp", "compile"):
            for v in tries[k]:
                if k == "mb" and v > big(s["envs"]) or k == "compile" and s["graph"]: continue
                n = {**s, k: v, **({"mb": big(v)} if k == "envs" else {})}; r = go(n)
                if r > best * 1.03: best, s = r, n
    cost = {d: round(speed(s, a.secs, ("--d", str(d)))) for d in (() if a.quick else (384, 512))}
    out = dict(machine=m, set=s, dps=round(best), bigger_net=cost, when=time.strftime("%Y-%m-%d %H:%M")); json.dump(out, open(T.work("tuned.json"), "w"), indent=1); shutil.rmtree(T.work("_tune"), ignore_errors=True)
    print("saved %s: %d decisions a second, %.0f million a day" % (T.work("tuned.json"), best, best * .0864)); return out


if __name__ == "__main__": main()

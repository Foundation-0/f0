"""Three isolated, single-threaded replicas with streaming equality checks."""
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
PYTHON = Path(sys.executable)
MODES = [["-I","-B"],["-I","-O","-B"],["-I","-B","-W","error"]]
JOBS = ("exp1_ieee_powerflow","exp2_kuramoto_hessian","exp3_orbital_lapack")
LIMIT = 300_000_000


def check(ok,why):
    if not ok:
        raise ValueError(why)


def audit():
    files = sorted(ROOT.rglob("*.py"))
    check(len(files)>=6, "missing sources")
    for p in files:
        tree = ast.parse(p.read_text())
        check(not any(isinstance(x,ast.Assert) for x in ast.walk(tree)), "bare assertion in "+p.name)
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in files+[ROOT/"DESIGN.md"]}


def self_test():
    sys.path.insert(0,str(ROOT))
    from common import Q, U, inertia, mp, np, require
    from exp3_orbital_lapack import reference, exact_cells
    require(not any(name in sys.modules for name in ("torch","cupy","tensorflow")), "unexpected import")
    require(1.0+U==1.0 and 1.0-U!=1.0, "rounding mode")
    require(inertia([[0,1,0],[1,0,0],[0,0,0]])==(1,1,1),"zero-diagonal block")
    # Congruences with a triangular unimodular matrix, all inertias known.
    rng = np.random.default_rng(812)
    for n in range(1,10):
        for _ in range(15):
            M = np.tril(rng.integers(-3,4,(n,n)),-1)+np.eye(n,dtype=int)
            diag = rng.integers(-1,2,n)
            B = M.T@np.diag(diag)@M
            p = rng.permutation(n)
            require(inertia(B[np.ix_(p,p)].tolist())==tuple(list(diag).count(k) for k in (-1,0,1)),
                    "known rational inertia")
    # Independent analytic isotropic centered disk probability.
    v,lo,hi = reference((Q(20),Q(20)),(Q(0),Q(0)),Q(1))
    require(abs(v+mp.expm1(-mp.one/40))<mp.mpf("1e-105") and lo<hi, "disk normalization")
    exact_cells()
    print("verified")


def hwm(pid):
    try:
        rows = Path(f"/proc/{pid}/status").read_text().splitlines()
    except (FileNotFoundError,ProcessLookupError):
        return 0
    return next((int(r.split()[1])*1024 for r in rows if r.startswith("VmHWM:")),0)


def invoke(flags,job,path):
    args = [str(PYTHON),*flags]
    if job=="test":
        args += [str(ROOT/"run_all.py"),"--self-test"]
    else:
        args += [str(ROOT/(job+".py"))]
    high = 0
    with path.open("wb") as stream:
        with subprocess.Popen(args,cwd=ROOT,stdout=stream) as proc:
            while proc.poll() is None:
                high = max(high,hwm(proc.pid)+hwm("self"))
                if high >= LIMIT-10_000_000:
                    proc.kill()
                    raise ValueError("memory guard")
                time.sleep(0.05)
            check(proc.returncode==0,f"{job} failed with {proc.returncode}")
    high = max(high,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024+hwm("self"))
    check(high<LIMIT,"memory ceiling")
    return high


def equal(a,b):
    with a.open("rb") as f,b.open("rb") as g:
        while True:
            x = f.read(65536)
            if x!=g.read(65536):
                return False
            if not x:
                return True


def main():
    check(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
    check(os.environ.get("CUDA_VISIBLE_DEVICES")=="" and os.environ.get("PYTHONDONTWRITEBYTECODE")=="1",
          "set CUDA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1")
    if sys.argv[1:]==["--self-test"]:
        self_test()
        return
    sources = audit()
    meta = dict(sources=sources,modes=MODES,unit_roundoff="1/9007199254740992",bare_asserts=0,
                software={k:importlib.metadata.version(k) for k in ("numpy","scipy","mpmath")},
                python=sys.version.split()[0],precision_dps=dict(powerflow=152,probability=112),
                comparison="byte for byte, entire numerical payload",replica_sha256={})
    peak = 0
    with tempfile.TemporaryDirectory(dir=ROOT) as name:
        tmp = Path(name)
        for job in ("test",*JOBS):
            dest = tmp/job
            hashes = []
            for i,flags in enumerate(MODES):
                src = tmp/"next"
                peak = max(peak,invoke(flags,job,src))
                with src.open("rb") as f:
                    hashes.append(hashlib.file_digest(f,"sha256").hexdigest())
                if i==0:
                    src.replace(dest)
                else:
                    check(equal(dest,src),f"mode mismatch {job} {flags}")
                print(job," ".join(flags),hashes[-1],flush=True)
            meta["replica_sha256"][job] = hashes
        check(sources==audit(),"sources changed while running")
        final = tmp/"results"
        with final.open("wb") as stream:
            stream.write(b'{"verification":'+json.dumps(meta,sort_keys=True).encode())
            for job in JOBS:
                stream.write(b',\n"'+job.encode()+b'":')
                with (tmp/job).open("rb") as f:
                    shutil.copyfileobj(f,stream)
            stream.write(b'}\n')
        final.replace(ROOT/"RESULTS.json")
    with (ROOT/"RESULTS.json").open("rb") as f:
        print("RESULTS.json",hashlib.file_digest(f,"sha256").hexdigest())
    print("conservative combined peak bytes",peak)


if __name__=="__main__":
    main()

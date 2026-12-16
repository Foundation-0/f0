"""Check VECTOR4_WILKINSON_CERT.json against the recorded results. Standard library only.

The results file is the output of run_all.py: three isolated replicas of each experiment,
compared byte for byte, concatenated after a metadata header. This script
  * splits the payload of each experiment back out and checks its SHA-256 against the
    three replica digests recorded in the header;
  * checks the header's source digests against the .py files and DESIGN.md beside it;
  * reads the headline counts from the payloads and rebuilds the certificate bytes;
  * compares those bytes with VECTOR4_WILKINSON_CERT.json.
It exits non-zero on the first inconsistency.

usage: python3 -I -B check_cert.py [--write] [--mutations]
"""
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE/"results"/"RESULTS.json"
CERT = HERE/"VECTOR4_WILKINSON_CERT.json"
JOBS = ("exp1_ieee_powerflow", "exp2_kuramoto_hessian", "exp3_orbital_lapack")


def require(test, message):
    if not test:
        raise ValueError(message)


def split(raw):
    """Return (header, {job: payload bytes}) from the run_all.py layout."""
    head = b'{"verification":'
    require(raw.startswith(head) and raw.endswith(b"}\n"), "results framing")
    marks = [raw.index(b',\n"'+job.encode()+b'":') for job in JOBS]
    require(marks == sorted(marks), "job order")
    header = json.loads(raw[len(head):marks[0]])
    payloads = {}
    for i, job in enumerate(JOBS):
        start = marks[i]+len(b',\n"'+job.encode()+b'":')
        stop = marks[i+1] if i+1 < len(JOBS) else len(raw)-2
        payloads[job] = raw[start:stop]
    return header, payloads


def sha(b):
    return hashlib.sha256(b).hexdigest()


def frac_bits(s):
    """Exponent k when a recorded dyadic offset equals 2^-k."""
    q = Fraction(s)
    require(q.numerator == 1 and q.denominator & (q.denominator-1) == 0, "dyadic offset")
    return q.denominator.bit_length()-1


def headline(header, data):
    e1, e2, e3 = (data[j] for j in JOBS)
    exp1 = {}
    for n in ("14", "30"):
        s = e1[n]["summaries"]
        req, every = s["requested"], s["all"]
        exp1["ieee"+n] = dict(
            local_max_load_factor=e1[n]["lambda_max"][:22],
            requested_states=req["n"],
            requested_critical_sign_errors=req["events"]["eig_or_lu"]["count"],
            all_states=every["n"],
            all_states_solver_errors=every["events"]["eig_or_lu"]["count"],
            requested_cholesky_lower_triangle_vs_mode=req["events"]["accidental_lower_vs_mode"]["count"],
            requested_symmetric_part_vs_mode=req["events"]["sym_vs_mode"]["count"],
            largest_wrong_sign_gap_eig=every["events"]["eig"]["max_sampled_gap"],
            largest_wrong_sign_gap_lu=every["events"]["lu"]["max_sampled_gap"],
            newton_wrong_sign=every["events"]["newton_wrong_sign"]["count"])
    exp2 = {}
    for route in ("trig", "cast"):
        s = e2["summaries"][route]["nonsingular"]
        exp2[route] = dict(
            indefinite=s["model_negative"], positive_definite=s["model_positive"],
            false_PD_dsyevd=s["evd"]["false_PD_indefinite"]["count"],
            false_PD_dpotrf=s["potrf"]["false_PD_indefinite"]["count"],
            false_PD_slogdet=s["det"]["false_PD_indefinite"]["count"],
            certified_positive=s["weyl_positive"], certified_nonpositive=s["weyl_nonpositive"],
            unresolved=s["weyl_unresolved"], cholesky_rejections_after_sufficient_shift=s["float_shift_rejections"],
            positive_control_wrong=sum(e2["summaries"][route]["null"][k]["wrong_PD"]["count"]
                                       for k in ("evd", "potrf", "det")),
            positive_control_calls=e2["summaries"][route]["null"]["n"])
    probes = e2["probes"]
    exp2["incorrect_decisive_certificates"] = sum(
        (r["weyl"] == "positive" and r["truth"] != 1) or (r["weyl"] == "nonpositive" and r["truth"] == 1)
        for r in probes)
    exp2["decisive_certificates"] = sum(r["weyl"] != "unresolved" for r in probes)
    exp2["largest_false_PD_offset_trig_dsyevd_log2"] = -frac_bits(
        e2["summaries"]["trig"]["nonsingular"]["evd"]["false_PD_indefinite"]["max_abs_delta"])
    u3, s3 = e3["unique3"], e3["summary3"]["3D"]["random"]
    sub, direct = e3["summary2"]["subtract"]["random"], e3["summary2"]["direct"]["random"]
    kappa = e3["cells"]["kappa_boundary"]
    require(kappa == 2**54, "kappa boundary")
    exp3 = dict(
        anisotropic_covariances=u3["n"], lost_PD_on_storage=u3["stored_nonPD"],
        dpotrf_rejected=u3["potrf"]["reject"], dsyevd_rejected=u3["evd"]["reject"], disagreed=u3["disagree"],
        dgesv_negative_squared_distances=s3["gesv"]["q_nonpositive"], dgesv_returned=s3["gesv"]["q_returned"],
        direct_over_10pct={m: [direct[m]["pc_over_10pct"], direct[m]["pc_returned"]] for m in ("potrf", "evd", "gesv")},
        subtracted_over_10pct={m: [sub[m]["pc_over_10pct"], sub[m]["pc_returned"]] for m in ("potrf", "evd", "gesv")},
        storage_kappa_boundary_log2=kappa.bit_length()-1,
        storage_angle_boundary_rad=e3["cells"]["angle_boundary_rad"][:36],
        retained_factor_max_relative_error=repr(e3["repair"]["max_rel"]),
        retained_factor_enclosure_max_relative_width=repr(e3["repair"]["max_enclosure_relative"]))
    verdicts = dict(
        ac_universal_cliff_falsified=all(exp1[k]["requested_critical_sign_errors"] == 0 for k in exp1),
        swing_sign_lost=all(exp2[r]["false_PD_dsyevd"] > 0 for r in ("trig", "cast")),
        abstaining_certificate_sound=exp2["incorrect_decisive_certificates"] == 0,
        sufficient_shift_still_rejected=exp2["cast"]["cholesky_rejections_after_sufficient_shift"] > 0,
        retained_factor_below_6854e_19=Fraction(exp3["retained_factor_max_relative_error"]) < Fraction(6854, 10**19))
    return dict(
        study="binary64 stability signs near singular Jacobians, Hessians and covariances",
        replica_sha256={j: header["replica_sha256"][j][0] for j in ("test", *JOBS)},
        modes=header["modes"], software=header["software"], python=header["python"],
        results_sha256=None, exp1=exp1, exp2=exp2, exp3=exp3, verdicts=verdicts)


def encode(cert):
    return (json.dumps(cert, sort_keys=True, indent=1, ensure_ascii=True)+"\n").encode()


def build(raw):
    header, payloads = split(raw)
    for job in JOBS:
        digests = header["replica_sha256"][job]
        require(len(set(digests)) == 1 and len(digests) == 3, "replica disagreement "+job)
        require(sha(payloads[job]) == digests[0], "payload digest "+job)
    for name, digest in header["sources"].items():
        require(sha((HERE/name).read_bytes()) == digest, "source digest "+name)
    cert = headline(header, {j: json.loads(p) for j, p in payloads.items()})
    return cert


def mutations(raw, cert_bytes):
    """Each broken input must be rejected."""
    rejected = 0
    i = raw.index(b'"exp2_kuramoto_hessian":')+40
    broken = raw[:i]+bytes([raw[i] ^ 1])+raw[i+1:]
    try:
        build(broken)
    except (ValueError, KeyError, json.JSONDecodeError):
        rejected += 1
    good = build(raw)
    good["results_sha256"] = sha(raw)
    altered = json.loads(cert_bytes)
    altered["exp2"]["trig"]["false_PD_dsyevd"] += 1
    rejected += int(encode(altered) != encode(good))
    altered = json.loads(cert_bytes)
    altered["exp1"]["ieee14"]["requested_critical_sign_errors"] = 1
    rejected += int(encode(altered) != encode(good))
    return rejected


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
    raw = RESULTS.read_bytes()
    cert = build(raw)
    cert["results_sha256"] = sha(raw)
    blob = encode(cert)
    if "--write" in sys.argv[1:]:
        CERT.write_bytes(blob)
    require(CERT.read_bytes() == blob, "certificate bytes differ")
    out = dict(cert_sha256=sha(blob), status="PASS")
    if "--mutations" in sys.argv[1:]:
        n = mutations(raw, blob)
        require(n == 3, "a broken input was accepted")
        out["mutations_rejected"] = "3/3"
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()

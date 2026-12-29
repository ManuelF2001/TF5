# Fault-Tolerant Distributed Systems — Lab 5, Database replication (Group 7)

```
TF5/
├── README.md
├── .gitignore       maelstrom, archives/, kit/store/ (raw runs), caches
├── env.sh           Java 17 + gnuplot on the PATH, MAELSTROM -> ./maelstrom
├── maelstrom ->     symlink to ~/TF/maelstrom (Maelstrom 0.2.4, from Lab 1) — not in git
├── kit/             common kit (ms.py, run.sh, timeline.py, summary.py, AGENTS.md, record.tex)
│                    + Lab 5 files (raftlog.py, db.py, active.py, txnsummary.py)
│                    + cert.py: our certification design (Part 3)
├── runs-log/runs.txt  one ./txnsummary.py line per run, in the order they were made
└── entrega/         what we submit: record.tex/.pdf, cert.py and the store/ runs cited
```

## Running

```bash
source ~/TF5/env.sh
cd kit
./run.sh txn-list-append active.py                 # Part 1
NONDET=0.1 ./run.sh txn-list-append active.py
./run.sh txn-list-append cert.py                   # Part 3 (full test)
./run.sh txn-list-append cert.py --nemesis partition --nemesis-interval 3
CERT=r ./run.sh txn-list-append cert.py            # weakened (a): keys read by r
CERT=w ./run.sh txn-list-append cert.py            # weakened (b): keys written (SI)
./txnsummary.py store/latest
./timeline.py store/latest --history --event certify
```

On another machine, set `MAELSTROM` to your Maelstrom 0.2.4 binary instead of
sourcing `env.sh`. The cited runs are in `entrega/store/txn-list-append/`; the
tools in `kit/` read them directly, e.g.
`kit/timeline.py entrega/store/txn-list-append/20261229T174007.090Z --history`.

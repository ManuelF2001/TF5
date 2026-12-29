#!/usr/bin/env python3

# Lab 5: certification (deferred update) of txn-list-append on the Raft log.
#
# Group design (Part 2):
#   entry  txn_id, delegate, base (raftlog.applied() when the delegate
#          executed), read_set, write_set, writes (new value of each key)
#   test   in log order, at every node: abort if a key of the test set was
#          written by an entry committed after base; else install writes
#   reply  txn_ok with the delegate's result, or error 30 (txn-conflict);
#          read-only transactions also go through the log
#
#   ./run.sh txn-list-append cert.py
#   CERT=r ./run.sh txn-list-append cert.py     weakened (a): keys read by r
#   CERT=w ./run.sh txn-list-append cert.py     weakened (b): keys written (SI)
#
# Reply to the client with type='txn_ok', txn=<result>; or with
# type='error', code=30 (txn-conflict) if the transaction does not commit.
# Both are definite: the transaction did / did not take place.

import logging
from os import environ
from ms import reply, run, trace
import raftlog
from db import DB

logging.getLogger().setLevel(logging.DEBUG)

CERT = environ.get('CERT') or 'rw'   # keys the test looks at: r, w or rw

db = DB()
last_write = {}                      # key -> index of the last committed entry that wrote it

def certify(index, entry):
    # Called at every node, for every committed entry, in log order.
    keys = set()
    if 'r' in CERT:
        keys |= set(entry.read_set)
    if 'w' in CERT:
        keys |= set(entry.write_set)
    conflicts = sorted([k, last_write[k]] for k in keys
                       if last_write.get(k, 0) > entry.base)
    decision = 'abort' if conflicts else 'commit'
    trace('certify', index=index, decision=decision, txn=entry.txn_id,
          delegate=entry.delegate, base=entry.base, checked=sorted(keys),
          conflicts=conflicts, write_set=entry.write_set)
    if decision == 'commit':
        db.install(entry.writes)
        for k in entry.write_set:
            last_write[k] = index
    return decision

def on_txn(msg):
    # Called at the node the client contacted (the delegate).
    outcome = db.execute(msg.body.txn)
    if outcome is None:
        reply(msg, type='error', code=14, text='aborted')
        return
    result, reads, writes = outcome
    entry = dict(txn_id=f'{msg.src}.{msg.body.msg_id}', delegate=raftlog.node_id,
                 base=raftlog.applied(), read_set=reads,
                 write_set=[k for k, v in writes], writes=writes)
    def done(decision):
        # Runs here when this node certifies the entry, with what certify
        # returned; decision is None if the entry never entered the log.
        if decision is None:
            reply(msg, type='error', code=11, text='no leader')
        elif decision == 'commit':
            reply(msg, type='txn_ok', txn=result)
        else:
            reply(msg, type='error', code=30, text='txn-conflict')
    raftlog.submit(entry, done)

def handle(msg):
    body = msg.body
    if body.type == 'init':
        raftlog.start(body.node_id, body.node_ids, certify)
        reply(msg, type='init_ok')
    elif raftlog.handle(msg):
        pass
    elif body.type == 'txn':
        on_txn(msg)
    else:
        logging.warning('unknown message type %s', body.type)

run(handle)

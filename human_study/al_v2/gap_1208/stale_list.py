"""List stale label-configs and the files that make them stale (read-only)."""
import sys, importlib.util, os, json
P = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
spec = importlib.util.spec_from_file_location('h33', P + '/scripts/8_audit/h33_capability_audit.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
reg = m.Registry(); out = []
for ck in reg.checks.values():
    for cfg in ck.configs:
        r = ck.result(cfg, reg)
        if r and r[0] == 'stale':
            st = ck.status.get(cfg, {}); out.append((ck.id, cfg, r[1], st.get('date'), (st.get('reconfirmed') or {}).get('date')))
for o in out: print(*o, sep=' | ')
print(len(out), 'stale')

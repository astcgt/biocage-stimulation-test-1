import os, sys, time
ST = '/raid/jupyter-alz.ee09/projects/memory_manager/staged'; NAS = '/mnt/jp/alz.ee09/biocage_simulation_test_oct2026/human_study/al_v2'
t0 = time.time(); tot = dict(sets=0, entries=0, real_same=0, link_ok=0, bad=0); newest = (0, '')
for s in sorted(os.listdir(ST)):
    tot['sets'] += 1; a = {}; b = {}
    for root, top in ((os.path.join(NAS, s), a), (os.path.join(ST, s), b)):
        for d, dn, fn in os.walk(root):
            for n in dn + fn:
                f = os.path.join(d, n); st = os.lstat(f); top[os.path.relpath(f, root)] = (st.st_mode, st.st_size, st.st_mtime_ns, f)
    bad = [k for k in a if k not in b] + [k for k in b if k not in a]
    for k in a:
        if k not in b: continue
        tot['entries'] += 1; ma, sa, ta, fa = a[k]; mb, sb, tb, fb = b[k]
        import stat
        if stat.S_ISLNK(mb) and not stat.S_ISLNK(ma):
            if os.readlink(fb) == fa: tot['link_ok'] += 1
            else: bad.append(k + ' link elsewhere')
        elif stat.S_ISDIR(ma) and stat.S_ISDIR(mb): tot['real_same'] += (ta == tb) or bad.append(k + ' dir time') is not None
        elif (ma, sa, ta) == (mb, sb, tb): tot['real_same'] += 1
        else: bad.append(k + ' differs')
        if not stat.S_ISDIR(ma) and ta > newest[0]: newest = (ta, s + '/' + k)
    tot['bad'] += len(bad)
    print(s, 'entries', len(a), 'bad', len(bad), bad[:4], flush=True)
print(tot, 'newest file', time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(newest[0] / 1e9)), newest[1], f'{time.time() - t0:.0f} s')
print('COMPARE DONE')

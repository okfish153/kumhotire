import json, statistics as st, collections, random
V = json.load(open("videos.json"))
by = collections.defaultdict(list)
for r in V:
    if r["d"] >= 300 and r["age"] >= 30: by[r["ch"]].append(r)
hits, norm, chs = [], [], {}
for ch, rs in by.items():
    if len(rs) < 20: continue
    med = st.median(r["v"] for r in rs); chs[ch] = (len(rs), med)
    for r in rs:
        r["ratio"] = r["v"]/med if med else 0; r["med"] = med
        r["cpv"] = r["c"]/r["v"]*1000 if r["v"] else 0; r["lpv"] = r["l"]/r["v"]*1000 if r["v"] else 0
        if r["ratio"] >= 3 and r["v"] >= 50000: hits.append(r)
        elif 0.5 <= r["ratio"] <= 1.5: norm.append(r)
random.seed(1)
print("channels", len(chs), "hits", len(hits), "norm", len(norm))
c = collections.Counter(r["ch"] for r in hits); print(c.most_common(50))
json.dump(dict(hits=hits, norm=norm, chs=chs), open("split.json","w"), ensure_ascii=False)
hs = sorted(hits, key=lambda r: -r["v"])
for r in hs[:40]: print(r["v"], round(r["ratio"],1), r["ch"][:10], r["t"][:80])
print("cpv hits", st.median(r["cpv"] for r in hits), "norm", st.median(r["cpv"] for r in norm))
print("lpv hits", st.median(r["lpv"] for r in hits), "norm", st.median(r["lpv"] for r in norm))

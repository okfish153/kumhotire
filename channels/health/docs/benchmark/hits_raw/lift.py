import json, collections, statistics as st
R = json.load(open("classified.json"))
H = [r for r in R if r["g"]=="h"]; N = [r for r in R if r["g"]=="n"]
def share(G, f): return sum(1 for r in G if f(r))/len(G)
print("H",len(H),"N",len(N))
print("\n[장치] 대박비율 보통비율 배수")
labs = sorted({l for r in R for l in r["labs"]})
out=[]
for l in labs:
    h, n = share(H, lambda r: l in r["labs"]), share(N, lambda r: l in r["labs"])
    out.append((h/n if n else 99, l, h, n))
for x in sorted(out, reverse=True): print(f"{x[1]:<8} {x[2]*100:5.1f}% {x[3]*100:5.1f}%  x{x[0]:.2f}")
print("\n[주제]")
for t in sorted({r["topic"] for r in R}):
    h, n = share(H, lambda r: r["topic"]==t), share(N, lambda r: r["topic"]==t)
    print(f"{t:<8} {h*100:5.1f}% {n*100:5.1f}%  x{(h/n if n else 0):.2f}")
print("\n[장치 개수]", st.mean(len(r["labs"]) for r in H), st.mean(len(r["labs"]) for r in N))
# combos
cH = collections.Counter(tuple(sorted(set(r["labs"])&{"상식뒤집기","경고금지","공포위급","전문가권위","실용방법","의외호기심","기관연구","공감위로","반감논쟁"})) for r in H)
cN = collections.Counter(tuple(sorted(set(r["labs"])&{"상식뒤집기","경고금지","공포위급","전문가권위","실용방법","의외호기심","기관연구","공감위로","반감논쟁"})) for r in N)
print("\n[조합 상위]")
for k, v in cH.most_common(15): print(v, round(v/len(H)*100,1), round(cN.get(k,0)/len(N)*100,1), k)
# exercise
print("\n[운동 대박]")
for r in sorted([r for r in H if r["topic"]=="운동"], key=lambda r:-r["v"])[:45]: print(r["v"], round(r["ratio"],1), r["ch"][:8], r["labs"], r["t"][:75])
# engagement
print("\n댓글/천회 대박", st.median(r["cpv"] for r in H), "보통", st.median(r["cpv"] for r in N))

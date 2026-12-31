"""CMU 모션 캡처(BVH) → 옆모습 걷기 한 주기 docs/motion_library/mocap/cmu/walk_cycle.json

출처: mocap.cs.cmu.edu 07_03(천천히 걷기), BVH 변환본 github.com/una-dinosauria/cmu-mocap (B. Hahne 변환).
길이는 다리 길이(엉덩~무릎~발목)로 나눈 비율, 각도는 도. 위상 0 = 그 다리의 뒤꿈치가 땅에 닿는 순간.
사용: python3 mocap_walk.py <07_03.bvh>
"""
import sys,json,numpy as np
def rot(ax,d):
    a=np.radians(d);c,s=np.cos(a),np.sin(a);o=np.zeros(len(d));i=np.ones(len(d))
    m={'X':[[i,o,o],[o,c,-s],[o,s,c]],'Y':[[c,o,s],[o,i,o],[-s,o,c]],'Z':[[c,-s,o],[s,c,o],[o,o,i]]}[ax]
    return np.array(m).transpose(2,0,1)
def load(path):
    L=open(path).read().split('\n');J=[];st=[];k=0;end=0
    for n,l in enumerate(L):
        p=l.split()
        if not p: continue
        if p[0] in('ROOT','JOINT'): J.append(dict(name=p[1],par=st[-1] if st else -1,off=None,ch=[]));new=len(J)-1
        elif p[0]=='End': J.append(dict(name=J[st[-1]]['name']+'_end',par=st[-1],off=None,ch=[]));new=len(J)-1
        elif p[0]=='{': st.append(new)
        elif p[0]=='}': st.pop()
        elif p[0]=='OFFSET': J[st[-1]]['off']=np.array(list(map(float,p[1:4])))
        elif p[0]=='CHANNELS': J[st[-1]]['ch']=p[2:]
        elif p[0]=='MOTION': break
    D=np.array([list(map(float,l.split())) for l in L[n+3:] if l.strip()])
    ft=float(L[n+2].split()[-1]);c=0;R={};P={}
    for i,j in enumerate(J):
        pos=np.tile(j['off'],(len(D),1));r=np.tile(np.eye(3),(len(D),1,1))
        for ch in j['ch']:
            if ch[1:]=='position': pos[:, 'XYZ'.index(ch[0])]+=D[:,c]
            else: r=r@rot(ch[0],D[:,c])
            c+=1
        if j['par']<0: P[i],R[i]=pos,r
        else: P[i]=P[j['par']]+np.einsum('nij,nj->ni',R[j['par']],pos);R[i]=R[j['par']]@r
    return {j['name']:P[i] for i,j in enumerate(J)},ft
N=120
def cyc(a,i,j,trend=False):
    """i~j 프레임을 N칸 주기로. trend=False면 끝과 처음의 어긋남을 고르게 나눠 이음매를 없앤다."""
    x=np.interp(np.linspace(i,j,N+1),np.arange(len(a)),a)
    if not trend: x=x-(x[-1]-x[0])*(np.linspace(0,1,N+1)-.5)
    F=np.fft.rfft(x[:N]);F[13:]=0
    return np.fft.irfft(F,N)
def main(path,out):
    P,ft=load(path);h=P['Hips'];d=h[-1]-h[0];d[1]=0;f=d/np.linalg.norm(d);side=np.cross([0,1,0],f)
    X=lambda k:P[k]@f;Y=lambda k:P[k][:,1]
    leg=np.linalg.norm(P['RightUpLeg'][0]-P['RightLeg'][0])+np.linalg.norm(P['RightLeg'][0]-P['RightFoot'][0])
    ev={}
    for s in('Right','Left'):
        r=X(s+'Foot')-X('Hips');ev[s]=[i for i in range(3,len(h)-3) if r[i]==r[max(0,i-30):i+31].max()]
    res={}
    def ang(a,b): # 위쪽 연직에서 앞으로 +
        return np.degrees(np.arctan2(X(b)-X(a),Y(b)-Y(a)))
    acc=[]
    for s,o in(('Right','Left'),('Left','Right')):
        i,j=ev[s][0],ev[s][1]
        hipx=(X('RightUpLeg')+X('LeftUpLeg'))/2;hipy=(Y('RightUpLeg')+Y('LeftUpLeg'))/2
        fx,fy=X(s+'ToeBase')-X(s+'Foot'),Y(s+'ToeBase')-Y(s+'Foot')
        acc.append(dict(stride=(hipx[j]-hipx[i])/leg,T=(j-i)*ft,
          ank_x=cyc(X(s+'Foot')-hipx,i,j)/leg,ank_y=cyc(Y(s+'Foot'),i,j)/leg,
          foot=-cyc(np.degrees(np.arctan2(fy,fx)),i,j),       # 발끝이 내려가면 +
          hip_y=cyc(hipy,i,j)/leg,
          hip_x=cyc(hipx-np.interp(np.arange(len(h)),[i,j],[hipx[i],hipx[j]]),i,j)/leg,
          pel_yaw=cyc((X(s+'UpLeg')-X(o+'UpLeg'))/2,i,j)/leg,  # 이쪽 엉덩관절이 앞으로 나온 양
          sho_yaw=cyc((X(s+'Arm')-X(o+'Arm'))/2,i,j)/leg,
          trunk=cyc(ang('Hips','Neck'),i,j),head=cyc(ang('Neck','Head_end'),i,j)))
    a,b=acc
    for k in a: res[k]=((np.array(a[k])+np.array(b[k]))/2)
    for k in('hip_y','hip_x','trunk','head'): res[k]=(res[k]+np.roll(res[k],N//2))/2   # 좌우 대칭
    for k in('pel_yaw','sho_yaw'): res[k]=(res[k]-np.roll(res[k],N//2))/2
    mid=res['foot'][int(.2*N):int(.3*N)].mean();res['foot']-=mid                       # 발바닥이 붙어 있을 때 = 0
    json.dump(dict(source='CMU mocap 07_03',n=N,**{k:np.round(v,5).tolist() for k,v in res.items()}),open(out,'w'))
    for k,v in res.items(): print(k,np.round(v,3) if np.ndim(v)==0 else np.round(v[::8],2))
if __name__=='__main__':
    import os
    main(sys.argv[1],os.path.join(os.path.dirname(os.path.abspath(__file__)),'docs/motion_library/mocap/cmu/walk_cycle.json'))

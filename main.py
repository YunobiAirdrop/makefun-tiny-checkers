import os,random,sys,json as j,urllib.request as q
R=range
U=os.getenv("MAKEFUN_ENV_URL")
N=[[(r+dr)*4+(f+df)//2 if 0<=f+df<8 and 0<=r+dr<8 else-1 for df,dr in((-1,1),(1,1),(-1,-1),(1,-1))]for r in R(8)for k in R(4)for f in[2*k+(r&1)]]
MP,KP=[tuple(map(int,s,[36]*32))for s in("699647746aa68dd8bhhbgnngqyyq0000","0330377339935cc55cc5399337730330")]
V,K=100,305
_g=random.Random(50412).getrandbits
Z=[list(map(_g,[64]*5))for _ in R(32)]
ZS=_g(64)
DT=((0,1),(2,3),R(4))
def _j(B,i,p,s,ph,cp,o):
 g=0
 for d in DT[2 if p%2==0 else s]:
  m=N[i][d];l=N[m][d]if m+1 else-1
  if l<0 or(w:=B[m])==0 or(w<3)!=s or B[l]:continue
  B[i],B[m],B[l]=0,0,p;g=1
  if l//4==7-7*s:o.append((ph+(l,),cp+(m,)))
  else:_j(B,l,p,s,ph+(l,),cp+(m,),o)
  B[i],B[m],B[l]=p,w,0
 if not g and ph[1:]:o.append((ph,cp))
def gen(B,s):
 mv,cp=[],[]
 for i,p in enumerate(B):
  if p and(p<3)!=s:
   _j(B,i,p,s,(i,),(),cp)
   for d in DT[2 if p%2==0 else s]:
    if(t:=N[i][d])+1 and not B[t]:mv.append(((i,t),()))
 return cp or mv
H=0;UN=[]
def do(B,mv,s):
 global H;ph,cp=mv;u,v=ph[0],ph[-1];p=B[u];tk=[B[c]for c in cp]
 for x in(u,)+cp:H^=Z[x][B[x]];B[x]=0
 pl=p+(p%2)*(v>27 or v<4);B[v]=pl;H^=Z[v][pl]^ZS;UN.append((mv,tk,p,pl))
def undo(B):
 global H;mv,tk,p,pl=UN.pop();ph,cp=mv;u,v=ph[0],ph[-1];H^=Z[v][pl]^ZS^Z[u][p];B[v]=0;B[u]=p
 for c,w in zip(cp,tk):B[c]=w;H^=Z[c][w]
def ev(B,s):
 mt=ps=0
 for i,p in enumerate(B):
  if p:
   sg,k=1-(p>2)*2,i if p<3 else i^31
   if p%2:mt+=sg*V;ps+=sg*MP[k]
   else:
    mt+=sg*K;ps+=sg*KP[k]
    for nb in N[i]:
     if nb+1 and not B[nb]:ps+=2*sg
 if(z:=B.count(0))>17:mt=mt*(z-4)//14
 return(mt+ps)*(1-2*s)
I=10**7;ND=0;TT={};KL=[[None]*2 for _ in R(96)];HI=[0]*1024
Ab=Exception
def _t(x=1):
 global ND;ND+=x
 if ND>=BG:raise Ab()
def order(B,ms,tm,y):
 k=KL[y];return sorted(ms,key=lambda m:-1<<30 if m==tm else-((1<<20)+(sum(V if B[c]&1 else K for c in m[1])<<4)-(V if B[m[0][0]]&1 else K))if m[1]else-1<<18 if m==k[0]else-1<<17 if m==k[1]else-HI[m[0][0]<<5|m[0][-1]])
def search(B,s,d,a,b,y,nc):
 _t();ms=gen(B,s)
 if nc>=40:return 0
 _t(d==0)
 if not ms:return y-10**6
 if d<=0 and not ms[0][1]:return ev(B,s)
 if(e:=d>0 and TT.get(H))and e[0]>=d and y:
  if e[1]==0:return e[2]
  if e[1]==1:a=max(a,e[2])
  elif e[2]<b:b=e[2]
  if a>=b:return e[2]
 bt,a0=-I,a
 for ix,m in enumerate(order(B,ms,e and e[3],y)):
  do(B,m,s);nx=0 if m[1]else nc+1
  def S(d,w,z):return-search(B,1-s,d,-z,-w,y+1,nx)
  if d<=0 or ix==0:v=S(max(d-1,-1),a,b)
  else:
   r=0 if m[1]else(d>2 and ix>1)+(d>4 and ix>3)+(d>7 and ix>7)
   v=S(d-1-r,a,a+1)
   if r and v>a:v=S(d-1,a,a+1)
   if v>a and v<b:v=S(d-1,a,b)
  undo(B)
  if v>bt:bt,bm,a=v,m,max(a,v)
  if a>=b:
   if d>0 and not m[1]:
    k=KL[y]
    if k[0]!=m:k[1],k[0]=k[0],m
    HI[m[0][0]<<5|m[0][-1]]+=d*d
   break
 if d>0:TT[H]=(d,2*(bt<=a0)or bt>=b,bt,bm)
 return bt
def choose(B,s,nc,bd):
 global ND,BG,H;BG,ms=bd,gen(B,s)
 if len(ms)<2:return ms and ms[0]or None
 if len(TT)>5e5:TT.clear()
 H=ZS*s
 for i in R(32):
  if B[i]:H^=Z[i][B[i]]
 ND,ch=0,ms[0]
 try:
  for d in R(1,65):
   search(B,s,d,-I,I,0,nc);e=TT.get(H);ch=e and e[3]or ch
   if ND>=BG:break
 except Ab:pass
 return ch
def budget(B,nc,op):
 z=B.count(0);b=(26000,24000,22000,30000)[(z>15)+(z>19)+(z>23)]
 if op:
  if op<=911:b//=2
  elif op>1087:b=b*6//5
 if nc>=16:b//=2
 return b
def post(pt,bd):
 try:
  with q.urlopen(U+pt,j.dumps(bd).encode())as rs:return j.load(rs)
 except:sys.exit(1)
def parse_pos(ps):
 b,sd,*nc=ps.split();return[("bBwW".find(ch)+1)for ch in b],1-(sd=="b"),int(nc[0])if nc else 0
def mname(m):return"".join("acegbdfh"[i%8]+str(i//4+1)for i in m[0])
def main():
 while 1:
  g=post("/game",{})
  if g["status"]=="done":sys.stderr.write("done\n");return
  TT.clear();HI[:]=[0]*1024
  for k in KL:k[:]=[None]*2
  while g["status"]=="your_move":
   B,s,nc=parse_pos(g["position"]);mv=choose(B,s,nc,budget(B,nc,g.get("opponent_rating")));G=g["game"]
   if mv is None:post("/resign",{"game":G});break
   nm=mname(mv);lg=g.get("legal_moves")or[nm]
   if nm not in lg:nm=lg[0]
   g=post("/move",{"game":G,"move":nm})
if __name__=="__main__":main()

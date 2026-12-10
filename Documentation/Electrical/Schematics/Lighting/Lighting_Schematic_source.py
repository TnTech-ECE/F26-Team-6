import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import sys
out=sys.argv[1]
fig,ax=plt.subplots(figsize=(21,11.5)); ax.set_xlim(-0.3,21.3); ax.set_ylim(-0.6,13.6); ax.axis('off'); ax.set_aspect('equal')
K='#111'; BL='#1f4e79'; LW=1.8
def L(*pts, **kw):
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]; ax.plot(xs,ys,color=kw.get('c',K),lw=kw.get('lw',LW),ls=kw.get('ls','-'),solid_capstyle='round')
def T(x,y,s,**kw):
    d=dict(fontsize=11,color=K,ha='center',va='center'); d.update(kw); ax.text(x,y,s,**d)
def dot(x,y): ax.add_patch(Circle((x,y),0.07,color=K,zorder=5))
def box(x0,y0,x1,y1,title,fs=11):
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=False,lw=LW,ec=K)); T((x0+x1)/2,(y0+y1)/2,title,fontsize=fs)
def gnd(x,y):  # y = top of symbol
    L((x,y),(x,y-0.25)); 
    for i,w in enumerate([0.28,0.18,0.08]): L((x-w,y-0.25-0.09*i),(x+w,y-0.25-0.09*i))
def fuse_h(x0,x1,y,lab,above=True):
    m=(x0+x1)/2; L((x0,y),(m-0.4,y)); ax.add_patch(Rectangle((m-0.4,y-0.13),0.8,0.26,fill=False,lw=LW,ec=K)); L((m-0.4,y),(m+0.4,y)); L((m+0.4,y),(x1,y))
    T(m,y+(0.42 if above else -0.42),lab,fontsize=10)
def res_h(x0,x1,y,lab):
    m=(x0+x1)/2; n=6; w=0.9; L((x0,y),(m-w/2,y))
    pts=[(m-w/2+i*w/n, y+(0.15 if i%2 else -0.15) if 0<i<n else y) for i in range(n+1)]
    L(*pts); L((m+w/2,y),(x1,y)); T(m,y+0.38,lab,fontsize=10)
def res_v(x,y0,y1,lab):
    m=(y0+y1)/2; n=6; h=0.7; L((x,y0),(x,m+h/2))
    pts=[(x+(0.15 if i%2 else -0.15) if 0<i<n else x, m+h/2-i*h/n) for i in range(n+1)]
    L(*pts); L((x,m-h/2),(x,y1)); T(x+0.25,m,lab,fontsize=10,ha='left')
def net(x,y,s,side='right'):
    dot(x,y); T(x+(0.12 if side=='right' else -0.12),y,s,color=BL,fontsize=11,ha='left' if side=='right' else 'right',fontweight='bold')


ax.set_xlim(-0.3,21.3); ax.set_ylim(1.6,13.6)
T(0,13.3,'Controlled Lighting Subsystem — complete schematic (sheet 1 of 1).  All voltages DC.  Samuel Oke, Team 6, Rev C, Dec 3 2026',ha='left',fontsize=13,fontweight='bold')
Y=10.7
box(0,9.9,2.0,11.9,'',10); T(0.55,10.9,'J1\n12 V\nfeed',fontsize=10)
T(1.9,11.3,'1  +12 V',ha='right',fontsize=10); T(1.9,10.3,'2  0 V',ha='right',fontsize=10)
L((2.0,11.3),(2.2,11.3),(2.2,Y)); L((2.0,10.3),(2.5,10.3),(2.5,10.2)); gnd(2.5,10.2)
L((2.2,Y),(2.6,Y)); T(3.4,Y-0.4,'18 AWG feed',fontsize=9,color='#555')
fuse_h(2.6,4.4,Y,'F1  3 A')
B=(5.6,Y); L((4.4,Y),B); dot(*B)
U1y=12.1; U2y=9.2
L(B,(5.6,U1y)); fuse_h(5.6,7.6,U1y,'F2  2 A'); L((7.6,U1y),(8.0,U1y))
L(B,(5.6,U2y)); fuse_h(5.6,7.6,U2y,'F3  2 A',above=False); L((7.6,U2y),(8.0,U2y))
def drv(name,yv,cmd,led):
    box(8.0,yv-1.0,11.4,yv+0.9,'',10)
    T(9.7,yv+0.6,f'{name}  Adafruit 5648 MOSFET board',fontsize=9,fontweight='bold')
    T(8.1,yv,'V+',ha='left',fontsize=9)
    T(9.75,yv-0.25,'onboard: AO3406 MOSFET,\n10 kΩ gate pull-down,\nflyback diode, IN LED (SJ2)',fontsize=8,color='#444')
    T(8.6,yv-0.82,'IN',fontsize=9); L((8.6,yv-1.0),(8.6,yv-1.3)); net(8.6,yv-1.3,cmd,'left')
    T(10.4,yv-0.82,'GND',fontsize=9); L((10.4,yv-1.0),(10.4,yv-1.15)); gnd(10.4,yv-1.15)
    T(11.3,yv+0.25,'+',ha='right',fontsize=10); T(11.3,yv-0.55,'− (Out)',ha='right',fontsize=9)
    L((11.4,yv+0.25),(12.8,yv+0.25)); L((11.4,yv-0.55),(12.8,yv-0.55)); T(12.1,yv+0.5,'20 AWG pair',fontsize=9,color='#555')
    box(12.8,yv-1.0,15.1,yv+0.9,'',9)
    T(12.9,yv+0.25,'+',ha='left',fontsize=10); T(12.9,yv-0.55,'−',ha='left',fontsize=10)
    T(14.1,yv-0.1,f'{led}  Adafruit 4612\n1 m COB strip\n12 V, 10 W, 0.83 A',fontsize=9)
drv('U1',U1y,'CMD_A','L1'); drv('U2',U2y,'CMD_B','L2')
# J2 from Jetson
box(0,2.2,2.4,6.4,'',9); T(0.55,4.3,'J2\nfrom\nJetson\ncarrier\n3.3 V\nlogic',fontsize=9)
for lab,y,nl in [('2  CMD_A',5.6,'CMD_A  (to U1 IN)'),('3  CMD_B',4.4,'CMD_B  (to U2 IN)')]:
    T(2.3,y,lab,ha='right',fontsize=9); L((2.4,y),(4.4,y)); net(4.4,y,nl)
T(2.3,3.0,'1  0 V',ha='right',fontsize=9); L((2.4,3.0),(3.0,3.0),(3.0,2.9)); gnd(3.0,2.9)
T(2.9,6.15,'24 AWG logic, three wires',ha='left',fontsize=9,color='#555')
T(0,1.85,'J2 numbering is the local harness, not Jetson header pins; header pins are chosen from the carrier datasheet (pins that rest low or as inputs at boot).',ha='left',fontsize=9,color='#555')
ax.add_patch(Rectangle((15.9,2.2),5.2,10.4,fill=False,lw=1,ec='#888'))
T(16.05,12.35,'NOTES',ha='left',fontsize=11,fontweight='bold')
notes=['1. Every ground symbol is common 0 V,','    tied to J1.2 and the Jetson GND.','2. Net labels with the same name','    are one connection.','3. Wire: 18 AWG feed, 20 AWG LED','    pairs, 24 AWG logic.','4. Strip − returns only through its','    driver; never to supply return.','5. Each driver input has a 10 kΩ','    pull-down on the board, so a','    floating or unpowered Jetson pin','    reads low and the strip stays off.','6. Load: 2 × 0.83 A = 1.67 A on F1 (3 A).','7. If the carrier uses auto-direction','    level shifters (e.g. TXB0108), cut','    SJ2 on each driver and, if needed,','    add a 3.3 V logic buffer between','    J2 and the IN pins.','8. Board terminal names follow the','    silkscreen.']
for i,n in enumerate(notes): T(16.05,11.95-i*0.45,n,ha='left',fontsize=9)
fig.savefig(out,dpi=150,bbox_inches='tight',facecolor='white')

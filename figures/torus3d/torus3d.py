import json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W = H = 4
ROLE_LC = {(0, 0): 0, (1, 0): 2, (0, 1): 4, (1, 1): 6}       # (folded in u?, folded in v?) -> LC
ROLE_NAME = {0: "LC0  (u 0-1, v 0-1)", 2: "LC2  (u 2-3: row comes back)",
             4: "LC4  (v 2-3: column comes back)", 6: "LC6  (both come back)"}
LCC = {0: "#2b6cb0", 2: "#2f855a", 4: "#b7791f", 6: "#805ad5"}
EDGE = {"local": "#777777", "fold": "#3182ce", "wrap": "#e53e3e"}
TILE, ZS = 3.0, 1.0

def place(u, v):
    fu, fv = u >= W // 2, v >= H // 2
    px, py = (W - 1 - u if fu else u), (H - 1 - v if fv else v)
    return px, py, ROLE_LC[(fu, fv)]

def xyz(u, v):
    px, py, lc = place(u, v)
    return [px * TILE, py * TILE, lc * ZS]

nodes = [{"u": u, "v": v, "lc": place(u, v)[2], "tile": place(u, v)[:2], "p": xyz(u, v)} for u in range(W) for v in range(H)]
edges = []
for u in range(W):
    for v in range(H):
        for (du, dv, axis) in ((1, 0, "u"), (0, 1, "v")):
            nu, nv = (u + du) % W, (v + dv) % H
            a, b = place(u, v), place(nu, nv)
            wrap = (u + du >= W) or (v + dv >= H)
            kind = "wrap" if wrap else ("fold" if a[:2] == b[:2] else "local")
            pa, pb = xyz(u, v), xyz(nu, nv)
            pts = [pa, pb]
            if a[:2] == b[:2]:       # same tile, different layer: draw as an arc bulging sideways
                bul = (-1.0 if a[0] == 0 else 1.0) if axis == "u" else 0
                bvl = (-1.0 if a[1] == 0 else 1.0) if axis == "v" else 0
                pts = []
                for k in range(21):
                    t = k / 20; s = math.sin(math.pi * t)
                    pts.append([pa[0] + bul * 1.1 * s, pa[1] + bvl * 1.1 * s, pa[2] + (pb[2] - pa[2]) * t])
            edges.append({"a": [u, v], "b": [nu, nv], "kind": kind, "axis": axis, "pts": pts})

# ------------------------------------------------ static PNG (two views + logical torus)
fig = plt.figure(figsize=(18, 7.5))
for k, (el, az) in enumerate(((22, -58), (12, 32))):
    ax = fig.add_subplot(1, 3, k + 1, projection="3d")
    for tx in range(2):
        for ty in range(2):
            x0, y0 = tx * TILE - 1.3, ty * TILE - 1.3
            for z in range(8):
                xs = [x0, x0 + 2.6, x0 + 2.6, x0, x0]; ys = [y0, y0, y0 + 2.6, y0 + 2.6, y0]
                used = z in LCC
                ax.plot(xs, ys, [z * ZS] * 5, color=LCC.get(z, "#cccccc"), lw=1.0 if used else .5,
                        alpha=.8 if used else .35)
            for cx, cy in ((x0, y0), (x0 + 2.6, y0), (x0, y0 + 2.6), (x0 + 2.6, y0 + 2.6)):
                ax.plot([cx, cx], [cy, cy], [0, 7 * ZS], color="#bbb", lw=.6)
            ax.text(x0 + 1.3, y0 - .4, -0.9, f"tile ({tx},{ty})", fontsize=8, color="#555", ha="center")
    for e in edges:
        p = e["pts"]
        ax.plot([q[0] for q in p], [q[1] for q in p], [q[2] for q in p], color=EDGE[e["kind"]],
                lw=2.4 if e["kind"] != "local" else 1.6)
    for n in nodes:
        ax.scatter(*n["p"], s=170, color=LCC[n["lc"]], edgecolor="black", depthshade=False, zorder=10)
        ax.text(n["p"][0] + .25, n["p"][1] + .25, n["p"][2] + .25, f"{n['u']},{n['v']}", fontsize=8, weight="bold")
    for z in range(8):
        ax.text(4.6, 4.6, z * ZS, f"LC{z}" + ("" if z in LCC else " (free)"), fontsize=7.5,
                color=LCC.get(z, "#aaa"))
    ax.view_init(elev=el, azim=az); ax.set_box_aspect((1, 1, 1.25)); ax.set_axis_off()
    ax.set_title(f"view {k+1}: 2 × 2 tiles, layers = LCs", fontsize=11)
# logical torus panel
ax = fig.add_subplot(1, 3, 3)
for e in edges:
    (u, v), (nu, nv) = e["a"], e["b"]
    c = EDGE[e["kind"]]
    if e["kind"] == "wrap":
        for (x, y, dx, dy) in ((u, v, .5 if e["axis"] == "u" else 0, .5 if e["axis"] == "v" else 0),
                               (nu, nv, -.5 if e["axis"] == "u" else 0, -.5 if e["axis"] == "v" else 0)):
            ax.plot([x, x + dx], [y, y + dy], color=c, lw=2.4, ls=(0, (3, 1.5)))
        lab = f"to {nu},{nv}" if e["axis"] == "u" else f"to {nu},{nv}"
        ax.text(u + (.62 if e["axis"] == "u" else 0), v + (.62 if e["axis"] == "v" else 0), f"→{nu},{nv}",
                fontsize=7, color=c, ha="center", va="center")
        ax.text(nu - (.62 if e["axis"] == "u" else 0), nv - (.62 if e["axis"] == "v" else 0), f"→{u},{v}",
                fontsize=7, color=c, ha="center", va="center")
    else:
        ax.plot([u, nu], [v, nv], color=c, lw=2.4 if e["kind"] == "fold" else 1.6)
for n in nodes:
    ax.scatter(n["u"], n["v"], s=650, color=LCC[n["lc"]], edgecolor="black", zorder=5)
    ax.text(n["u"], n["v"], f"{n['u']},{n['v']}", ha="center", va="center", color="white", fontsize=9, weight="bold", zorder=6)
    ax.text(n["u"], n["v"] - .3, f"tile {n['tile'][0]},{n['tile'][1]}", ha="center", fontsize=7, color="#444", zorder=6)
ax.set_xlim(-1.1, 4.1); ax.set_ylim(-1.1, 4.1); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("the same nodes as the logical 4 × 4 torus (u, v)\nred stubs = wrap-around links (right edge ↔ left edge, top ↔ bottom)", fontsize=11)
handles = [plt.Line2D([], [], color=EDGE["local"], lw=2, label="neighbour tile, same layer"),
           plt.Line2D([], [], color=EDGE["fold"], lw=2.5, label="turn-around: same tile, other layer (interior link)"),
           plt.Line2D([], [], color=EDGE["wrap"], lw=2.5, label="torus wrap: same tile, other layer")]
handles += [plt.Line2D([], [], marker="o", ls="", markersize=10, markerfacecolor=LCC[l], markeredgecolor="k",
                       label=ROLE_NAME[l]) for l in (0, 2, 4, 6)]
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=9, frameon=False)
fig.suptitle("Folded 4 × 4 torus on 2 × 2 tiles: every link, including the wrap-around, is local "
             "(odd LCs stay free for a second, independent torus)", fontsize=12.5)
fig.savefig("folded_torus_3d.png", dpi=150, bbox_inches="tight")

# ------------------------------------------------ interactive HTML (vanilla JS canvas, no libraries)
html = """<!doctype html><html><head><meta charset="utf-8"><title>Folded 4x4 torus on 2x2 tiles</title>
<style>body{font-family:sans-serif;margin:0;background:#fff}#c{display:block}#info{position:absolute;left:12px;top:8px;
font-size:14px;max-width:560px;background:rgba(255,255,255,.85);padding:6px 10px;border-radius:6px}
.k{display:inline-block;width:22px;height:4px;margin:0 6px 3px 10px;vertical-align:middle}</style></head><body>
<div id="info"><b>Folded 4 × 4 torus on 2 × 2 tiles</b> — drag to rotate, wheel to zoom, click a node to highlight its 4 neighbours.<br>
<span class="k" style="background:#777"></span>neighbour tile, same layer
<span class="k" style="background:#3182ce"></span>turn-around (same tile, other layer)
<span class="k" style="background:#e53e3e"></span>torus wrap (same tile, other layer)<br>
Layers: <b style="color:#2b6cb0">LC0</b> u,v 0–1 · <b style="color:#2f855a">LC2</b> u 2–3 (row returns) ·
<b style="color:#b7791f">LC4</b> v 2–3 (column returns) · <b style="color:#805ad5">LC6</b> both · grey = free LCs (room for a 2nd torus)
<div id="sel"></div></div><canvas id="c"></canvas><script>
const D=__DATA__;const LCC={0:"#2b6cb0",2:"#2f855a",4:"#b7791f",6:"#805ad5"};const EC={local:"#777",fold:"#3182ce",wrap:"#e53e3e"};
const cv=document.getElementById('c'),cx=cv.getContext('2d');let W,H;function rs(){W=cv.width=innerWidth;H=cv.height=innerHeight;draw()}
let yaw=-0.9,pitch=0.45,zoom=70,sel=null;const C=[1.5,1.5,3.5];
function pr(p){let x=p[0]-C[0],y=p[1]-C[1],z=p[2]-C[2];let x1=x*Math.cos(yaw)-y*Math.sin(yaw),y1=x*Math.sin(yaw)+y*Math.cos(yaw);
let z1=z*Math.cos(pitch)+y1*Math.sin(pitch),d=y1*Math.cos(pitch)-z*Math.sin(pitch);let s=zoom*12/(12+d);return [W/2+x1*s,H/2-z1*s+40,d]}
function line(ps,col,w,a){cx.globalAlpha=a;cx.strokeStyle=col;cx.lineWidth=w;cx.beginPath();ps.forEach((p,i)=>{const q=pr(p);i?cx.lineTo(q[0],q[1]):cx.moveTo(q[0],q[1])});cx.stroke();cx.globalAlpha=1}
function draw(){if(!W)return;cx.clearRect(0,0,W,H);
for(let tx=0;tx<2;tx++)for(let ty=0;ty<2;ty++){const x0=tx*3-1.3,y0=ty*3-1.3;
 for(let z=0;z<8;z++)line([[x0,y0,z],[x0+2.6,y0,z],[x0+2.6,y0+2.6,z],[x0,y0+2.6,z],[x0,y0,z]],LCC[z]||"#bbb",z in LCC?1.4:0.7,z in LCC?0.8:0.4);
 [[x0,y0],[x0+2.6,y0],[x0,y0+2.6],[x0+2.6,y0+2.6]].forEach(c=>line([[c[0],c[1],0],[c[0],c[1],7]],"#ccc",0.7,0.6));
 const q=pr([x0+1.3,y0-0.6,-0.8]);cx.fillStyle="#666";cx.font="12px sans-serif";cx.fillText("tile ("+tx+","+ty+")",q[0]-25,q[1]);}
for(let z=0;z<8;z++){const q=pr([4.7,4.7,z]);cx.fillStyle=LCC[z]||"#aaa";cx.font="12px sans-serif";cx.fillText("LC"+z+(z in LCC?"":" free"),q[0],q[1])}
const hl=e=>sel&&((e.a[0]==sel[0]&&e.a[1]==sel[1])||(e.b[0]==sel[0]&&e.b[1]==sel[1]));
D.edges.forEach(e=>line(e.pts,EC[e.kind],hl(e)?5:(e.kind=="local"?2:2.8),sel&&!hl(e)?0.25:1));
const ns=D.nodes.map(n=>({n,q:pr(n.p)})).sort((a,b)=>b.q[2]-a.q[2]);
ns.forEach(({n,q})=>{const on=sel&&n.u==sel[0]&&n.v==sel[1];cx.beginPath();cx.arc(q[0],q[1],on?13:10,0,7);cx.fillStyle=LCC[n.lc];cx.fill();
 cx.lineWidth=on?3:1.2;cx.strokeStyle="#000";cx.stroke();cx.fillStyle="#000";cx.font="bold 13px sans-serif";cx.fillText(n.u+","+n.v,q[0]+12,q[1]-10);n._q=q});}
let drag=null;cv.onmousedown=e=>drag=[e.clientX,e.clientY,yaw,pitch,false];
onmousemove=e=>{if(!drag)return;const dx=e.clientX-drag[0],dy=e.clientY-drag[1];if(Math.abs(dx)+Math.abs(dy)>3)drag[4]=true;
 yaw=drag[2]+dx*0.01;pitch=Math.max(-1.4,Math.min(1.4,drag[3]+dy*0.01));draw()};
onmouseup=e=>{if(drag&&!drag[4]){let best=null,bd=400;D.nodes.forEach(n=>{const d=(n._q[0]-e.clientX)**2+(n._q[1]-e.clientY)**2;if(d<bd){bd=d;best=n}});
 sel=best?[best.u,best.v]:null;document.getElementById('sel').innerHTML=best?("<b>node "+best.u+","+best.v+"</b> on LC"+best.lc+" in tile ("+best.tile+"). Neighbours: "+
 D.edges.filter(x=>(x.a[0]==best.u&&x.a[1]==best.v)||(x.b[0]==best.u&&x.b[1]==best.v)).map(x=>{const o=(x.a[0]==best.u&&x.a[1]==best.v)?x.b:x.a;return o+" ("+x.kind+")"}).join(", ")):"";draw()}drag=null};
cv.onwheel=e=>{zoom*=e.deltaY<0?1.1:0.9;draw();e.preventDefault()};addEventListener('resize',rs);rs();
</script></body></html>"""
open("folded_torus_3d.html", "w").write(html.replace("__DATA__", json.dumps({"nodes": nodes, "edges": edges})))
print("links:", {k: sum(e["kind"] == k for e in edges) for k in EDGE})

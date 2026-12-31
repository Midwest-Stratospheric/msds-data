#!/usr/bin/env python3
"""Aerostratospheric xDataHub: dynamical.org HRRR 48h panel builder.
Checks for a new fully-ingested HRRR run; exits quietly if none. Otherwise
crops IL/IN around Olney+Casey, renders WebP maps per var/hour, writes JSON.
Published by GitHub Actions to the hrrr-forecast-data branch."""
import os, sys, json, datetime as dt, numpy as np
import dynamical_catalog as dc, xarray as xr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
BASE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(BASE,"out"); STATE=os.path.join(BASE,"state.json")

import base64, io
WM=base64.b64decode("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")
PTS={"olney":("Olney, IL",38.73,-88.09),"casey":("Casey, IL",39.30,-87.99)}
BOX=(37.85,40.15,-89.35,-86.75)
ATTR=None
AXES=[0,0,1,1]
STEP=4; TILE=25
VARS={"temp":("Temperature (2 m)","°F","RdYlBu_r"),"wind":("Wind speed (10 m)","mph","viridis"),
      "precip":("Precipitation rate","in/hr","Blues"),"cloud":("Total cloud cover","%","Greys")}
def log(*a): print(dt.datetime.now().strftime("%F %T"),*a,flush=True)
GRID=[0,0]
def tiles(ds,i,init):
    """Whole-CONUS point grid, every STEP-th 3 km cell, int16 tiles for browser point lookup."""
    import struct, shutil
    d=os.path.join(OUT,"pts"); shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    sel=dict(init_time=i,y=slice(None,None,STEP),x=slice(None,None,STEP))
    g=lambda v: ds[v].isel(**sel).values
    t=g("temperature_2m")*9/5+32; w=np.hypot(g("wind_u_10m"),g("wind_v_10m"))*2.23694
    p=g("precipitation_surface")*3600/25.4; c=g("total_cloud_cover_atmosphere")
    arrs=[(t,10),(w,10),(p,1000),(c,1)]
    L,ny,nx=t.shape
    q=[np.where(np.isfinite(a),np.clip(np.round(a*sc),-32767,32767),-32768).astype("<i2") for a,sc in arrs]
    ih=int((np.datetime64(init[:-1])-np.datetime64("1970-01-01T00:00"))/np.timedelta64(1,"h"))
    for ty in range(0,ny,TILE):
        for tx in range(0,nx,TILE):
            blk=np.full((4,L,TILE,TILE),-32768,"<i2")
            for k in range(4):
                b=q[k][:,ty:ty+TILE,tx:tx+TILE]; blk[k,:,:b.shape[1],:b.shape[2]]=b
            with open(os.path.join(d,f"t{ty//TILE:02d}_{tx//TILE:02d}.bin"),"wb") as f:
                f.write(struct.pack("<iHH",ih,L,TILE)); f.write(blk.tobytes())
    log("tiles",len(os.listdir(d)),"grid",ny,nx); return [ny,nx]
def main(force=False):
    global ATTR
    dc.identify("Aerostratospheric xDataHub (midwestsds.com)")
    ds=dc.open("noaa-hrrr-forecast-48-hour"); ATTR=ds.attrs["attribution"]
    lat=ds.latitude.values; lon=ds.longitude.values
    cj=np.unravel_index(np.argmin((lat-39.30)**2+(lon+87.99)**2),lat.shape)
    n=ds.sizes["init_time"]; i=None
    for k in range(n-1,n-6,-1):   # newest run whose +48h is populated
        v=ds["temperature_2m"].isel(init_time=k,lead_time=-1,y=cj[0],x=cj[1]).values
        if np.isfinite(v): i=k; break
    if i is None: raise RuntimeError("No complete HRRR run found; keeping previously published forecast.")
    init=str(np.datetime_as_string(ds.init_time.values[i],unit="m"))+"Z"
    st=json.load(open(STATE)) if os.path.exists(STATE) else {}
    if st.get("init")==init and not force: log("no new run",init); return
    log("new run",init)
    m=(lat>=BOX[0])&(lat<=BOX[1])&(lon>=BOX[2])&(lon<=BOX[3]); yy,xx=np.where(m)
    ys=slice(yy.min(),yy.max()+1); xs=slice(xx.min(),xx.max()+1)
    sub=ds.isel(init_time=i,y=ys,x=xs)[["temperature_2m","wind_u_10m","wind_v_10m","precipitation_surface","total_cloud_cover_atmosphere"]].load()
    la=sub.latitude.values; lo=sub.longitude.values
    t=sub.temperature_2m.values*9/5+32
    w=np.hypot(sub.wind_u_10m.values,sub.wind_v_10m.values)*2.23694
    p=sub.precipitation_surface.values*3600/25.4   # kg m-2 s-1 -> in/hr
    c=sub.total_cloud_cover_atmosphere.values
    arr={"temp":t,"wind":w,"precip":p,"cloud":c}
    os.makedirs(OUT,exist_ok=True)
    for f in os.listdir(OUT):
        if os.path.isfile(os.path.join(OUT,f)): os.remove(os.path.join(OUT,f))
    lead=[int(x/np.timedelta64(1,"h")) for x in sub.lead_time.values]
    valid=[str(np.datetime_as_string(v,unit="m"))+"Z" for v in sub.valid_time.values]
    idx={k:np.unravel_index(np.argmin((la-a)**2+((lo-b)*np.cos(np.radians(a)))**2),la.shape) for k,(n,a,b) in PTS.items()}
    rng={"temp":(np.nanpercentile(t,1),np.nanpercentile(t,99)),"wind":(0,max(10,np.nanpercentile(w,99.5))),"precip":(0,max(0.1,np.nanpercentile(p,99.8))),"cloud":(0,100)}
    for k,(name,unit,cm) in VARS.items():
        for h in range(len(lead)):
            fig=plt.figure(figsize=(6,5.6),dpi=110); ax=fig.add_axes([.08,.12,.84,.78])
            pm=ax.pcolormesh(lo,la,arr[k][h],cmap=cm,vmin=rng[k][0],vmax=rng[k][1],shading="auto")
            for kk,(n,a,b) in PTS.items():
                ax.plot(b,a,"o",ms=6,mfc="#f59e0b",mec="k"); ax.annotate(n.split(",")[0],(b,a),xytext=(5,5),textcoords="offset points",fontsize=9,weight="bold",color="k",bbox=dict(boxstyle="round,pad=.15",fc="white",alpha=.7,lw=0))
            ax.set_xlim(BOX[2],BOX[3]); ax.set_ylim(BOX[0],BOX[1]); ax.set_aspect(1/np.cos(np.radians(39)))
            ax.tick_params(labelsize=7); ax.set_title(f"{name} · +{lead[h]}h · valid {valid[h].replace('T',' ')}",fontsize=9)
            cb=fig.colorbar(pm,ax=ax,orientation="horizontal",fraction=.04,pad=.07); cb.set_label(unit,fontsize=8); cb.ax.tick_params(labelsize=7)
            fig.text(.5,.005,"NOAA HRRR via dynamical.org (CC BY 4.0) · cropped and rendered by Aerostratospheric",ha="center",fontsize=6.5,color="#555")
            fig.canvas.draw(); bb=ax.get_position(); AXES[:]=[round(bb.x0,4),round(1-bb.y1,4),round(bb.x1,4),round(1-bb.y0,4)]
            fn=os.path.join(OUT,f"{k}_f{lead[h]:02d}.png"); fig.savefig(fn); plt.close(fig)
            im=Image.open(fn).convert("RGBA"); wm=Image.open(io.BytesIO(WM)).convert("RGBA")
            a=wm.getchannel("A").point(lambda v:int(v*.55)); wm.putalpha(a)
            W,Hh=im.size; px=int(AXES[2]*W)-wm.width-8; py=int(AXES[1]*Hh)+8
            pad=Image.new("RGBA",(wm.width+10,wm.height+8),(255,255,255,150)); im.alpha_composite(pad,(px-5,py-4)); im.alpha_composite(wm,(px,py))
            im.convert("RGB").save(fn[:-4]+".webp",quality=80); os.remove(fn)
    pts={}
    for kk,(n,a,b) in PTS.items():
        j=idx[kk]; pts[kk]={"name":n,"lat":a,"lon":b,"grid_lat":round(float(la[j]),4),"grid_lon":round(float(lo[j]),4),
          **{v:[None if np.isnan(x) else round(float(x),3 if v=="precip" else 1) for x in arr[v][:,j[0],j[1]]] for v in arr}}
    GRID[:]=tiles(ds,i,init)
    summ={"dataset":"noaa-hrrr-forecast-48-hour","init_time":init,"lead_hours":lead,"valid_time":valid,
      "generated":dt.datetime.now(dt.timezone.utc).strftime("%FT%H:%MZ"),"bbox":BOX,"variables":{k:{"name":v[0],"units":v[1]} for k,v in VARS.items()},
      "attribution":ATTR,"attribution_url":"https://dynamical.org","license":"CC-BY-4.0","license_url":"https://creativecommons.org/licenses/by/4.0/",
      "note":"Cropped and rendered by Aerostratospheric.","map_axes":AXES,"map_box":BOX,
      "grid":{"step":STEP,"tile":TILE,"nlead":len(lead),"ny":GRID[0],"nx":GRID[1],"x0":float(ds.x.values[0]),"y0":float(ds.y.values[0]),"dx":3000.0,
        "lcc":{"lat0":38.5,"lon0":-97.5,"lat1":38.5,"R":6371229.0},"scale":{"temp":10,"wind":10,"precip":1000,"cloud":1},"order":["temp","wind","precip","cloud"],"nodata":-32768},"points":pts}
    json.dump(summ,open(os.path.join(OUT,"latest.json"),"w"),separators=(",",":"))
    log("generated forecast for",init)

if __name__=="__main__": main("--force" in sys.argv)

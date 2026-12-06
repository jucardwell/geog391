import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd, numpy as np, pandas as pd
D="scratch/cs/"
R="/home/user/geog391/data/"
plt.rcParams.update({"font.family":"Carlito","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"figure.dpi":200,"savefig.bbox":"tight"})
CRS=32119
def counties():
    g=gpd.read_file(D+"nc_county_acs_2023.geojson").to_crs(CRS); return g
def tracts():
    return gpd.read_file(R+"nc_tract_acs_2023.geojson").to_crs(CRS)
def mapax(ax):
    ax.set_axis_off()
def save(fig,name):
    fig.savefig("fig/"+name+".png"); plt.close(fig)

# ---------------- R-look helpers
import matplotlib as mpl
RFONT="FreeSans"
plt.rcParams.update({"font.family":RFONT,"font.size":11,"axes.spines.top":True,"axes.spines.right":True})
def gg(ax,title=None,xlab=None,ylab=None):
    """ggplot2 theme_grey"""
    ax.set_facecolor("#EBEBEB")
    for s in ax.spines.values(): s.set_visible(False)
    ax.grid(True,color="white",lw=1.1); ax.grid(True,which="minor",color="white",lw=0.5)
    ax.minorticks_on(); ax.tick_params(which="minor",length=0)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#4D4D4D",length=3,labelsize=9.5)
    if title: ax.set_title(title,loc="left",fontsize=12)
    if xlab is not None: ax.set_xlabel(xlab,fontsize=11)
    if ylab is not None: ax.set_ylabel(ylab,fontsize=11)
def base(ax,title=None,xlab=None,ylab=None):
    """base R graphics look"""
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    ax.spines["left"].set_position(("outward",8)); ax.spines["bottom"].set_position(("outward",8))
    ax.tick_params(direction="out",length=5,labelsize=10)
    if title: ax.set_title(title,fontsize=12.5,fontweight="bold")
    if xlab is not None: ax.set_xlabel(xlab)
    if ylab is not None: ax.set_ylabel(ylab)
def tmap(ax,gdf,col=None,breaks=None,cmap="YlOrBr",title=None,legend_title=None,fmt="{:.1f}",colors=None,labels=None,edge="#4D4D4D",lw=0.3,legend_loc="outside",missing=None):
    """tmap-style choropleth with frame and boxed legend"""
    import matplotlib.patches as mp
    if colors is None:
        cm=mpl.colormaps[cmap].resampled(len(breaks)-1)
        cols=[mpl.colors.to_hex(cm(i)) for i in range(len(breaks)-1)]
        idx=np.clip(np.searchsorted(breaks[1:-1],gdf[col].values,side="left"),0,len(cols)-1)
        fc=[cols[i] for i in idx]
        labels=[f"{fmt.format(breaks[i])} to {fmt.format(breaks[i+1])}" for i in range(len(cols))]
    else:
        cols=list(colors.values()); labels=labels or list(colors.keys()); fc=[colors[v] for v in gdf[col]]
    gdf.plot(ax=ax,color=fc,edgecolor=edge,linewidth=lw)
    h=[mp.Patch(facecolor=c,edgecolor=edge,lw=0.4,label=l) for c,l in zip(cols,labels)]
    if missing is not None: h.append(missing)
    outside=legend_loc=="outside"
    leg=ax.legend(handles=h,title=legend_title,loc="lower left" if outside else legend_loc,bbox_to_anchor=(1.01,0) if outside else None,fontsize=8.5,title_fontsize=9.5,frameon=True,fancybox=False,edgecolor="#4D4D4D",framealpha=1,alignment="left")
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
    for s in ax.spines.values(): s.set_visible(True); s.set_color("black"); s.set_linewidth(0.8)
    x0,y0,x1,y1=gdf.total_bounds; dx=(x1-x0)*0.03; dy=(y1-y0)*0.06
    ax.set_xlim(x0-dx,x1+dx); ax.set_ylim(y0-dy*(4 if legend_loc.startswith("lower") else 1),y1+dy)
    if title: ax.set_title(title,loc="left",fontsize=11.5)
    return cols
def tmap_frame(ax,gdf,pad_bottom=1):
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
    for s in ax.spines.values(): s.set_visible(True); s.set_color("black"); s.set_linewidth(0.8)
    x0,y0,x1,y1=gdf.total_bounds; dx=(x1-x0)*0.03; dy=(y1-y0)*0.06
    ax.set_xlim(x0-dx,x1+dx); ax.set_ylim(y0-dy*pad_bottom,y1+dy)

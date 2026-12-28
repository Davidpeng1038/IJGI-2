"""Sensitivity of the California result to training scope, ratio features and identifier encoding."""
import sys, runpy, numpy as np, pandas as pd
src=open(__file__.replace("california_scope","public_cases")).read().split("out = []")[0]; exec(src)
c = pd.read_csv(CA); G = counties(); names = sorted(G); pts = shapely.points(c.longitude, c.latitude)
D = np.stack([shapely.distance(G[n], pts) for n in names]); c["county"] = np.array(names)[D.argmin(0)]
c = c[(c.median_house_value < 500000) & c.total_bedrooms.notna()].reset_index(drop=True); n = c.county.value_counts(); ev = sorted(n[n >= 120].index)
c["ocean"] = pd.factorize(c.ocean_proximity)[0]; c["cid"] = pd.factorize(c.county, sort=True)[0]
c["rph"]=c.total_rooms/c.households; c["bpr"]=c.total_bedrooms/c.total_rooms; c["pph"]=c.population/c.households
b0=["housing_median_age","total_rooms","total_bedrooms","population","households","median_income","ocean"]
out=[]
for scope in ("all counties","29 counties"):
  d=c if scope=="all counties" else c[c.county.isin(ev)].reset_index(drop=True); y=d.median_house_value.to_numpy(float); u=d.county.to_numpy()
  for rat in (0,1):
    for enc in ("native","ordinal","none"):
      cols=b0+(["rph","bpr","pph"] if rat else [])+([] if enc=="none" else ["cid"]); cat=["ocean","cid"] if enc=="native" else ["ocean"] if enc=="none" else []
      for des in ("random","withheld"):
        f=np.random.default_rng(0).permutation(len(d))%5 if des=="random" else d.cid.to_numpy()
        if des=="withheld" and scope=="all counties":
          p=np.full(len(y),np.nan)
          for k in d.cid[d.county.isin(ev)].unique():
            m=mk("lgb",0); m.fit(d.loc[f!=k,cols],y[f!=k],categorical_feature=cat); p[f==k]=m.predict(d.loc[f==k,cols])
        else: p=oof(d[cols],y,f,"lgb",0,cat)
        out.append(dict(scope=scope,ratios=rat,county=enc,design=des,**summary(y,p,u,ev)))
o=pd.DataFrame(out); o.to_csv(f"{OUT}/california_scope.csv",index=False); print(o.round(3).to_string())

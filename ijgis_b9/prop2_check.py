"""Independent check of Proposition 2, equation (4) and related numbers in the manuscript."""
import numpy as np
from scipy.stats import norm, t as tdist
rng=np.random.default_rng(1); A=.05; J=3; tau=.2; a=A/J; q=norm.ppf(1-a); z=norm.ppf(.95)
print("q_j",round(q,4),"two-sided level",1-2*a)
for d in (0,.05,.09): print("m_min",d,((q+z)*.245/(.1-d))**2)
def sim(reps=400000,k=100,d=.05,pi=0.,joint=False,quant="z",side=1,rounds=3,sig=.245,known=False,heavy=False):
    """beta fixed at side*tau; |drift|=d in the least favourable direction; each round's bound exceeded w.p. pi (drift then large: mu=0)."""
    qq=norm.ppf(1-A/rounds) if quant=="z" else tdist.ppf(1-A/rounds,k-1)
    mu=np.full((reps,rounds),side*(tau-d)); ex=rng.random((reps,1 if joint else rounds))<pi; mu=np.where(ex,0.,mu)
    b=mu+sig/np.sqrt(k)*rng.standard_normal((reps,rounds)); s=sig if known else sig*np.sqrt(rng.chisquare(k-1,(reps,rounds))/(k-1))
    se=s/np.sqrt(k); rel=(b+qq*se<=tau-d)&(b-qq*se>=-tau+d)
    # just beyond the null: boundary beta=tau is not a false release, limit beta->tau+
    return rel.any(1).mean()
print("known SE, d=.05        ",sim(known=True))
print("known SE, under side   ",sim(known=True,side=-1))
print("t quantile k=100       ",sim(quant="t"))
print("normal quantile k=100  ",sim())
print("normal quantile k=30, narrow",sim(k=30,sig=.12), "t:",sim(k=30,sig=.12,quant="t"))
print("pi=.1 independent, z   ",sim(pi=.1)," pi_d",1-.9**3,"bound",A+1-.9**3)
print("pi=.1 independent, k=200",sim(pi=.1,k=200), "k=342",sim(pi=.1,k=342))
print("pi=.1 joint            ",sim(pi=.1,joint=True)," bound",A+.1)
# drift bound equal to 90th pct of n=25 source units: exceedance for a new exchangeable unit
for n in (25,):
    x=np.abs(rng.standard_normal((400000,n+1))); p=np.quantile(x[:,:n],.9,axis=1)
    print("P(new unit exceeds 90th pct of 25)",(x[:,n]>p).mean())
# power at mu=tau-delta and at 0 when delta=tau
def power(d,delta,mu):
    zz=z; m=((q+zz)*.245/(delta-d))**2; m=int(np.ceil(m)); b=mu+.245/np.sqrt(m)*rng.standard_normal(400000); se=.245/np.sqrt(m)
    return m,((b+q*se<=tau-d)&(b-q*se>=-tau+d)).mean()
print("power delta=.10",power(0,.1,.1),power(.05,.1,.1)); print("power delta=tau, mu=0",power(0,.2,0),power(.05,.2,0))

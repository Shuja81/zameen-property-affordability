import pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
N,L='#1F3A5F','#9FB3CC'
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Liberation Serif','DejaVu Serif'],'axes.spines.top':False,'axes.spines.right':False,'font.size':10})
d=pd.read_csv('data/clean/zameen_clean.csv',usecols=['city','purpose','snapshot_year','price_per_marla','is_outlier','size_band'])
s=d[(d.purpose=='For Sale')&(~d.is_outlier)]
# 1 median by city/year
m=s.groupby(['city','snapshot_year']).price_per_marla.median().unstack()/1e6
order=['Islamabad','Karachi','Lahore','Peshawar']; m=m.reindex(order)
fig,ax=plt.subplots(figsize=(7,3.6)); x=range(4)
ax.bar([i-.2 for i in x],m[2019].fillna(0),.4,color=L,label='2019'); b=ax.bar([i+.2 for i in x],m[2022],.4,color=N,label='2022')
for i,c in enumerate(order):
    for off,y in ((-.2,m.loc[c,2019]),(.2,m.loc[c,2022])):
        if pd.notna(y): ax.text(i+off,y+.05,f'{y:.2f}',ha='center',fontsize=8)
ax.text(-.2,.1,'no data',ha='center',fontsize=7) if False else None
ax.text(3-.2,.08,'no 2019\ndata',ha='center',fontsize=7,color='#555')
ax.set_xticks(list(x)); ax.set_xticklabels(order); ax.set_ylabel('Median PKR million per marla'); ax.legend(frameon=False)
ax.set_title('Median price per marla by city (for sale)',loc='left',fontweight='bold'); fig.tight_layout(); fig.savefig('docs/figures/fig_city_year.png',dpi=200)
# 2 histogram
fig,ax=plt.subplots(figsize=(7,3.4)); v=s.price_per_marla/1e6
ax.hist(v[v<=8],bins=32,color=N); ax.set_xlabel('Price per marla (PKR million)'); ax.set_ylabel('Listings')
ax.set_title('Most listings sit between 1.5M and 4M per marla',loc='left',fontweight='bold'); fig.tight_layout(); fig.savefig('docs/figures/fig_hist.png',dpi=200)
# 3 funnel
lg=pd.read_csv('data/clean/cleaning_log.csv'); print(lg[['step','rows_after']].to_string())
fig,ax=plt.subplots(figsize=(7,3.4))
lab=['Raw 2019','Raw 2022','2019 scope\n(4 cities, houses)','Merged','After dedup','Clean']
val=[191393,29078,95962,125040,104548,104538]
ax.bar(lab,val,color=[L,L,L,L,N,N])
for i,y in enumerate(val): ax.text(i,y+2500,f'{y:,}',ha='center',fontsize=8)
ax.set_ylabel('Rows'); ax.tick_params(axis='x',labelsize=8)
ax.set_title('Rows at key cleaning stages',loc='left',fontweight='bold'); fig.tight_layout(); fig.savefig('docs/figures/fig_funnel.png',dpi=200)
# 4 size band mix by year
sb=s.groupby(['snapshot_year','size_band']).size().unstack(0); sb=(sb/sb.sum()*100)
sb=sb.reindex(['Under 5 marla','5-10 marla','10-20 marla','1 kanal+'])
fig,ax=plt.subplots(figsize=(7,3.4)); xx=range(len(sb))
ax.bar([i-.2 for i in xx],sb[2019],.4,color=L,label='2019'); ax.bar([i+.2 for i in xx],sb[2022],.4,color=N,label='2022')
ax.set_xticks(list(xx)); ax.set_xticklabels(sb.index); ax.set_ylabel('% of listings'); ax.legend(frameon=False)
ax.set_title('Listing mix by house size',loc='left',fontweight='bold'); fig.tight_layout(); fig.savefig('docs/figures/fig_sizeband.png',dpi=200)
# 5 architecture
fig,ax=plt.subplots(figsize=(8,2.2)); ax.axis('off'); ax.set_xlim(0,100); ax.set_ylim(0,20)
boxes=['Kaggle 2019\nGitHub 2022','Profile &\nvalidate','Python cleaning\n(11 steps)','Clean CSV\n104,538 rows','Tableau\ncalc fields','Dashboard\nPage A']
for i,t in enumerate(boxes):
    x0=1+i*16.5; ax.add_patch(FancyBboxPatch((x0,5),13.5,10,boxstyle='round,pad=0.3',fc=N if i in(2,5) else '#EEF2F8',ec=N))
    ax.text(x0+6.75,10,t,ha='center',va='center',fontsize=8,color='white' if i in(2,5) else N)
    if i<5: ax.annotate('',xy=(x0+16.3,10),xytext=(x0+14.2,10),arrowprops=dict(arrowstyle='->',color=N))
fig.savefig('docs/figures/fig_architecture.png',dpi=200,bbox_inches='tight')

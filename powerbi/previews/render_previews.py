"""Offline previews of the report's calculations, not Power BI Desktop captures."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from scipy.stats import norm
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FuncFormatter, MaxNLocator
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'samples/home_essentials'
read=lambda n:pd.read_csv(D/(n+'.csv'))
p=read('products');s=read('sales_daily').merge(p[['product_id','unit_cost']],on='product_id')
s['revenue']=s.units_sold*s.price;s['profit']=s.units_sold*(s.price-s.unit_cost);s['month']=s.date.str[:7]
r=read('inventory_recommendations').merge(p[['product_id','unit_cost']],on='product_id')
r['purchase']=r.suggested_order_qty*r.unit_cost;r['lead_demand']=r.avg_daily_forecast*r.lead_time_days
r['stock_value']=r.on_hand*r.unit_cost
f=read('forecasts');b=read('backtest_predictions');chosen=b[b.selected_model==1]
sim=read('simulation_results'); policy=sim.groupby('policy',sort=False).agg(total=('total_cost','sum'),holding=('holding_cost','sum'),orders=('ordering_cost','sum'),lost_cost=('stockout_cost','sum'),mean_fill=('fill_rate','mean'),sold=('units_sold','sum'),lost=('units_lost','sum'),days=('stockout_days','sum'))
policy['unit_fill']=100*policy.sold/(policy.sold+policy.lost)
policy.index=['Baseline' if x=='baseline' else f'{float(x.split("_")[1]):.1%}' for x in policy.index]
base=policy.loc['Baseline','total'];opt=policy.loc['95.0%','total']; savings=(base-opt)/base
wape=(chosen.actual-chosen.forecast).abs().sum()/chosen.actual.sum()
bias=(chosen.forecast-chosen.actual).sum()/chosen.actual.sum()
teal='#087F81';blue='#2D5F9D';gold='#CB8B26';ink='#182D43';sub='#53697B';light='#E7EEF3'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.labelcolor':sub,'xtick.color':sub,'ytick.color':sub})
def setup(num,title,desc,kpis,filter_label='All categories'):
 fig=plt.figure(figsize=(12.8,7.2),dpi=100,facecolor='#F0F4F7')
 fig.text(.025,.954,'RETAIL INTELLIGENCE   /   HOME ESSENTIALS',color=teal,fontsize=10,weight='bold')
 fig.text(.025,.906,title,color=ink,fontsize=24,weight='bold')
 fig.text(.025,.87,desc,color=sub,fontsize=10)
 for i,(label,value) in enumerate(kpis+[(filter_label,'All' if filter_label!='Service target' else '95.0%')]):
  x=.025+i*.245
  fig.add_artist(FancyBboxPatch((x,.707),.225,.13,boxstyle='round,pad=.006,rounding_size=.012',transform=fig.transFigure,facecolor='white',edgecolor=light,linewidth=1))
  fig.text(x+.014,.805,label,color=sub,fontsize=10)
  fig.text(x+.014,.748,value,color=ink,fontsize=22,weight='bold')
 fig.text(.025,.025,'OFFLINE DESIGN PREVIEW • Synthetic data • Not a Power BI Desktop screenshot',color=sub,fontsize=9)
 fig.text(.97,.025,f'{num:02d} / 06',color=teal,ha='right',weight='bold')
 return fig
def ax(fig,box,title):
 a=fig.add_axes(box,facecolor='white');a.set_title(title,loc='left',color=ink,fontsize=11,weight='bold',pad=10);a.set_axisbelow(True);a.grid(axis='y',alpha=.15);return a
def bars(a,labels,values,color=teal):
 a.barh(labels,values,color=color,height=.5);a.invert_yaxis();a.grid(axis='x',alpha=.15);a.grid(axis='y',visible=False)
 a.tick_params(axis='both',length=0);a.xaxis.set_major_locator(MaxNLocator(nbins=4));a.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:,.0f}k' if x>=1000 else f'{x:,.0f}'))
def table(fig,box,title,headers,items):
 a=fig.add_axes(box,facecolor='white');a.axis('off');a.text(0,.99,title,transform=a.transAxes,color=ink,fontsize=11,weight='bold',va='top')
 tb=a.table(cellText=items,colLabels=headers,cellLoc='left',colLoc='left',bbox=[0,0,1,.83]);tb.auto_set_font_size(False);tb.set_fontsize(9)
 for (i,j),cell in tb.get_celld().items():
  cell.set_edgecolor('white');cell.set_facecolor('#DCE9EF' if i==0 else ('#F1F5F7' if i%2 else 'white'));cell.set_text_props(color=ink,weight='bold' if i==0 else 'normal')
def done(fig,n):fig.savefig(ROOT/'previews'/n,facecolor=fig.get_facecolor());plt.close(fig)
num=lambda v:f'{v:,.0f}'
pct=lambda v:f'{v:.1%}'
fig=setup(1,'Executive overview','Revenue history, inventory at cost and snapshot status.',[('Historical revenue',num(s.revenue.sum())),('Stock at cost',num(r.stock_value.sum())),('Reorder now · 95%',str(r.status.eq('Reorder now').sum()))])
a=ax(fig,[.07,.38,.53,.26],'Monthly revenue');monthly=s.groupby('month').revenue.sum();a.plot(monthly.index,monthly.values,marker='o',color=teal);a.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:.0f}k'))
a=ax(fig,[.67,.38,.28,.26],'Stock status · 95%');statuses=r.status.value_counts();a.bar(statuses.index,statuses.values,color=[teal,gold][:len(statuses)]);a.set_ylim(0,max(statuses)+1)
rows=[]
for cat,g in s.groupby('category'):
 ids=p[p.category==cat].product_id; rr=r[r.product_id.isin(ids)]; ss=sim[sim.product_id.isin(ids)].groupby('policy').total_cost.sum();rows.append([cat,num(g.revenue.sum()),pct(g.profit.sum()/g.revenue.sum()),num(f[f.product_id.isin(ids)].forecast.sum()),num(rr.stock_value.sum()),pct(1-ss['optimized_0.950']/ss['baseline'])])
table(fig,[.03,.09,.94,.21],'Category scorecard',['Category','Revenue','Est. margin','Forecast units','Stock value','Sim. savings'],rows);done(fig,'01-executive.png')
fig=setup(2,'Demand analysis','Holdout accuracy and next 28 days using the selected model.',[('Forecast units',num(f.forecast.sum())),('Selected holdout WAPE',pct(wape)),('Selected bias',pct(bias))],'Product')
a=ax(fig,[.075,.43,.87,.22],'Actual versus selected model · holdout');z=chosen.groupby('date')[['actual','forecast']].sum();a.plot(pd.to_datetime(z.index),z.actual,label='Actual',color=ink);a.plot(pd.to_datetime(z.index),z.forecast,label='Predicted',color=teal);a.legend(frameon=False,loc='upper right',ncol=2)
a=ax(fig,[.075,.11,.52,.22],'28-day forecast and summed bounds');z=f.groupby('date')[['forecast','forecast_lower','forecast_upper']].sum();x=pd.to_datetime(z.index);a.plot(x,z.forecast,color=teal);a.fill_between(x,z.forecast_lower,z.forecast_upper,color=teal,alpha=.12);loc=AutoDateLocator(minticks=3,maxticks=5);a.xaxis.set_major_locator(loc);a.xaxis.set_major_formatter(ConciseDateFormatter(loc))
a=ax(fig,[.70,.11,.25,.22],'WAPE by model');err=b.assign(err=(b.actual-b.forecast).abs()).groupby('model')[['err','actual']].sum();v=100*err.err/err.actual;bars(a,v.index,v,color=blue);a.set_xlabel('%');done(fig,'02-demand.png')
# Scenario matches DAX using rounded inputs; default target may vary slightly from original Python recommendation.
rop=r.lead_demand+norm.ppf(.95)*r.sigma_daily*np.sqrt(r.lead_time_days);ss=rop-r.lead_demand
qty=np.where(r.inventory_position<=rop,np.ceil(np.maximum(1,np.ceil((rop-r.inventory_position+1)/r.eoq.clip(lower=1)))*r.eoq),0)
fig=setup(3,'Inventory actions','Dynamic reorder plan; snapshot status remains fixed at 95%.',[('Selected target','95.0%'),('Scenario reorder count',str((r.inventory_position<=rop).sum())),('Scenario order units',num(qty.sum()))],'Service target')
table(fig,[.03,.25,.94,.37],'Live plan · 95% target',['Product','Fixed status','Position','Safety stock','Reorder point','Order units','Days cover'],[[x.product_name,x.status,num(x.inventory_position),f'{ss[i]:.1f}',f'{rop[i]:.1f}',num(qty[i]),f'{x.days_of_cover:.1f}'] for i,x in r.iterrows()])
fig.text(.04,.17,f'Fixed excess stock value: {num(r.excess_value.sum())}    •    Average coverage: {r.days_of_cover.mean():.1f} days',color=ink,weight='bold',fontsize=12);done(fig,'03-inventory.png')
g=s.groupby('product_name').agg(revenue=('revenue','sum'),profit=('profit','sum'),units=('units_sold','sum'));g['margin']=g.profit/g.revenue
fig=setup(4,'Product performance','Historical revenue and estimated margin at current product costs.',[('Estimated gross profit',num(s.profit.sum())),('Estimated gross margin',pct(s.profit.sum()/s.revenue.sum())),('Promo revenue share',pct(s.loc[s.promo_flag==1,'revenue'].sum()/s.revenue.sum()))])
a=ax(fig,[.20,.38,.28,.26],'Revenue by product');bars(a,g.index,g.revenue)
a=ax(fig,[.69,.38,.27,.26],'Estimated gross profit');bars(a,g.index,g.profit,blue)
table(fig,[.03,.09,.94,.21],'Product economics',['Product','Units','Revenue','Revenue share','Est. gross profit','Est. margin','ABC'],[[i,num(x.units),num(x.revenue),pct(x.revenue/s.revenue.sum()),num(x.profit),pct(x.margin), 'A' if g.loc[g.revenue>x.revenue,'revenue'].sum()/g.revenue.sum()<.8 else 'B' if g.loc[g.revenue>x.revenue,'revenue'].sum()/g.revenue.sum()<.95 else 'C'] for i,x in g.iterrows()]);done(fig,'04-products.png')
fig=setup(5,'Procurement planning','Purchase list and lead-time demand; no supplier delivery observations.',[('Estimated purchase value',num(r.purchase.sum())),('Suggested order units',num(r.suggested_order_qty.sum())),('Avg lead time · days',f'{r.lead_time_days.mean():.1f}')])
a=ax(fig,[.20,.38,.28,.26],'Units to order · 95%');bars(a,r.product_name,r.suggested_order_qty)
a=ax(fig,[.69,.38,.27,.26],'Demand during lead time');bars(a,r.product_name,r.lead_demand,blue)
table(fig,[.03,.09,.94,.21],'Purchase planning',['Product','Lead days','Incoming','Lead demand','Order units','Purchase value'],[[x.product_name,num(x.lead_time_days),num(x.on_order),num(x.lead_demand),num(x.suggested_order_qty),num(x.purchase)] for _,x in r.iterrows()]);done(fig,'05-procurement.png')
fig=setup(6,'Cost and service','Five fixed policies simulated over 84 out-of-sample days.',[('Baseline cost',num(base)),('Optimized cost · 95%',num(opt)),('Simulated savings',pct(savings))],'Product')
a=ax(fig,[.07,.41,.88,.24],'Simulated cost composition');bottom=np.zeros(len(policy))
for c,label,color in [('holding','Holding',teal),('orders','Ordering',blue),('lost_cost','Lost sales',gold)]:
 a.bar(policy.index,policy[c],bottom=bottom,label=label,color=color,width=.52);bottom+=policy[c].values
a.legend(frameon=False,ncol=3,loc='upper right')
table(fig,[.03,.08,.94,.25],'Fixed policy scenarios',['Policy','Total cost','Mean fill','Unit fill','Shortage product-days'],[[i,num(x.total),f'{x.mean_fill:.2f}%',f'{x.unit_fill:.2f}%',num(x.days)] for i,x in policy.iterrows()]);done(fig,'06-cost.png')

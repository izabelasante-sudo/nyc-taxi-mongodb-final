"""Render charts only from actual MongoDB aggregation results."""
from pathlib import Path
import json
import csv
import urllib.request
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]

def plot():
    results=json.loads((ROOT/'reports/gold_results.json').read_text())
    lookup=ROOT/'data/raw/taxi_zone_lookup.csv'
    if not lookup.exists():
        urllib.request.urlretrieve('https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv', lookup)
    with lookup.open() as f:
        zones={int(r['LocationID']):r['Zone'] for r in csv.DictReader(f)}
    fig,axes=plt.subplots(2,2,figsize=(13,9),layout='constrained')
    cases=[('hourly','Trips by pickup hour','Pickup hour','trips'),
           ('pickup_zones','Top 10 pickup zones','Sample trips','trips'),
           ('daily','Trips by date','January day','trips'),
           ('distance_bands','Average metered fare by distance','Distance band','average_fare')]
    for ax,(key,title,xlabel,metric) in zip(axes.flat,cases):
        rows=results[key][:10] if key=='pickup_zones' else results[key]
        labels=[str(r['_id'])[-2:] if key=='daily' else str(r['_id']) for r in rows]
        if key=='pickup_zones':
            labels=[zones.get(int(r['_id']),str(r['_id'])) for r in rows]
            ax.barh(labels,[r[metric] for r in rows],color='#197c88')
            ax.invert_yaxis()
            ax.tick_params(axis='y',labelsize=8)
        else:
            ax.bar(labels,[r[metric] for r in rows],color='#197c88')
        ax.set_title(title,loc='left',weight='bold')
        ax.set_xlabel(xlabel)
        ax.set_ylabel('' if key=='pickup_zones' else 'Mean fare (USD)' if metric=='average_fare' else 'Sample trips')
        ax.spines[['top','right']].set_visible(False)
        if key=='daily':
            for i,label in enumerate(ax.get_xticklabels()):
                label.set_visible(i%3==0)
        ax.tick_params(axis='x',labelsize=8)
    fig.suptitle('NYC Yellow Taxi | January 2025\nCleaned subset of a reproducible 100,000-trip random sample',fontsize=16)
    target=ROOT/'figures/taxi_dashboard.png'
    fig.savefig(target,dpi=160)
    plt.close(fig)
    return target
if __name__=='__main__':
    print(plot())

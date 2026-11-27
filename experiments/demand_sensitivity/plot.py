"""Plot selected saved results; requires matplotlib, makes no live calls."""
import argparse,csv,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

ROOT=Path(__file__).resolve().parent

def plot(output):
    manifest=json.loads((ROOT/'MANIFEST.json').read_text())
    data=ROOT/'results.csv'
    if hashlib.sha256(data.read_bytes()).hexdigest()!=manifest['files']['results.csv']:
        raise ValueError('Sensitivity CSV identity differs')
    rows=list(csv.DictReader(data.open()))
    x=[float(r['W']) for r in rows]
    cost=[float(r['total_cost']) for r in rows]
    fleet=[int(float(r['fleet'])) for r in rows]
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    plt.rcParams.update({'font.family':'serif','font.serif':['DejaVu Serif'],
                         'font.size':10,'axes.labelsize':11,'axes.grid':False,'figure.facecolor':'white'})
    fig,ax=plt.subplots(figsize=(7.0,4.6));right=ax.twinx()
    bars=right.bar(x,fleet,width=8,color='#4daf4a',edgecolor='black',linewidth=.7,label='Inter-hub vehicles')
    ax.set_zorder(right.get_zorder()+1);ax.patch.set_visible(False)
    line,=ax.plot(x,cost,color='#e6ac00',linewidth=2.2,marker='s',markersize=5,
                  markeredgecolor='#4477aa',markeredgewidth=1.3,label='Transportation cost')
    ax.set_xlim(40,160);ax.set_ylim(0,21000);right.set_ylim(0,12)
    ax.set_yticks(range(0,21001,3000));right.set_yticks(range(0,13,2));ax.set_xticks(x)
    ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.set_xlabel('Total demand, W (tons)');ax.set_ylabel('Transportation cost (dataset units)')
    right.set_ylabel('Allocated inter-hub vehicles')
    for w,c,offset in zip(x,cost,[(0,15),(7,-24),(-12,18),(8,-24),(-8,18)]):
        ax.annotate(f'{c:,.2f}',(w,c),xytext=offset,textcoords='offset points',ha='center',fontsize=9,
                    arrowprops={'arrowstyle':'-','color':'#777777','linewidth':.6})
    fig.legend([line,bars],['Transportation cost','Inter-hub vehicles'],loc='lower center',
               bbox_to_anchor=(.5,.005),ncol=2,frameon=True,fontsize=10)
    fig.tight_layout(rect=(0,.10,1,1))
    fig.savefig(output/'figure8.pdf')
    fig.savefig(output/'figure8.svg')
    fig.savefig(output/'figure8_1200dpi.png',dpi=1200)
    plt.close(fig)
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    print(plot(p.parse_args().output))

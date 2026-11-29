"""Read-only compiled formulation sidecar for an existing 5.42.95 review pause."""
from pathlib import Path
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, webbrowser

def sha(data): return hashlib.sha256(data).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def stable(d): return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def tex_escape(s):
    return ''.join({'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}.get(c,c) for c in str(s))
def inline(s):
    return ''.join(part if i%2 else tex_escape(part) for i,part in enumerate(re.split(r'(\$[^$\n]+\$)',s)))

def compact_to_tex(md):
    # The mathematics is copied from the EXISTING deterministic compact renderer.
    lines=md.splitlines(); start=next(i for i,l in enumerate(lines) if l=='#### Objective')
    end=next((i for i in range(start,len(lines)) if lines[i].startswith('**Reviewer task:')),len(lines))
    out=[];i=start;count=0
    while i<end:
        l=lines[i]
        if l.strip()==r'\[':
            j=i+1
            while j<end and lines[j].strip()!=r'\]':j+=1
            if j==end:raise ValueError('Unclosed display math')
            out.extend(lines[i:j+1]);count+=1;i=j+1;continue
        if l.startswith('#### '):out.append(r'\subsection*{'+tex_escape(l[5:])+'}')
        elif l.startswith('|'):
            rows=[]
            while i<end and lines[i].startswith('|'):
                cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',c or '') for c in cells): rows.append(cells)
                i+=1
            if any(len(r)!=3 for r in rows):raise ValueError('Unexpected variable table shape')
            out.append(r'\begin{tabularx}{\linewidth}{@{}l l X@{}}\hline')
            for row in rows:out.append(' & '.join(inline(c) for c in row)+r' \\[3pt]')
            out.append(r'\hline\end{tabularx}');continue
        elif l.startswith('**') and l.endswith('**'):out.append(r'\par\medskip\noindent\textbf{'+tex_escape(l[2:-2])+'}')
        elif l.strip():out.append(inline(l))
        i+=1
    if count<2:raise ValueError('No complete formulation equations')
    return '\n'.join(out)+'\n',count

PREAMBLE=r'''\documentclass[11pt,a4paper]{article}
\usepackage[margin=23mm]{geometry}
\usepackage{amsmath,amssymb,array,tabularx}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
% Renderer v10 joins the pi,a,b subscript as a single TeX control word.
% Resolve this purely typographic alias without editing the source or AST.
\providecommand{\piab}{\pi a b}
\setlength{\parindent}{0pt}
\begin{document}
{\large\bfseries HLRD-SAFE: compiled formulation}\par
{\small Read-only view; use the existing decision JSON and review procedure.}\par
'''

def compiler_path():
    return shutil.which('pdflatex') or (str(Path('/Library/TeX/texbin/pdflatex')) if Path('/Library/TeX/texbin/pdflatex').is_file() else None)

def compile_local(body,out):
    engine=compiler_path()
    if not engine:return {'status':'PREVIEW_UNAVAILABLE','reason':'Install a local TeX distribution with pdflatex, amsmath, amssymb, tabularx, geometry and lmodern.'}
    with tempfile.TemporaryDirectory(prefix='hlrd_local_preview_') as td:
        w=Path(td);tex=PREAMBLE+body+'\n\\end{document}\n';(w/'preview.tex').write_text(tex)
        # No online compiler, shell escape or provider is used. Compile trusted renderer output only.
        env={**os.environ,'openin_any':'p','openout_any':'p'}
        env['PATH']=str(Path(engine).parent)+os.pathsep+env.get('PATH','')
        try:
            r=subprocess.run([engine,'-output-format=pdf','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','preview.tex'],cwd=w,env=env,capture_output=True,text=True,timeout=60)
            (out/'compile.log').write_text(r.stdout+r.stderr)
        except subprocess.TimeoutExpired:
            return {'status':'PREVIEW_UNAVAILABLE','reason':'Local compilation timed out'}
        if r.returncode or not (w/'preview.pdf').is_file():return {'status':'PREVIEW_UNAVAILABLE','reason':'See compile.log; existing source and decision flow are unchanged'}
        shutil.copyfile(w/'preview.pdf',out/'formulation.pdf');(out/'preview.tex').write_text(tex)
    return {'status':'COMPILED','pdf_sha256':sha((out/'formulation.pdf').read_bytes())}

def render(root,run_dir,output_root=None,open_view=False):
    root=Path(root).resolve();run=Path(run_dir).resolve()
    states=list((run/'state').glob('*.json'))
    if len(states)!=1:raise ValueError('Expected exactly one state JSON in this run directory')
    state_path=states[0];before=state_path.read_bytes();state=json.loads(before)
    if state.get('next_action')!='await_hitl_review':raise ValueError('This run is not at the genuine formulation-review pause; no preview generated')
    for key in ('semantic_report','structural_report'):
        if (state.get(key) or {}).get('status')!='PASS':raise ValueError('Existing '+key+' is not PASS; original review gates remain authoritative')
    formulation=state.get('formulation') or {}
    if not formulation:raise ValueError('No active formulation')
    sys.path.insert(0,str(root/'src'))
    from hlrd_safe.hitl.human_readable_formulation import build_human_readable_formulation,build_compact_human_review_formulation
    human=build_human_readable_formulation(formulation,semantic_report=state['semantic_report'],structural_report=state['structural_report'])
    if human.approval_blocked:raise ValueError('Existing deterministic rendering gate blocked; no preview can approve it')
    md=build_compact_human_review_formulation(formulation,semantic_report=state['semantic_report'],structural_report=state['structural_report'],human_result=human)
    body,count=compact_to_tex(md);fid=sha(stable(formulation));binding=sha(before)
    dest=Path(output_root).resolve() if output_root else root.parent/'HLRD_review_previews_54295'
    if dest==run or run in dest.parents:raise ValueError('Preview output must be outside the run directory')
    out=dest/(run.name+'_'+binding[:16]);out.mkdir(parents=True,exist_ok=True)
    marker=out/'preview_manifest.json'
    if marker.exists():
        saved=read(marker)
        if saved.get('state_sha256')!=binding or saved.get('formulation_sha256')!=fid:raise ValueError('Existing preview binding differs')
        if saved.get('status')=='COMPILED':
            if sha((out/'formulation.pdf').read_bytes())!=saved['pdf_sha256']:raise ValueError('PDF hash mismatch')
            if open_view:webbrowser.open((out/'review.html').as_uri())
            return saved
        raise ValueError('Previous compilation unavailable; use a new --output-root to retry without overwriting evidence')
    (out/'formulation_body.tex').write_text(body);(out/'compact_source.md').write_text(md)
    result=compile_local(body,out)
    if before!=state_path.read_bytes():raise ValueError('Run state changed while rendering; do not use this preview')
    result.update(run_id=state.get('run_id',run.name),state_sha256=binding,formulation_sha256=fid,equation_displays=count,presentation_aliases={'piab':'pi a b'},source_unchanged=True,decision_written=False,output_dir=str(out),purpose='presentation_only')
    result_path=run/'run_result.json';details=read(result_path).get('details',{}) if result_path.is_file() else {}
    links=[]
    for key in ('human_review_card_path','full_audit_dossier_path','hitl_decision_template_path'):
        p=Path(details.get(key,''))
        if p.is_file():links.append('<li><a href="'+p.resolve().as_uri()+'">'+html.escape(key)+'</a></li>')
    viewer='<iframe title="Compiled formulation" src="formulation.pdf" style="width:100%;height:85vh;border:1px solid #aaa"></iframe>' if result['status']=='COMPILED' else '<p>Compiled preview unavailable. Use the original dossier.</p>'
    (out/'review.html').write_text('<!doctype html><meta charset="utf-8"><title>M2 formulation review</title><h2>Read-only formulation view</h2><p>Run: '+html.escape(result['run_id'])+'</p><p>Use the existing decision JSON; this page cannot submit approval or feedback. Reopen the viewer after any revision.</p><ul>'+''.join(links)+'</ul>'+viewer)
    marker.write_text(json.dumps(result,indent=2)+'\n')
    if open_view:webbrowser.open((out/'review.html').as_uri())
    return result


# Complete, read-only PDF presentation of the ORIGINAL dossier Markdown.
import textwrap
import platform
import unicodedata

COMPLETE_VERSION = '54295-complete-dossier-v2'


def _plain(value):
    translations = {
        '\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$',
        '#':r'\#','_':r'\_\allowbreak{}','{':r'\{','}':r'\}',
        '~':r'\textasciitilde{}','^':r'\textasciicircum{}',
        '—':'---','–':'--','−':'-', '’':"'",'‘':"'",'“':'``','”':"''",
        '\u00a0':' ', '\u202f':' ', '…':r'\ldots{}','•':r'\textbullet{}',
        '≤':r'\ensuremath{\le}', '≥':r'\ensuremath{\ge}',
        '≠':r'\ensuremath{\ne}', '∈':r'\ensuremath{\in}',
        '∉':r'\ensuremath{\notin}', '∀':r'\ensuremath{\forall}',
        '∑':r'\ensuremath{\sum}', '×':r'\ensuremath{\times}',
        '→':r'\ensuremath{\rightarrow}', '✓':r'\ensuremath{\checkmark}',
        'π':r'\ensuremath{\pi}', 'ρ':r'\ensuremath{\rho}',
        'Σ':r'\ensuremath{\Sigma}',
        'Π':r'\ensuremath{\Pi}', 'α':r'\ensuremath{\alpha}',
        'β':r'\ensuremath{\beta}', 'λ':r'\ensuremath{\lambda}',
        'θ':r'\ensuremath{\theta}', '∅':r'\ensuremath{\emptyset}',
        'ℝ':r'\ensuremath{\mathbb{R}}','ℤ':r'\ensuremath{\mathbb{Z}}',
        '°':r'\ensuremath{^\circ}',
    }
    out=[]
    for c in str(value):
        if c in translations: out.append(translations[c])
        elif ord(c)<128 or '\u00c0'<=c<='\u00ff':out.append(c)
        else:raise ValueError('Unsupported text character '+unicodedata.name(c,'unknown')+'; use original dossier; no source was changed')
    return ''.join(out)


def _safe_math(value):
    # Math comes from the existing deterministic dossier, never an LLM rewrite.
    forbidden = r'\\(?:input|include|write|read|openin|openout|immediate|special|catcode|csname|def|gdef|edef|xdef|let|newcommand|renewcommand|usepackage|documentclass|directlua|includegraphics|url|href)\b'
    if re.search(forbidden,value):raise ValueError('Unsupported command in presentation math')
    return value


def _inline(value):
    value=value.replace('<br>', ' / ').replace('<br/>',' / ')
    pieces=re.split(r'(`[^`\n]*`|\$[^$\n]+\$|\*\*[^*\n]+\*\*)',value)
    result=[]
    for piece in pieces:
        if piece.startswith('`') and piece.endswith('`'):result.append(r'\texttt{'+r'\allowbreak{}'.join(_plain(piece[1:-1][j:j+12]) for j in range(0,len(piece[1:-1]),12))+'}')
        elif piece.startswith('$') and piece.endswith('$'):result.append(_safe_math(piece))
        elif piece.startswith('**') and piece.endswith('**'):result.append(r'\textbf{'+_plain(piece[2:-2])+'}')
        else:result.append(_plain(piece))
    return ''.join(result)


def _literal(lines):
    # Escaped literal text: JSON and LaTeX audit appendices are not executed.
    output=[r'\begingroup\scriptsize\ttfamily\raggedright']
    for line in lines:
        if not line:output.append(r'\vspace{2pt}');continue
        indent=min(len(line)-len(line.lstrip()),20)
        chunks=textwrap.wrap(line.strip(),width=84,break_long_words=True,break_on_hyphens=False,replace_whitespace=False,drop_whitespace=False) or ['']
        for chunk in chunks:
            output.append(r'\noindent\hspace*{'+str(indent*.38)+r'em}'+_plain(chunk)+r'\par')
    output.append(r'\endgroup\medskip')
    return '\n'.join(output)


def dossier_to_tex(markdown):
    lines=markdown.splitlines();out=[];i=0;math_count=0;code_count=0
    while i<len(lines):
        line=lines[i];s=line.strip()
        if s.startswith(('```','~~~')):
            fence=s[:3];block=[];i+=1
            while i<len(lines) and not lines[i].strip().startswith(fence):block.append(lines[i]);i+=1
            if i==len(lines):raise ValueError('Unclosed code fence in original dossier')
            out.append(_literal(block));code_count+=1;i+=1;continue
        if s in (r'\[','$$'):
            end=r'\]' if s==r'\[' else '$$';math=[];i+=1
            while i<len(lines) and lines[i].strip()!=end:math.append(lines[i]);i+=1
            if i==len(lines):raise ValueError('Unclosed math block in original dossier')
            out.extend([r'\[',_safe_math('\n'.join(math)),r'\]']);math_count+=1;i+=1;continue
        if s.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[v.strip() for v in re.split(r'(?<!\\)\|',lines[i].strip().strip('|'))]
                if not all(re.fullmatch(r':?-+:?',c or '') for c in cells):rows.append(cells)
                i+=1
            n=len(rows[0]);
            if n<1 or any(len(row)!=n for row in rows):raise ValueError('Unrecognised Markdown table; use original dossier')
            weights=[1/n]*n
            if n==2:weights=[.42,.58]
            if n==3 and rows[0][0].lower()=='variable':weights=[.13,.2,.67]
            fmt='@{}'+''.join(r'>{\raggedright\arraybackslash}p{\dimexpr '+str(round(w,5))+r'\linewidth-2\tabcolsep\relax}' for w in weights)+'@{}'
            out.extend([r'\begingroup\small',r'\begin{longtable}{'+fmt+'}',r'\hline'])
            out.append(' & '.join(r'\textbf{'+_inline(c)+'}' for c in rows[0])+r' \\\hline\endhead')
            for row in rows[1:]:out.append(' & '.join(_inline(c) for c in row)+r' \\[3pt]')
            out.extend([r'\hline\end{longtable}',r'\endgroup']);continue
        heading=re.match(r'^(#{1,6})\s+(.+)$',s)
        if heading:
            level=len(heading[1]);name=heading[2]
            if level==1 and name=='Appendices':out.append(r'\clearpage')
            command='section' if level<=2 else ('subsection' if level<=4 else 'subsubsection')
            out.append('\\'+command+'*{'+_inline(name)+'}')
            out.append(r'\pdfbookmark['+str(min(level-1,2))+']{'+_plain(name)+'}{section'+str(i)+'}')
        elif not s:out.append(r'\par\smallskip')
        elif s in ('---','***'):out.append(r'\par\noindent\rule{\linewidth}{.3pt}\par')
        elif s.startswith('>'):out.append(r'\noindent '+_inline(s.lstrip('> ').strip())+r'\par')
        elif re.match(r'^[-*]\s+',s):out.append(r'\noindent\textbullet\quad '+_inline(s[2:])+r'\par')
        else:out.append(_inline(line.rstrip())+(r'\par' if line.endswith('  ') else ''))
        i+=1
    return '\n'.join(out)+'\n',{'math_displays':math_count,'literal_appendices':code_count}


COMPLETE_PREAMBLE=r'''\documentclass[11pt,a4paper]{article}
\usepackage[margin=21mm]{geometry}
\usepackage{amsmath,amssymb,array,tabularx,longtable}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[hidelinks,unicode]{hyperref}
\providecommand{\piab}{\pi a b}
\setlength{\parindent}{0pt}
\setlength{\parskip}{2pt}
\setlength{\emergencystretch}{3em}
\allowdisplaybreaks
\begin{document}
{\Large\bfseries Complete human-review dossier}\par
{\small Presentation-only PDF of the original dossier. Decisions and feedback
must be submitted through the existing JSON interface.}\par\medskip
'''


def _compile_complete(body,out):
    engine=compiler_path()
    if not engine:return {'status':'UNAVAILABLE','reason':'Local pdflatex is required; no editor extension is required'}
    tex=COMPLETE_PREAMBLE+body+'\n\\end{document}\n'
    (out/'COMPLETE_DOSSIER.tex').write_text(tex,encoding='utf-8')
    env={**os.environ,'openin_any':'p','openout_any':'p'}
    env['PATH']=str(Path(engine).parent)+os.pathsep+env.get('PATH','')
    with tempfile.TemporaryDirectory(prefix='hlrd_complete_review_') as td:
        work=Path(td);(work/'review.tex').write_text(tex,encoding='utf-8')
        log=[]
        try:
            for _ in range(2):
                process=subprocess.run([engine,'-output-format=pdf','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','review.tex'],cwd=work,env=env,capture_output=True,text=True,timeout=60)
                log.append(process.stdout+process.stderr)
                if process.returncode:break
            (out/'compile_complete.log').write_text('\n'.join(log),encoding='utf-8')
        except subprocess.TimeoutExpired:
            (out/'compile_complete.log').write_text('\n'.join(log)+'\nCompilation timed out.',encoding='utf-8')
            return {'status':'UNAVAILABLE','reason':'Local PDF compilation timed out; original dossier remains unchanged'}
        if process.returncode or not (work/'review.pdf').is_file():return {'status':'UNAVAILABLE','reason':'See compile_complete.log; original review interface remains unchanged'}
        shutil.copyfile(work/'review.pdf',out/'COMPLETE_DOSSIER.pdf')
    return {'status':'COMPILED','pdf_sha256':sha((out/'COMPLETE_DOSSIER.pdf').read_bytes())}


def _run_artifact(run,details,key):
    value=details.get(key)
    if not value:raise ValueError('Missing original '+key+'; no dossier has been invented')
    p=Path(value).resolve()
    if not p.is_file() or run not in p.parents:raise ValueError('Original artifact is missing or outside this run: '+key)
    return p


def complete_bundle(root,run,base):
    root=Path(root).resolve();run=Path(run).resolve();out=Path(base['output_dir']).resolve()
    states=list((run/'state').glob('*.json'))
    if len(states)!=1:raise ValueError('Expected one state JSON')
    statep=states[0];state_bytes=statep.read_bytes();state=json.loads(state_bytes)
    if sha(state_bytes)!=base['state_sha256'] or state.get('next_action')!='await_hitl_review':raise ValueError('Preview is stale or run is not at review')
    rp=run/'run_result.json';rb=rp.read_bytes();details=json.loads(rb).get('details') or {}
    dossier=_run_artifact(run,details,'full_audit_dossier_path')
    card=_run_artifact(run,details,'human_review_card_path')
    template=_run_artifact(run,details,'hitl_decision_template_path')
    protected={p:p.read_bytes() for p in (statep,rp,dossier,card,template)}
    identity={'version':COMPLETE_VERSION,'state_sha256':sha(state_bytes),'formulation_sha256':base['formulation_sha256'],
              'dossier_sha256':sha(protected[dossier]),'review_card_sha256':sha(protected[card]),'template_sha256':sha(protected[template]),
              'viewer_sha256':sha(Path(__file__).read_bytes())}
    token=sha(stable(identity))[:16];target=out/('complete_review_'+token)
    manifest=target/'COMPLETE_MANIFEST.json'
    def unchanged():
        if any(p.read_bytes()!=b for p,b in protected.items()):raise ValueError('Source evidence changed while preparing the review; reopen before reviewing')
    if manifest.is_file():
        cached=read(manifest)
        if cached.get('identity')!=identity:raise ValueError('Existing complete-review identity differs')
        if cached.get('status')!='COMPILED':raise ValueError('Earlier compilation unavailable; preserve it and select a new --output-root for a retry')
        for name,expected in cached['immutable_outputs'].items():
            if sha((target/name).read_bytes())!=expected:raise ValueError('Complete-review file changed: '+name)
        unchanged();return cached
    target.mkdir(parents=True,exist_ok=False)
    (target/'ORIGINAL_DOSSIER.md').write_bytes(protected[dossier]);(target/'ORIGINAL_REVIEW_CARD.md').write_bytes(protected[card])
    (target/'ORIGINAL_DECISION_TEMPLATE.json').write_bytes(protected[template])
    decision=target/'SUBMITTED_DECISION.json'
    with decision.open('xb') as f:f.write(protected[template])
    # The working copy still contains the original undecided template, never a preselected approval.
    try:
        body,counts=dossier_to_tex(protected[dossier].decode('utf-8'))
        status=_compile_complete(body,target)
    except (ValueError,OSError) as exc:
        counts={};status={'status':'UNAVAILABLE','reason':str(exc)}
    unchanged()
    immutable={p.name:sha(p.read_bytes()) for p in target.iterdir() if p.is_file() and p.name not in ('SUBMITTED_DECISION.json','COMPLETE_MANIFEST.json')}
    status.update(identity=identity,run_id=state.get('run_id',run.name),source_unchanged=True,decision_submitted=False,
                  complete_pdf=str(target/'COMPLETE_DOSSIER.pdf') if status['status']=='COMPILED' else None,
                  decision_working_copy=str(decision),original_dossier=str(dossier),output_dir=str(target),immutable_outputs=immutable,**counts)
    manifest.write_text(json.dumps(status,indent=2)+'\n',encoding='utf-8')
    return status


def open_document(path,root):
    path=Path(path).resolve()
    if not path.is_file():raise ValueError('Document not found')
    settings=Path(root)/'outputs/reviewer_preview_54295/presentation_preferences.json'
    app=read(settings).get('macos_app') if settings.is_file() else None
    try:
        if sys.platform=='darwin':
            cmd=['open']+(['-a',app] if app else [])+[str(path)]
            subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=15)
        elif os.name=='nt':os.startfile(str(path))
        elif shutil.which('xdg-open'):subprocess.run(['xdg-open',str(path)],check=True,capture_output=True,text=True,timeout=15)
        else:return {'status':'MANUAL_OPEN_REQUIRED','path':str(path)}
    except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
        return {'status':'MANUAL_OPEN_REQUIRED','path':str(path),'reason':str(exc)}
    return {'status':'OPEN_REQUESTED','path':str(path)}


_formulation_only_render=render

def render(root,run_dir,output_root=None,open_view=False):
    # Never call the old browser opener. The actual workflow/decision handler is untouched.
    base=_formulation_only_render(root,run_dir,output_root,False)
    result=dict(base)
    if base.get('status')!='COMPILED':return result
    try:
        full=complete_bundle(root,run_dir,base)
        result['complete_dossier']=full
        if open_view and full['status']=='COMPILED':result['viewer']=open_document(full['complete_pdf'],root)
        elif full['status']!='COMPILED':print('Complete PDF unavailable; use the original dossier: '+full.get('original_dossier',''))
    except (ValueError,OSError) as exc:
        result['complete_dossier']={'status':'UNAVAILABLE','reason':str(exc)}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--run-dir',type=Path,required=True);p.add_argument('--output-root',type=Path);p.add_argument('--open',action='store_true')
    a=p.parse_args()
    try:print(json.dumps(render(a.root,a.run_dir,a.output_root,a.open),indent=2))
    except Exception as e:raise SystemExit('PREVIEW_UNAVAILABLE: '+str(e)+'; existing M2 gates and decision files unchanged.')

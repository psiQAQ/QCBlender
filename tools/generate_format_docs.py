#!/usr/bin/env python3
"""Generate bilingual format documentation from one JSON source (Python stdlib only)."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import urlparse

BEGIN = '<!-- QCB_FORMATS:BEGIN -->'
END = '<!-- QCB_FORMATS:END -->'
STAGES = ('import', 'parse', 'compute', 'visualize', 'export')
STATES = {'supported', 'conditional', 'unsupported', 'unverified', 'not_applicable'}
GROUPS = ('current', 'specialized', 'conversion', 'output', 'project', 'proposed')
DOMAINS = {'structure', 'wavefunction', 'scalar_field', 'vector_field', 'tensor_field',
           'properties', 'vibrations', 'trajectory', 'topology', 'surface_data', 'archive'}
STORAGES = {'native', 'derived', 'output'}
COPY = {
 'en': {
  'title': 'File formats and scientific data',
  'current': 'Main import formats', 'specialized': 'Dedicated analysis-input profiles',
  'conversion': 'External conversion', 'output': 'Result export', 'project': 'Project persistence',
  'proposed': 'Candidate formats — not implemented',
  'format': 'Format / profile', 'native': 'Data stored in the file',
  'derived': 'Derived fields / results', 'limits': 'Conditions and limitations',
  'quantity': 'Physical quantity / data', 'storage': 'Representation',
  'stages': ['Import', 'Parse', 'Compute', 'Visualize', 'Export'],
  'states': {'supported': 'Implemented', 'conditional': 'Conditional', 'unsupported': 'Not supported', 'unverified': 'Not verified', 'not_applicable': 'Not applicable'},
  'storages': {'native': 'Stored', 'derived': 'Derived', 'output': 'Output'},
  'domains': {'structure': 'Atomic structure', 'wavefunction': 'Wavefunction data', 'scalar_field': '3D scalar field', 'vector_field': '3D vector field', 'tensor_field': 'Tensor / multicomponent field', 'properties': 'Properties / records', 'vibrations': 'Vibrational data', 'trajectory': 'Geometry sequence', 'topology': 'Points / paths / topology', 'surface_data': '2D surface data', 'archive': 'Project state'},
  'legend': '**Bold** means implemented parsing (stored data), computation (derived data), or export (output profiles), within the stated conditions. Plain text means format-carried but unsupported/unverified data. Bold does not imply all pipeline stages, every producer version, or independent scientific validation.',
  'audit': 'Audit baseline', 'audit_note': 'Source review, not a new Blender/scientific runtime qualification. Optional fields depend on the file contents. Pinned local commits and new site routes may not be published yet.',
  'details': 'Full bilingual format reference', 'spec': 'Format reference', 'evidence': 'QCBlender evidence',
  'export_note': 'Export here means the listed result outputs, not rewriting the original input format. “Not verified” does not mean “impossible”. Project persistence is documented separately.',
  'unit': 'Units', 'condition': 'Condition', 'targets': 'Result export targets',
  'sources': 'Source registry and authority', 'source_note': 'Original-manual mirrors and implementation documentation are labeled explicitly. No third-party manual snapshots are redistributed; no byte-level source snapshot hashes are claimed.',
  'roadmap': 'P1/P2/P3 are recommendations from this audit, not accepted milestones or release dates. All candidate importers remain unsupported.',
  'unsupported': 'No direct input support', 'original_export': 'Original-format writing',
  'not_implemented': 'Not implemented in the audited import/export paths', 'profile_specific': 'Profile-specific persistence / output only',
  'priority':'Suggested priority', 'empty':'—',
 },
 'zh': {
  'title': '文件格式与科学数据',
  'current': '主导入格式', 'specialized': '专用分析结果导入协议',
  'conversion': '外部转换路径', 'output': '结果导出', 'project': '工程持久化',
  'proposed': '候选格式：尚未实现',
  'format': '格式／协议', 'native': '文件直接存储的数据',
  'derived': '派生场／结果', 'limits': '条件与限制',
  'quantity': '物理量／数据', 'storage': '表示方式',
  'stages': ['导入', '解析', '计算', '可视化', '导出'],
  'states': {'supported': '已实现', 'conditional': '有条件', 'unsupported': '不支持', 'unverified': '未核实', 'not_applicable': '不适用'},
  'storages': {'native': '直接存储', 'derived': '计算派生', 'output': '输出'},
  'domains': {'structure': '原子结构', 'wavefunction': '波函数数据', 'scalar_field': '三维标量场', 'vector_field': '三维矢量场', 'tensor_field': '张量／多分量场', 'properties': '性质／记录', 'vibrations': '振动数据', 'trajectory': '构型序列', 'topology': '点／路径／拓扑', 'surface_data': '二维表面数据', 'archive': '工程状态'},
  'legend': '**加粗**表示在所述条件下已实现解析（文件数据）、计算（派生数据）或导出（输出协议）；普通字表示格式可承载但未支持或未核实的内容。加粗不代表全部处理阶段、所有生成器版本或独立科研验收均已通过。',
  'audit': '审阅基线', 'audit_note': '本次为源码审阅，不是新的 Blender／科学计算运行验收。可选字段取决于文件内容；固定本地提交和新增网站路由可能尚未发布。',
  'details': '完整中英文格式参考', 'spec': '格式参考', 'evidence': 'QCBlender 证据',
  'export_note': '此处“导出”指列明的结果输出，不是回写原始输入格式。“未核实”不等于“不可能”。工程保存另列说明。',
  'unit': '单位', 'condition': '条件', 'targets': '结果导出目标',
  'sources': '来源与权威性索引', 'source_note': '原厂手册镜像与实现文档均明确标注；不附第三方手册副本，不虚构原件字节快照的哈希值。',
  'roadmap': 'P1/P2/P3 是本次调研的建议优先级，不是已接受的里程碑或发布日期；所有候选导入器均尚未支持。',
  'unsupported': '不直接支持导入', 'original_export': '原格式回写',
  'not_implemented': '在审阅的导入／导出路径中未实现', 'profile_specific': '仅对应协议的保存／输出',
  'priority':'建议优先级', 'empty':'—',
 }
}

def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)

def bilingual(value: Any, location: str) -> None:
    ensure(isinstance(value, dict) and set(value) == {'en', 'zh'}, f'{location}: en/zh required')
    ensure(all(isinstance(x, str) and x.strip() for x in value.values()), f'{location}: empty translation')

def validate(data: dict) -> None:
    ensure(data.get('schema_version') == 1, 'Unsupported schema version')
    ensure(re.fullmatch('[0-9a-f]{40}', data['audit']['commit']) is not None, 'Audit commit must be pinned')
    sources, evidence = data['sources'], data['evidence']
    ensure(sources and evidence, 'Source and evidence registries must be nonempty')
    for rid, record in sources.items():
        ensure(urlparse(record['url']).scheme == 'https', f'{rid}: HTTPS source URL required')
        ensure(record['authority'] and record['access_status'], f'{rid}: missing provenance classification')
    for rid, record in evidence.items():
        ensure('/blob/' + data['audit']['commit'] + '/' in record['url'], f'{rid}: evidence must be commit-pinned')
        ensure(record['runtime_tested_in_this_audit'] is False, f'{rid}: this audit does not certify product runtime tests')
    ids = set()
    for f in data['formats']:
        fid = f['id']
        ensure(re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', fid) is not None and fid not in ids, f'Duplicate/invalid format id: {fid}')
        ids.add(fid)
        ensure(f['group'] in GROUPS, f'{fid}: invalid group')
        for field in ('name', 'notes'):
            bilingual(f[field], f'{fid}.{field}')
        ensure(f['sources'] and set(f['sources']) <= sources.keys(), f'{fid}: unknown/missing source')
        ensure(f['patterns'] and f['capabilities'], f'{fid}: missing patterns/capabilities')
        ensure(f['source_format_export'] in ('not_implemented','profile_specific'), f'{fid}: invalid original-format export policy')
        seen = set()
        for c in f['capabilities']:
            cid=fid+'.'+c['id']
            ensure(c['id'] not in seen and re.fullmatch('[a-z0-9-]+',c['id']) is not None, f'{cid}: duplicate/invalid capability')
            seen.add(c['id'])
            bilingual(c['label'], cid+'.label'); bilingual(c['conditions'], cid+'.conditions')
            ensure(c['domain'] in DOMAINS and c['storage'] in STORAGES, f'{cid}: invalid domain/storage')
            ensure(set(c['stages']) == set(STAGES) and set(c['stages'].values()) <= STATES, f'{cid}: invalid pipeline states')
            ensure(c['sources'] and set(c['sources']) <= sources.keys(), f'{cid}: invalid format sources')
            ensure(set(c['evidence']) <= evidence.keys(), f'{cid}: unknown evidence')
            if any(v in ('supported','conditional') for v in c['stages'].values()):
                ensure(c['evidence'], f'{cid}: positive claims require evidence')
            if c['storage']=='derived':
                ensure(c['stages']['import']=='not_applicable' and c['stages']['parse']=='not_applicable', f'{cid}: derived data cannot be claimed as stored')
            if c['export_targets']:
                ensure(c['stages']['export'] in ('supported','conditional'), f'{cid}: export targets need an enabled export stage')
            if f['group']=='proposed':
                ensure(not any(v in ('supported','conditional') for v in c['stages'].values()), f'{cid}: candidate must not claim support')
        if f['group']=='proposed':
            ensure(f['roadmap']['status']=='proposed' and f['roadmap']['priority'] in ('P1','P2','P3') and f['roadmap']['release'] is None, f'{fid}: unapproved roadmap commitment')
        else:
            ensure(f['roadmap'] is None, f'{fid}: unexpected roadmap')
    ensure(any(f['group']=='current' for f in data['formats']), 'At least one main format is required')

def load(root: Path) -> dict:
    data=json.loads((root/'docs/formats/formats.json').read_text(encoding='utf-8'))
    validate(data)
    return data

def bold(c: dict) -> bool:
    stage={'native':'parse','derived':'compute','output':'export'}[c['storage']]
    return c['stages'][stage] in ('supported','conditional')

def mdesc(value: str) -> str:
    # Escape Markdown control characters in data; retain science unicode.
    return value.replace('\\','\\\\').replace('|','\\|').replace('*','\\*').replace('[','\\[').replace(']','\\]').replace('<','&lt;').replace('>','&gt;').replace('\n',' ')

def quantity(c: dict, lang: str, mode: str='md') -> str:
    text=c['label'][lang]
    if mode=='html':
        text=html.escape(text)
        return f'<strong>{text}</strong>' if bold(c) else text
    text=mdesc(text)
    return f'**{text}**' if bold(c) else text

def primary(f:dict,data:dict) -> str:
    return data['sources'][f['sources'][0]]['url']

def matrix(data:dict, lang:str, group:str) -> str:
    t=COPY[lang]
    if group == 'current':
        labels = ('Atomic structure / wavefunction', '3D field data', 'Properties / trajectories') if lang == 'en' else ('原子结构／波函数', '三维场数据', '性质／构型序列')
        rows = ['| '+ ' | '.join([t['format'], *labels, t['limits']])+' |', '| --- | --- | --- | --- | --- |']
        for f in (f for f in data['formats'] if f['group']==group):
            selected=[c for c in f['capabilities'] if c['summary']]
            structure=[c for c in selected if c['domain'] in ('structure','wavefunction')]
            fields=[c for c in selected if c['domain'] in ('scalar_field','vector_field','tensor_field')]
            other=[c for c in selected if c not in structure and c not in fields]
            fieldtext=[]
            for storage in ('native','derived'):
                values=[quantity(c,lang) for c in fields if c['storage']==storage]
                if values: fieldtext.append(t['storages'][storage]+': '+ '; '.join(values))
            name=mdesc(f['name'][lang])+'<br>'+' / '.join(f'[`{p}`]({primary(f,data)})' for p in f['patterns'])
            cells=[name, '; '.join(quantity(c,lang) for c in structure) or '—', '<br>'.join(fieldtext) or '—', '; '.join(quantity(c,lang) for c in other) or '—', mdesc(f['notes'][lang])]
            rows.append('| '+' | '.join(cells)+' |')
        return '\n'.join(rows)
    rows=[f"| {t['format']} | {t['native']} | {t['derived']} | {t['limits']} |",'| --- | --- | --- | --- |']
    for f in data['formats']:
        if f['group']!=group: continue
        selected=[c for c in f['capabilities'] if c['summary']]
        native='; '.join(quantity(c,lang) for c in selected if c['storage']!='derived') or '—'
        derived='; '.join(quantity(c,lang) for c in selected if c['storage']=='derived') or '—'
        name=f"[{mdesc(f['name'][lang])}]({primary(f,data)})"
        patterns=' / '.join(f'[`{p}`]({primary(f,data)})' for p in f['patterns'])
        note=mdesc(f['notes'][lang])
        if f['roadmap']: note=f"{f['roadmap']['priority']} · "+note
        rows.append(f'| {name}<br>{patterns} | {native} | {derived} | {note} |')
    return '\n'.join(rows)

def readme(data:dict,lang:str) -> str:
    t=COPY[lang]; audit=data['audit']
    url=audit['site']+('en/' if lang=='en' else '')+'formats/'
    lines=[f"## {t['title']}",'',t['legend'],'',
        f"{t['audit']}: [`{audit['commit'][:12]}`]({audit['repository']}/commit/{audit['commit']}) · {audit['date']}. {t['audit_note']}",'',matrix(data,lang,'current'),'',
        f"[{t['details']}]({url})",'']
    lines += [' · '.join(f'[{t[group]}]({url}#group-{group})'
                        for group in ('specialized','conversion','output','project')), '',
              f"### {t['proposed']}", '', t['roadmap'], '']
    candidates=[f for f in data['formats'] if f['group']=='proposed']
    for priority in sorted({f['roadmap']['priority'] for f in candidates}):
        entries=', '.join(f"[{mdesc(f['name'][lang])}]({url}#{f['id']})"
                          for f in candidates if f['roadmap']['priority']==priority)
        lines += [f'- {priority}: {entries}']
    lines += ['']
    return '\n'.join(lines).rstrip()+'\n'

def detail_md(data:dict,lang:str) -> str:
    t=COPY[lang]; a=data['audit']
    lines=[f"# {t['title']}",'',t['legend'],'',t['export_note'],'',f"{t['audit']}: `{a['commit']}` · {a['date']}. {t['audit_note']}",'']
    for group in GROUPS:
        lines += [f"## {t[group]}",'']
        if group=='proposed': lines += [t['roadmap'],'']
        for f in [x for x in data['formats'] if x['group']==group]:
            lines += [f"### {f['name'][lang]} ({f['id']})",'',f"[{', '.join(f['patterns'])}]({primary(f,data)}) · `{f['standardization']}`",'',f['notes'][lang],'',
                      f"{t['original_export']}: {t[f['source_format_export']]}",'',
                      '| '+ ' | '.join([t['quantity'],t['storage']]+t['stages'])+' |',
                      '| '+' | '.join(['---']*7)+' |']
            for c in f['capabilities']:
                row=[quantity(c,lang),t['storages'][c['storage']]]+[t['states'][c['stages'][s]] for s in STAGES]
                lines += ['| '+' | '.join(row)+' |']
            lines += ['']
            for c in f['capabilities']:
                refs=' · '.join(f"[{r}]({data['sources'][r]['url']})" for r in c['sources'])
                evs=' · '.join(f"[{r}]({data['evidence'][r]['url']})" for r in c['evidence']) or '—'
                lines += [f"{quantity(c,lang)} — {t['condition']}: {c['conditions'][lang]} {t['unit']}: `{c['units']}`. {t['spec']}: {refs}. {t['evidence']}: {evs}.",'']
    lines += [f"## {t['sources']}",'',t['source_note'],'']
    for rid,s in data['sources'].items():
        lines += [f"- **{rid}** — [{s['title']}]({s['url']}); `{s['authority']}`; {s['version']}; {s['sections']}. {s['note']}".rstrip()]
    return '\n'.join(lines)+'\n'

def detail_html(data:dict,lang:str) -> str:
    t=COPY[lang]; e=html.escape; a=data['audit']
    legend=e(t['legend']).replace('**Bold**','<strong>Bold</strong>').replace('**加粗**','<strong>加粗</strong>')
    out=[f'<p class="formats-legend">{legend}</p>',f'<p>{e(t["export_note"])}</p>',
        f'<p class="formats-audit">{e(t["audit"])}: <a href="{e(a["repository"]+"/commit/"+a["commit"],quote=True)}"><code>{a["commit"][:12]}</code></a> · {a["date"]}. {e(t["audit_note"])}</p>',
        '<nav class="formats-jumps" aria-label="'+e(t['title'])+'">'+''.join(f'<a href="#group-{g}">{e(t[g])}</a>' for g in GROUPS)+'</nav>']
    for group in GROUPS:
        out += [f'<section id="group-{group}"><h2>{e(t[group])}</h2>']
        if group=='proposed': out += [f'<p>{e(t["roadmap"])}</p>']
        for f in [x for x in data['formats'] if x['group']==group]:
            # Details remain accessible without JavaScript; current formats start open.
            out += [f'<details class="format-card" id="{f["id"]}"'+(' open' if group=='current' else '')+'>',
                    f'<summary>{e(f["name"][lang])}<span>{e(" / ".join(f["patterns"]))}</span></summary>',
                    f'<p>{e(t["spec"])}: '+ ' / '.join(f'<a href="{e(primary(f,data),quote=True)}"><code>{e(p)}</code></a>' for p in f['patterns']) + f' · <code>{e(f["standardization"])}</code></p>',
                    f'<p>{e(f["notes"][lang])}</p>']
            if f['roadmap']: out += [f'<p>{e(t["priority"])}: {f["roadmap"]["priority"]} · {e(t["unsupported"])}</p>']
            out += [f'<p class="formats-subtle">{e(t["original_export"])}: {e(t[f["source_format_export"]])}</p>',
                    '<div class="formats-scroll" role="region" tabindex="0" aria-label="'+e(f['name'][lang])+'"><table><thead><tr>']
            out += [''.join(f'<th scope="col">{e(x)}</th>' for x in [t['quantity'],t['storage']]+t['stages'])+'</tr></thead><tbody>']
            for c in f['capabilities']:
                out += [f'<tr data-capability-id="{f["id"]}.{c["id"]}"><th scope="row">{quantity(c,lang,"html")}<small>{e(t["domains"][c["domain"]])}</small></th><td>{e(t["storages"][c["storage"]])}</td>'+''.join(f'<td>{e(t["states"][c["stages"][s]])}</td>' for s in STAGES)+'</tr>']
            out += ['</tbody></table></div>','<dl class="format-notes">']
            for c in f['capabilities']:
                evs=' · '.join(f'<a href="{e(data["evidence"][r]["url"],quote=True)}">{e(r)}</a>' for r in c['evidence']) or '—'
                refs=' · '.join(f'<a href="#source-{e(r)}">{e(r)}</a>' for r in c['sources'])
                targets=('; '+e(t['targets'])+': '+e(', '.join(c['export_targets']))) if c['export_targets'] else ''
                # A dt is never bolded just for presentation: it follows support semantics.
                out += [f'<dt>{quantity(c,lang,"html")}</dt><dd>{e(c["conditions"][lang])} <span>{e(t["unit"])}: <code>{e(c["units"])}</code>{targets}.</span><br>{e(t["spec"])}: {refs}. {e(t["evidence"])}: {evs}.</dd>']
            out += ['</dl></details>']
        out += ['</section>']
    out += [f'<section id="source-registry"><h2>{e(t["sources"])}</h2><p>{e(t["source_note"])}</p><ol>']
    for rid,s in data['sources'].items():
        out += [f'<li id="source-{rid}"><a href="{e(s["url"],quote=True)}">{e(s["title"])}</a> — <code>{e(s["authority"])}</code>; {e(s["version"])}; {e(s["sections"])}. {e(s["note"])}</li>']
    out += ['</ol></section>']
    return '\n'.join(out)+'\n'

def replace_block(text:str, fragment:str, *, initialize:bool=False) -> str:
    nbegin,nend=text.count(BEGIN),text.count(END)
    if (nbegin,nend)==(0,0):
        ensure(initialize, 'README markers missing; add them at the desired location or explicitly use --init-readme-blocks')
        return text.rstrip()+'\n\n'+BEGIN+'\n'+fragment.rstrip()+'\n'+END+'\n'
    ensure((nbegin,nend)==(1,1) and text.index(BEGIN)<text.index(END), 'README markers are duplicated, partial, or out of order')
    start=text.index(BEGIN)+len(BEGIN); end=text.index(END)
    return text[:start]+'\n'+fragment.rstrip()+'\n'+text[end:]

def outputs(data:dict,root:Path) -> dict[str,str]:
    result={}
    css=(root/'website/src/styles/formats.css').read_text(encoding='utf-8')
    for lang in ('en','zh'):
        body=detail_html(data,lang)
        result[f'docs/formats/generated/README.{lang}.md']=readme(data,lang)
        result[f'docs/formats/generated/FORMATS.{lang}.md']=detail_md(data,lang)
        result[f'website/src/data/formats.{lang}.html']=body
        previewname='en.html' if lang=='en' else 'index.html'
        other='index.html' if lang=='en' else 'en.html'
        result[f'format-support-preview/{previewname}']=f'<!doctype html>\n<html lang="{"en" if lang=="en" else "zh-CN"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{COPY[lang]["title"]} — QCBlender</title><style>{css}</style></head><body class="format-preview"><main class="formats-page"><header><a href="{other}">{"简体中文" if lang=="en" else "English"}</a><h1>{COPY[lang]["title"]}</h1></header>{body}</main></body></html>\n'
    return result

def main(argv:list[str]|None=None) -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--check',action='store_true',help='Fail on stale generated outputs; never write')
    p.add_argument('--sync-readmes',action='store_true',help='Update only the two explicit README marker blocks')
    p.add_argument('--init-readme-blocks',action='store_true',help='Explicitly append missing README blocks (implies --sync-readmes)')
    p.add_argument('--check-readmes',action='store_true',help='Check README blocks without writing')
    args=p.parse_args(argv); root=args.root.resolve()
    if args.check_readmes: args.check=True
    if args.check and (args.sync_readmes or args.init_readme_blocks): p.error('--check cannot be combined with write flags')
    try:
        data=load(root); generated=outputs(data,root)
        readme_writes={}
        if args.sync_readmes or args.init_readme_blocks or args.check_readmes:
            # Preflight both README files before writing either one.
            for filename,lang in (('README.md','en'),('README_zh.md','zh')):
                file=root/filename
                text=file.read_bytes().decode('utf-8')
                newline='\r\n' if '\r\n' in text else '\n'
                replaced=replace_block(text.replace('\r\n','\n'),readme(data,lang),initialize=args.init_readme_blocks)
                readme_writes[filename]=replaced.replace('\n',newline)
        stale=[]
        for rel,text in generated.items():
            target=root/rel
            old=target.read_text(encoding='utf-8') if target.exists() else None
            if old!=text:
                if args.check: stale.append(rel)
                else:
                    target.parent.mkdir(parents=True,exist_ok=True); target.write_text(text,encoding='utf-8',newline='\n')
        for rel,text in readme_writes.items():
            target=root/rel
            if target.read_bytes()!=text.encode('utf-8'):
                if args.check_readmes or args.check: stale.append(rel)
                else: target.write_bytes(text.encode('utf-8'))
        if stale:
            print('Stale generated files:\n'+'\n'.join(stale),file=sys.stderr); return 1
        print(f'OK: {len(data["formats"])} profiles, {sum(len(f["capabilities"]) for f in data["formats"])} capabilities; {len(generated)} deterministic generated files.')
        return 0
    except (OSError,ValueError,KeyError,TypeError) as error:
        print('Format documentation error: '+str(error),file=sys.stderr); return 2

if __name__=='__main__':
    raise SystemExit(main())

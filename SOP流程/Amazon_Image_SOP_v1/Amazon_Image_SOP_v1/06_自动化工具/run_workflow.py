#!/usr/bin/env python3
"""Compile an image job offline. Python 3.10+, standard library only.
No network, no paid model calls, no Amazon upload. Outputs are drafts.
"""
from pathlib import Path
import argparse, csv, hashlib, html, json, re, sys, datetime

ROOT = Path(__file__).resolve().parent.parent
SLOTS = ['MAIN','PT01','PT02','PT03','PT04','PT05','PT06']
TEMPLATES = dict(zip(SLOTS,['01_MAIN.svg','02_BENEFIT.svg','03_CONTENTS.svg','04_DIMENSIONS.svg','05_DETAILS.svg','06_LIFESTYLE.svg','07_HOWTO.svg']))
ENGINE_VERSION = '1.0'

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def resolve(base, raw):
    p = Path(raw)
    return p.resolve() if p.is_absolute() else (base/p).resolve()

def validate(job, base):
    errors=[]
    for key in ['task_id','shop_id','marketplace','language','seller_sku','category','product_name','version','product_version','brief_version','reviewer']:
        if not isinstance(job.get(key),str) or not job[key].strip():errors.append(f'{key}: 必须填写非空文本')
    if not isinstance(job.get('demo_mode'),bool):errors.append('demo_mode: 必须为 true 或 false')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',str(job.get('task_id',''))):errors.append('task_id: 仅使用英文字母、数字、下划线或短横线')
    facts=job.get('facts',{})
    if not isinstance(facts,dict):facts={};errors.append('facts: 必须为对象')
    bom=facts.get('bom',[])
    if not isinstance(bom,list) or not bom:errors.append('facts.bom: 必须提供真实组件清单');bom=[]
    for i,item in enumerate(bom):
        if not isinstance(item,dict) or not item.get('name') or type(item.get('quantity')) is not int or item['quantity']<=0:errors.append(f'facts.bom[{i}]: 名称与正整数数量必填')
    if not facts.get('colors'):errors.append('facts.colors: 必须填写产品颜色')
    evidence=job.get('evidence',[])
    assets=job.get('assets',[])
    claims=job.get('approved_claims',[])
    for key,rows in [('evidence',evidence),('assets',assets),('approved_claims',claims)]:
        if not isinstance(rows,list) or not rows:errors.append(f'{key}: 必须为非空列表')
        elif any(not isinstance(x,dict) for x in rows):errors.append(f'{key}: 每行必须为对象')
    if errors:return errors
    ids={}
    for key,rows in [('evidence',evidence),('assets',assets),('approved_claims',claims)]:
        vals=[x.get('id') for x in rows]
        if any(not isinstance(x,str) or not x.strip() for x in vals):errors.append(f'{key}: 每行需要非空ID')
        elif len(vals)!=len(set(vals)):errors.append(f'{key}: ID重复')
        ids[key]=set(x for x in vals if isinstance(x,str))
    if ids['evidence'] & ids['assets']:errors.append('evidence 与 assets 必须使用不同ID')
    for kind,rows in [('evidence',evidence),('assets',assets)]:
        for row in rows:
            raw=row.get('path','')
            if not raw or not isinstance(raw,str) or not resolve(base,raw).is_file():errors.append(f'{kind}.{row.get("id")}.path: 文件不存在')
    for row in claims:
        if not row.get('text') or not row.get('evidence_ids'):errors.append(f'claim {row.get("id")}: 文字和证据必填')
        for eid in row.get('evidence_ids',[]):
            if eid not in ids['evidence']:errors.append(f'claim {row.get("id")}: 无效证据 {eid}')
    dims=facts.get('dimensions',[])
    if not isinstance(dims,list) or not dims:errors.append('facts.dimensions: 本七图配置包含尺寸图，需提供尺寸');dims=[]
    for dim in dims:
        if not isinstance(dim,dict):errors.append('facts.dimensions: 每行必须为对象');continue
        values=dim.get('values',[])
        if not dim.get('label') or dim.get('unit') not in ['cm','mm','in'] or not values or any(type(v) not in [int,float] or v<=0 for v in values):errors.append('facts.dimensions: 对象、正数尺寸和单位必填')
        if dim.get('evidence_id') not in ids['evidence']:errors.append('facts.dimensions: 证据ID无效')
    images=job.get('images',[])
    if not isinstance(images,list) or any(not isinstance(i,dict) for i in images):return errors+['images: 必须为对象列表']
    slots=[i.get('slot') for i in images]
    if len(slots)!=7 or set(slots)!=set(SLOTS):errors.append('images: 需要MAIN和PT01至PT06各一条，不能重复')
    for im in images:
        slot=im.get('slot')
        if not im.get('goal'):errors.append(f'{slot}: goal必填')
        if not im.get('asset_ids'):errors.append(f'{slot}: 至少引用一项真实素材')
        for aid in im.get('asset_ids',[]):
            if aid not in ids['assets']:errors.append(f'{slot}: 无效素材 {aid}')
        for cid in im.get('claim_ids',[]):
            if cid not in ids['approved_claims']:errors.append(f'{slot}: 无效声明 {cid}')
        if slot=='MAIN' and (im.get('headline') or im.get('body')):errors.append('MAIN: 不得含叠加文案')
        if slot!='MAIN' and (im.get('headline') or im.get('body')) and not im.get('claim_ids'):errors.append(f'{slot}: 上图文案需引用批准声明')
    if not job['demo_mode']:
        if job.get('rights_status') not in ['OWNED','LICENSED']:errors.append('rights_status: 真实任务必须确认素材权利')
        review=job.get('rule_review',{})
        if review.get('confirmed') is not True or not review.get('source_url') or not review.get('date'):errors.append('rule_review: 真实任务必须记录规则链接、日期并确认')
        for row in evidence+assets:
            if row.get('demo_only') is not False:errors.append(f'{row.get("id")}: 真实任务不得使用演示素材或未确认标记')
    return errors

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--job',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();job_path=Path(a.job).resolve();base=job_path.parent
    try:
        job=json.loads(job_path.read_text(encoding='utf-8-sig'))
        if not isinstance(job,dict):raise ValueError('任务顶层必须为对象')
        errors=validate(job,base)
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:
        print(json.dumps({'status':'INVALID_INPUT','errors':[str(e)]},ensure_ascii=False));return 2
    if errors:
        print(json.dumps({'status':'INVALID_INPUT','errors':errors},ensure_ascii=False,indent=2));return 2
    refs={}
    for row in job['evidence']+job['assets']:
        refs[row['id']]={'path':row['path'],'sha256':digest(resolve(base,row['path']))}
    template_hashes={slot:digest(ROOT/'05_图片版式'/name) for slot,name in TEMPLATES.items()}
    prompt_hash=digest(ROOT/'04_提示词/提示词库.md')
    packed={'job':job,'sources':refs,'templates':template_hashes,'prompt_hash':prompt_hash,'engine_version':ENGINE_VERSION}
    job_hash=hashlib.sha256(json.dumps(packed,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    target=Path(a.out).resolve()/(job['task_id']+'_'+job_hash[:12])
    done=target/'compile_manifest.json'
    if done.is_file():
        old=json.loads(done.read_text(encoding='utf-8'))
        outputs=old.get('outputs',{})
        intact=bool(outputs) and all((target/k).is_file() and digest(target/k)==v for k,v in outputs.items())
        if old.get('job_hash')==job_hash and intact:
            print(json.dumps({'status':'REUSED','directory':str(target),'job_hash':job_hash},ensure_ascii=False));return 0
        print(json.dumps({'status':'OUTPUT_CHANGED','error':'已编译文件缺失或被改动。保留原目录，选择新的输出目录重新编译。'},ensure_ascii=False));return 2
    target.mkdir(parents=True,exist_ok=True);(target/'prompts').mkdir(exist_ok=True)
    claims={i['id']:i for i in job['approved_claims']};rows=[];cards=[]
    for im in job['images']:
        slot=im['slot'];used=[claims[x] for x in im.get('claim_ids',[])]
        instruction={'slot':slot,'marketplace':job['marketplace'],'language':job['language'],'product_name':job['product_name'],'facts':job['facts'],'approved_claims':used,'goal':im['goal'],'headline':im.get('headline',''),'body':im.get('body',''),'assets':[{**refs[x],'id':x} for x in im['asset_ids']],'template':TEMPLATES[slot],'notes':im.get('notes',''),'prohibited_claims':job.get('prohibited_claims',[])}
        ptype='P03A' if slot=='MAIN' else ('P03C' if slot=='PT05' else 'P03B')
        txt=f'# {slot} 单图任务\n\n状态：DRAFT；提示词模板：{ptype}；任务指纹：{job_hash}\n\n'
        txt+='将下面数据与提示词库对应段落一起使用。附加真实素材文件；不能只传路径文字。最终文字由模板排版。\n\n'
        txt+='```json\n'+json.dumps(instruction,ensure_ascii=False,indent=2)+'\n```\n'
        if job['demo_mode']:txt+='\n演示数据与示意图，禁止发布。\n'
        (target/'prompts'/f'{slot}.md').write_text(txt,encoding='utf-8')
        rows.append([slot,'PENDING','','','','','',''])
        esc=lambda x:html.escape(str(x))
        cards.append(f'<article><small>{esc(slot)}</small><h2>{esc(im["goal"])}</h2><p>{esc(im.get("headline","无叠加标题"))}</p><p>{esc(im.get("body",""))}</p><p class="muted">模板 {esc(TEMPLATES[slot])}<br>素材 {esc(", ".join(im["asset_ids"]))}<br>声明 {esc(", ".join(im.get("claim_ids",[])))}</p></article>')
    with (target/'qa_queue.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['slot','status','candidate_file','version','issue','reviewer','reviewed_at','evidence']);w.writerows(rows)
    review={'job_hash':job_hash,'reviewer':'','reviewed_at':'','images':[{'slot':s,'status':'PENDING','approved_version':job['version'],'file':'','sha256':'','checks':{k:'PENDING' for k in ['identity','facts','rights','platform','visual']}} for s in SLOTS]}
    (target/'release_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
    (target/'job_snapshot.json').write_text(json.dumps(packed,ensure_ascii=False,indent=2),encoding='utf-8')
    title='演示图需预览 禁止发布' if job['demo_mode'] else '图需预览 待制作与审核'
    doc='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'+title+'</title><style>body{font:16px system-ui,sans-serif;margin:36px;background:#f4f6f8;color:#23364a}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px}article{background:white;padding:24px;border:1px solid #d8e0e8;border-radius:10px}small,.muted{color:#667a8c}h2{font-size:20px}</style><h1>'+title+'</h1><p>'+html.escape(job['task_id'])+' · '+html.escape(job['seller_sku'])+'</p><main>'+''.join(cards)+'</main></html>'
    (target/'storyboard.html').write_text(doc,encoding='utf-8')
    # Mutable human review files are intentionally excluded from cache integrity.
    immutable=[target/'job_snapshot.json',target/'storyboard.html']+sorted((target/'prompts').glob('*.md'))
    manifest={'status':'COMPILED_DRAFT','job_hash':job_hash,'demo_mode':job['demo_mode'],'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'outputs':{str(p.relative_to(target)):digest(p) for p in immutable}}
    done.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':'COMPILED_DRAFT','directory':str(target),'images':7,'demo_mode':job['demo_mode']},ensure_ascii=False));return 0

if __name__=='__main__':sys.exit(main())

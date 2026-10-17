#!/usr/bin/env python3
"""Validate human-reviewed release records locally. Does not inspect pixels or upload."""
from pathlib import Path
import argparse, datetime, hashlib, json, sys

SLOTS=['MAIN','PT01','PT02','PT03','PT04','PT05','PT06']
CHECKS=['identity','facts','rights','platform','visual']

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--review',required=True);a=ap.parse_args()
    rp=Path(a.review).resolve();base=rp.parent;errors=[];files=[]
    destination=base/'publish_manifest.json'
    try:
        review=json.loads(rp.read_text(encoding='utf-8-sig'))
        packed=json.loads((base/'job_snapshot.json').read_text(encoding='utf-8'));job=packed['job']
        job_hash=hashlib.sha256(json.dumps(packed,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        if job.get('demo_mode') is not False:errors.append('DEMO_BLOCKED: 演示任务禁止发布')
        if review.get('job_hash')!=job_hash:errors.append('任务指纹不匹配')
        if not isinstance(review.get('reviewer'),str) or not review['reviewer'].strip():errors.append('审核人必填')
        try:datetime.datetime.fromisoformat(review.get('reviewed_at',''))
        except (ValueError,TypeError):errors.append('审核时间需为ISO日期或日期时间')
        if not job.get('asin'):errors.append('发布前必须填写目标子ASIN并重新编译')
        items=review.get('images',[])
        if len(items)!=7 or {x.get('slot') for x in items}!=set(SLOTS):errors.append('必需图位缺失或重复')
        for row in items:
            slot=row.get('slot','?')
            if row.get('status')!='APPROVED':errors.append(f'{slot}: 未获批准')
            if row.get('approved_version')!=job.get('version'):errors.append(f'{slot}: 版本不匹配')
            if any(row.get('checks',{}).get(k)!='PASS' for k in CHECKS):errors.append(f'{slot}: 五项人工检查未全部通过')
            raw=row.get('file','');path=Path(raw)
            path=path if path.is_absolute() else base/path
            if not raw or not path.is_file():errors.append(f'{slot}: 文件不存在');continue
            if path.suffix.lower() not in ['.jpg','.jpeg','.png']:errors.append(f'{slot}: 本模板发布清单只接受JPEG或PNG');continue
            data=path.read_bytes()
            valid=(path.suffix.lower()=='.png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or (path.suffix.lower() in ['.jpg','.jpeg'] and data.startswith(b'\xff\xd8\xff'))
            if not valid:errors.append(f'{slot}: 文件扩展名与文件头不符');continue
            sha=hashlib.sha256(data).hexdigest()
            if row.get('sha256')!=sha:errors.append(f'{slot}: 文件哈希未填写或已变化')
            files.append({'slot':slot,'file':str(path.resolve()),'sha256':sha})
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:errors.append(str(e))
    if errors:
        if destination.exists():destination.unlink() # remove only the derived stale manifest
        print(json.dumps({'status':'BLOCKED','errors':errors},ensure_ascii=False,indent=2));return 2
    manifest={'status':'READY_FOR_MANUAL_UPLOAD','shop_id':job['shop_id'],'marketplace':job['marketplace'],'seller_sku':job['seller_sku'],'asin':job['asin'],'job_hash':job_hash,'reviewer':review['reviewer'],'reviewed_at':review['reviewed_at'],'images':files,'note':'仅完成本地记录检查，未验证像素内容、未上传、未确认前台展示'}
    destination.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':'READY_FOR_MANUAL_UPLOAD','manifest':str(destination)},ensure_ascii=False));return 0

if __name__=='__main__':sys.exit(main())

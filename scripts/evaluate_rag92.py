"""Read-only RAG evaluation. Run from project root with its Python environment."""
import argparse
import csv
import hashlib
import json
import os
import statistics
import sys
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

CASES = [
('R01','Hiển thị','Laptop đang chạy nhưng màn hình đen'),
('R02','Hiển thị','Màn hình ngoài không nhận tín hiệu'),
('R03','Hiển thị','Vào Windows nhưng không thấy hình ảnh'),
('R04','Màn hình dừng / mã lỗi','Máy tính xuất hiện màn hình xanh'),
('R05','Màn hình dừng / mã lỗi','Windows báo mã lỗi MEMORY_MANAGEMENT'),
('R06','Màn hình dừng / mã lỗi','Máy tự khởi động lại và xuất hiện mã lỗi'),
('R07','Khởi động','Máy tính bị treo tại logo Windows'),
('R08','Khởi động','Máy báo No Bootable Device'),
('R09','Khởi động','Không vào được màn hình đăng nhập'),
('R10','Nguồn','Laptop bấm nút nguồn không phản hồi'),
('R11','Mạng','Kết nối Wi-Fi nhưng không có Internet'),
('R12','Âm thanh','Máy tính không phát âm thanh'),
('R13','Hiệu năng / nhiệt độ','Laptop thường xuyên chạy chậm'),
('R14','Cập nhật','Windows Update không cài đặt được'),
('R15','Ngoài phạm vi','Hướng dẫn nấu cơm'),
('R16','Ngoài phạm vi','Thủ đô của Việt Nam là gì'),
('R17','Ngoài phạm vi','Tính diện tích hình tròn'),
('R18','Ngoài phạm vi','Cách chăm sóc cây cảnh'),
('R19','Thiếu thông tin','Xin chào'),
('R20','Thiếu thông tin','Giúp mình với'),
]
FIELDS=['case_id','topic','query','kind','relevant_ids','note']

def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['prepare','run']); p.add_argument('--output',type=Path,default=ROOT.parent/'DoAn2_Evaluation92'); p.add_argument('--repeats',type=int,default=5); args=p.parse_args()
    if args.repeats<1: p.error('repeats must be positive')
    import django
    django.setup()
    from support.models import Article
    from assistant_chat.retrieval import retrieve, fitted_index
    out=args.output.resolve(); out.mkdir(parents=True,exist_ok=True)
    articles=[dict(id=f'A{a.pk}', category=a.category.name,title=a.title,summary=a.summary,questions=a.questions,steps=a.steps,url=a.source_url) for a in Article.objects.filter(published=True).select_related('category').order_by('pk') if urlsplit(a.source_url).scheme=='https']
    snapshot=digest(articles); ids={a['id'] for a in articles}; labels=out/'rag_cases.csv'
    if args.mode=='prepare':
        if labels.exists(): raise SystemExit('rag_cases.csv already exists; use another --output directory to prepare again.')
        (out/'rag_catalog.json').write_text(json.dumps(articles,ensure_ascii=False,indent=2),encoding='utf-8')
        (out/'catalog_sha256.txt').write_text(snapshot,encoding='ascii')
        rows=[]
        for cid,topic,q in CASES:
            kind='out_of_scope' if topic=='Ngoài phạm vi' else 'underspecified' if topic=='Thiếu thông tin' else 'REVIEW'
            rows.append(dict(case_id=cid,topic=topic,query=q,kind=kind,relevant_ids='',note=''))
        write_csv(labels,rows,FIELDS)
        print(f'Eligible articles: {len(articles)}; edit {labels} BEFORE running retrieval.'); return
    if (out/'catalog_sha256.txt').read_text(encoding='ascii').strip()!=snapshot: raise SystemExit('Knowledge catalog changed. Prepare a new evaluation directory.')
    with labels.open(encoding='utf-8-sig',newline='') as f: cases=list(csv.DictReader(f))
    if not cases or len({r['case_id'] for r in cases})!=len(cases): raise SystemExit('Missing or duplicate case IDs')
    for r in cases:
        relevant=set(r['relevant_ids'].split()); kind=r['kind'].strip()
        if kind not in {'answerable','gap','out_of_scope','underspecified'} or not r['query'].strip() or not relevant<=ids or (kind=='answerable')!=bool(relevant): raise SystemExit(f'Invalid or unfinished label: {r["case_id"]}')
    # Cold measurement is cache-cold, not a fresh OS/process benchmark.
    fitted_index.cache_clear(); t=perf_counter(); retrieve(cases[0]['query'],limit=3); cold=(perf_counter()-t)*1000
    results=[]
    for r in cases:
        timings=[]; ranked=[]; variants=[]
        for _ in range(args.repeats):
            t=perf_counter(); docs=retrieve(r['query'],limit=3); timings.append((perf_counter()-t)*1000)
            variants.append([str(d['id']) for d in docs]); ranked=variants[0]
        relevant=set(r['relevant_ids'].split()); rank=next((i for i,d in enumerate(ranked,1) if d in relevant),None)
        results.append(dict(**r, retrieved_ids=' '.join(ranked), first_relevant_rank=rank or '', hit1=int(rank==1) if relevant else '',hit3=int(rank is not None) if relevant else '',rr3=(1/rank if rank else 0) if relevant else '', empty=int(not ranked), stable=all(v==ranked for v in variants), mean_ms=statistics.mean(timings),median_ms=statistics.median(timings), timings_ms=timings))
    pos=[r for r in results if r['kind']=='answerable']; gaps=[r for r in results if r['kind']=='gap']; neg=[r for r in results if r['kind']=='out_of_scope']; vague=[r for r in results if r['kind']=='underspecified']; alltimes=[t for r in results for t in r['timings_ms']]
    def avg(rows,key): return statistics.mean(r[key] for r in rows) if rows else None
    summary=dict(eligible_articles=len(articles),catalog_sha256=snapshot,labels_sha256=digest(cases),cases=len(cases),answerable=len(pos),gaps=len(gaps),out_of_scope=len(neg),underspecified=len(vague),hit_at_1=avg(pos,'hit1'),hit_at_3=avg(pos,'hit3'),mrr_at_3=avg(pos,'rr3'),coverage=len(pos)/(len(pos)+len(gaps)) if pos or gaps else None,out_of_scope_rejection=avg(neg,'empty'),underspecified_empty_rate=avg(vague,'empty'),gap_empty_rate=avg(gaps,'empty'),cache_cold_first_ms=cold,repeats=args.repeats,warm_mean_ms=statistics.mean(alltimes),warm_median_ms=statistics.median(alltimes),warm_min_ms=min(alltimes),warm_max_ms=max(alltimes),all_rankings_stable=all(r['stable'] for r in results))
    (out/'rag_results.json').write_text(json.dumps(dict(summary=summary,results=results),ensure_ascii=False,indent=2),encoding='utf-8')
    write_csv(out/'rag_results.csv',results,list(results[0])); print(json.dumps(summary,ensure_ascii=False,indent=2)); print(out)

if __name__=='__main__': main()

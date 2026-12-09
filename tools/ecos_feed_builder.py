#!/usr/bin/env python3
"""ECOS -> credential-free read-only snapshot. Run only in GitHub Actions."""
import os,sys,json,re,datetime as dt,urllib.request,urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SPECS=json.loads((ROOT/'AUDIT/V244_ECOS_SOURCE_CATALOG.json').read_text(encoding='utf-8'))['series_metadata']
SECRET=os.environ.get('ECOS_API_KEY','')
class DataError(Exception): pass

def query(spec,now):
    if not re.fullmatch(r'[a-zA-Z0-9_-]{8,128}',SECRET): raise DataError('ECOS_API_KEY missing or invalid')
    cycle=spec['cycle']
    start=(now-dt.timedelta(days=430)).strftime('%Y%m%d') if cycle=='D' else f'{now.year-4}01'
    end=now.strftime('%Y%m%d') if cycle=='D' else now.strftime('%Y%m')
    parts=['StatisticSearch',SECRET,'json','kr','1','900',spec['table'],cycle,start,end,spec['item']]
    url='https://ecos.bok.or.kr/api/'+'/'.join(urllib.parse.quote(str(x),safe='') for x in parts)
    try:
        req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'SNOWBALL-ECOS-feed/1.0'})
        with urllib.request.urlopen(req,timeout=30) as resp:
            if resp.status!=200 or resp.geturl()!=url: raise DataError('HTTP response/redirect rejected')
            body=resp.read(3000001)
        if len(body)>3000000: raise DataError('response too large')
        doc=json.loads(body)
    except Exception as ex:
        raise DataError('ECOS request failed ('+type(ex).__name__+')') from None
    block=doc.get('StatisticSearch') if isinstance(doc,dict) else None
    if not isinstance(block,dict) or not isinstance(block.get('row'),list): raise DataError('missing StatisticSearch.row')
    values={};dims={};rejected=0
    for row in block['row']:
        if not isinstance(row,dict) or str(row.get('STAT_CODE',''))!=spec['table'] or str(row.get('ITEM_CODE1',''))!=spec['item']:
            rejected+=1;continue
        period=str(row.get('TIME',''));raw=str(row.get('DATA_VALUE','')).replace(',','').strip()
        if not re.fullmatch(r'20\\d{6}' if cycle=='D' else r'20\\d{4}',period): rejected+=1;continue
        try:value=float(raw)
        except (ValueError,TypeError): rejected+=1;continue
        unit=re.sub(r'\\s+','',str(row.get('UNIT_NAME','')))
        if unit!=re.sub(r'\\s+','',spec['unit']) or not -1e16<value<1e16: rejected+=1;continue
        dimension=tuple(str(row.get('ITEM_CODE'+str(i),'') or '') for i in (2,3,4))
        if period in values:
            if dimension!=dims[period] or value!=values[period]: raise DataError('duplicate period/multi-dimension ambiguity')
            continue
        values[period]=value;dims[period]=dimension
    if len(values)<(10 if cycle=='D' else 13): raise DataError('insufficient validated history')
    periods=sorted(values)
    if len({dims[p] for p in periods})!=1: raise DataError('dimension changed through history')
    latest=periods[-1]
    observed=dt.datetime.strptime(latest,'%Y%m%d' if cycle=='D' else '%Y%m').date()
    max_age=160 if cycle=='D' and spec['table']=='722Y001' else (12 if cycle=='D' else (150 if spec['item']=='US' else 105))
    if observed>now+dt.timedelta(days=1) or (now-observed).days>max_age: raise DataError('latest observation stale')
    return {'name':spec['name'],'table':spec['table'],'item':spec['item'],'cycle':cycle,'unit':spec['unit'],
            'latest':latest,'value':values[latest],'history':[[p,values[p]] for p in periods[-440:]],'status':'observed_not_auto_approved'}

def produce(now=None,fetch=query):
    now=now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    rows={};errors={}
    for sid,spec in SPECS.items():
        try: rows[sid]=fetch(spec,now)
        except Exception as ex: errors[sid]=str(ex)[:90] if isinstance(ex,DataError) else type(ex).__name__
        print(sid+': '+('ok' if sid in rows else 'unavailable'))
    if len(rows)<8 or not {'kr_treasury_3y_d','kr_base_d','kr_cpi_m'}.issubset(rows):
        raise DataError('publication gate: insufficient validated coverage')
    extras={'fx_d','customer_deposit_m','credit_balance_m'}
    approved={x.strip() for x in os.environ.get('ECOS_15_PUBLIC_APPROVED_IDS','').split(',') if x.strip()}
    if not approved.issubset(extras): raise DataError('publication gate: unrecognized source approval')
    staged=('kr_base_d','kr_treasury_3y_d','kr_cpi_m','ppi_m','exports_m')+tuple(sorted(approved))
    published={sid:rows[sid] for sid in staged if sid in rows}
    if len(published)!=len(staged): raise DataError('publication gate: staged series incomplete')
    return {'schema':'NT_ECOS_LIVE_V245','generatedAt':dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00','Z'),
            'provider':'한국은행 ECOS','sourceCount':len(published),'collectedSourceCount':len(rows),
            'expectedSourceCount':len(SPECS),'displayIndicatorsPreserved':54,'sources':published,
            'policy':'five staged sources only; additional series require documented source-specific redistribution approval'}

def main():
    if not SECRET: print('ECOS_API_KEY secret missing'); return 2
    try: data=produce()
    except DataError as ex: print('No publication: '+str(ex)); return 2
    out=ROOT/'site/ecos/feed.json';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\\n',encoding='utf-8')
    (ROOT/'site/index.html').write_text('<!doctype html><meta charset="utf-8"><title>SNOWBALL ECOS read-only feed</title><p>Public, credential-free observations only.</p>',encoding='utf-8')
    print('PASS validated ECOS feed; API credential not included in output')
    return 0
if __name__=='__main__': raise SystemExit(main())

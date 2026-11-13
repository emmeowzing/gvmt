"""Conservative organization-committee campaign-finance / roll-call temporal join.
No name, employer, party, donation-to-vote causality or private-person inference.
"""
from __future__ import annotations
import argparse,csv,gzip,json,re,hashlib
from pathlib import Path
from datetime import date
from decimal import Decimal,InvalidOperation
from collections import defaultdict,Counter

def read(path):
    opener=gzip.open if str(path).endswith('.gz') else open
    with opener(path,'rt',newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(path,rows,fields=None):
    if not fields and not rows:return
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def day(value):return date.fromisoformat(value)
def contains(row,when):
    """Explicit half-open validity intervals; missing ends are not guessed open."""
    try:return day(row['valid_from'])<=when<day(row['valid_to'])
    except (ValueError,KeyError,TypeError):return False

def approved_bridge(row):
    return row.get('match_method') in {'official_exact_id','documented_exact_id'} and bool(row.get('source_url')) and row.get('verification_status')=='verified'

def prepare_transactions(rows):
    """Latest supplied revision only; source completeness still not implied."""
    grouped=defaultdict(list);bad=[];good=[];blocked_keys=set()
    for r in rows:
        key=r.get('amendment_key','')
        if not key or not r.get('revision'):
            if key:blocked_keys.add(key)
            bad.append({'transaction_id':r.get('transaction_id',''),'reason':'missing_amendment_identity_or_revision'});continue
        try:rev=int(r['revision'])
        except ValueError:
            blocked_keys.add(key);bad.append({'transaction_id':r.get('transaction_id',''),'reason':'invalid_revision'});continue
        grouped[key].append((rev,r))
    for key,rs in grouped.items():
        if key in blocked_keys:
            bad.append({'transaction_id':key,'reason':'incomplete_amendment_chain'});continue
        latest=max(n for n,r in rs);last=[r for n,r in rs if n==latest]
        # Exact duplicate copies are harmless; conflicting same-revision facts are not.
        unique={json.dumps(r,sort_keys=True):r for r in last}
        if len(unique)!=1:
            bad.append({'transaction_id':key,'reason':'conflicting_latest_revision'});continue
        r=next(iter(unique.values()))
        if r.get('amendment_status')!='verified_latest' or r.get('aggregation_status')!='verified_additive':
            bad.append({'transaction_id':r.get('transaction_id',''),'reason':'unverified_amendment_or_additivity'});continue
        if r.get('record_status')=='deleted':continue
        if r.get('record_status')!='active':bad.append({'transaction_id':r.get('transaction_id',''),'reason':'unknown_record_status'});continue
        try:
            dt=day(r['transaction_date']);amount=Decimal(r['amount'])
            if not amount.is_finite():raise ValueError('nonfinite')
        except (ValueError,KeyError,InvalidOperation):bad.append({'transaction_id':r.get('transaction_id',''),'reason':'invalid_date_or_amount'});continue
        if r.get('organization_kind') not in {'registered_committee','documented_organization'} or not r.get('organization_id') or not r.get('source_url'):
            bad.append({'transaction_id':r.get('transaction_id',''),'reason':'unverified_organization_entity'});continue
        kind=r.get('transaction_type')
        if kind=='organization_receipt' and amount>=0:net=amount;gross=amount;refund=Decimal(0)
        elif kind=='organization_refund' and amount<=0:net=amount;gross=Decimal(0);refund=-amount
        else:bad.append({'transaction_id':r.get('transaction_id',''),'reason':'unsupported_type_or_sign'});continue
        try:published=day(r['filing_received_date']) if r.get('filing_received_date') else None
        except ValueError:bad.append({'transaction_id':r.get('transaction_id',''),'reason':'invalid_filing_date'});continue
        good.append(dict(r,date=dt,published=published,net=net,gross=gross,refund=refund))
    return good,bad

def join(transactions,candidate_links,committee_links,votes,organizations,knowledge_mode="public"):
    if knowledge_mode not in {"public","hindsight"}:raise ValueError("Unknown knowledge mode")
    orgs=set(organizations);tx,quarantine=prepare_transactions(transactions);by_committee=defaultdict(list);by_candidate=defaultdict(list)
    for r in committee_links:
        if approved_bridge(r):by_committee[r['committee_id']].append(r)
    for r in candidate_links:
        if approved_bridge(r):by_candidate[r['candidate_id']].append(r)
    mapped=[]
    for r in tx:
        if r['organization_id'] not in orgs:continue
        cs={b['candidate_id'] for b in by_committee[r['committee_id']] if contains(b,r['date']) or (b.get('valid_transaction_id')==r['transaction_id'] and b.get('validity_scope')=='exact_transaction')}
        if len(cs)!=1:quarantine.append({'transaction_id':r['transaction_id'],'reason':'ambiguous_or_missing_valid_committee_link'});continue
        candidate=next(iter(cs));bs={b['bioguide_id'] for b in by_candidate[candidate] if contains(b,r['date'])}
        if len(bs)!=1:quarantine.append({'transaction_id':r['transaction_id'],'reason':'ambiguous_or_missing_valid_candidate_link'});continue
        mapped.append(dict(r,candidate_id=candidate,bioguide_id=next(iter(bs))))
    # Candidate/day/organization aggregation retains signed refunds separately.
    timelines=defaultdict(list)
    for r in mapped:timelines[r['bioguide_id'],r['organization_id']].append(r)
    out=[];excluded=Counter();seen={};actual_population=Counter()
    for v in votes:
        if str(v.get('cast_code')) not in {'1','6'}:excluded['not_actual_yea_nay']+=1;continue
        if not v.get('bioguide_id'):excluded['no_exact_bioguide_vote_crosswalk']+=1;continue
        try:vd=day(v['vote_date'])
        except (ValueError,KeyError):excluded['invalid_vote_date']+=1;continue
        key=v['event_id'],v['bioguide_id']
        sig=str(v['cast_code']),v.get('party_code',''),v['vote_date']
        if key in seen:
            if seen[key]!=sig:raise ValueError('Conflicting canonical vote records')
            excluded['duplicate_canonical_vote']+=1;continue
        seen[key]=sig
        actual_population[v['event_id'],v.get('party_code','unknown') or 'unknown']+=1
        actual_population[v['event_id'],'ALL_PARTIES']+=1
        candidates={c for c,links in by_candidate.items() if any(b['bioguide_id']==v['bioguide_id'] and contains(b,vd) for b in links)}
        if not candidates:excluded['no_valid_candidate_identity_at_vote']+=1;continue
        for org in sorted(orgs):
            included=[r for r in timelines[v['bioguide_id'],org] if r['date']<vd and (knowledge_mode=='hindsight' or (r['published'] is not None and r['published']<vd)) and r['candidate_id'] in candidates and any(b['bioguide_id']==v['bioguide_id'] and contains(b,vd) for b in by_candidate[r['candidate_id']])]
            gross=sum((r['gross'] for r in included),Decimal(0));refund=sum((r['refund'] for r in included),Decimal(0));net=gross-refund
            out.append(dict(knowledge_mode=knowledge_mode,event_id=v['event_id'],vote_date=v['vote_date'],chamber=v['chamber'],bioguide_id=v['bioguide_id'],candidate_ids=';'.join(sorted(candidates)),organization_id=org,party_code=v.get('party_code','unknown') or 'unknown',choice='Yea' if str(v['cast_code'])=='1' else 'Nay',gross_observed_receipts=str(gross),observed_refunds=str(refund),net_observed_amount=str(net),matched_transactions=len(included),observed_exposure='observed_receipt' if gross>0 else 'no_matched_observed_receipt',last_transaction_date=max((r['transaction_date'] for r in included),default=''),transaction_source_urls=';'.join(sorted({r['source_url'] for r in included})),vote_source_url=v.get('source_url','')))
    summaries=[];groups=defaultdict(list);cohort=Counter()
    for r in out:
        for party in [r['party_code'],'ALL_PARTIES']:
            groups[r['event_id'],r['organization_id'],party,r['observed_exposure']].append(r)
            cohort[r['event_id'],r['organization_id'],party]+=1
    for (event,org,party,exposure),rs in sorted(groups.items()):
        y=sum(r['choice']=='Yea' for r in rs);summaries.append(dict(event_id=event,vote_date=rs[0]['vote_date'],chamber=rs[0]['chamber'],organization_id=org,party_code=party,observed_exposure=exposure,n_actual_mapped_votes=len(rs),n_actual_mapped_cohort=cohort[event,org,party],n_actual_exact_id_vote_population=actual_population[event,party],n_yea=y,n_nay=len(rs)-y,yea_fraction=y/len(rs),gross_observed_receipts=str(sum((Decimal(r['gross_observed_receipts']) for r in rs),Decimal(0))),net_observed_amount=str(sum((Decimal(r['net_observed_amount']) for r in rs),Decimal(0)))))
    return out,summaries,{'excluded_vote_rows':dict(excluded),'quarantined_transactions':quarantine,'mapped_transaction_rows':len(mapped),'joined_rows':len(out),'coverage_warning':'Absence of a matched observed receipt does not establish no financing. This is a selected exact-ID cohort, not a national denominator. Same-day receipts excluded; reporting/as-of leakage requires independent source-vintage audit.'}

def normalize_votes(votes_dir,congress):
    terms={(r['person_id'],r['chamber']):r for r in read(votes_dir/'member_terms.csv') if int(r['congress'])==congress}
    events={r['event_id']:r for r in read(votes_dir/'rollcalls.csv') if int(r['congress'])==congress};out=[]
    for r in read(votes_dir/f'votes-by-congress/congress-{congress:03}.csv.gz'):
        t=terms.get((r['person_id'],r['chamber']),{});e=events.get(r['event_id'],{});party=t.get('party_code','')
        if party:party=str(int(float(party)))
        out.append(dict(event_id=r['event_id'],bioguide_id=t.get('bioguide_id',''),chamber=r['chamber'],cast_code=r['cast_code'],vote_date=r['date'],party_code=party,source_url=e.get('source_url','')))
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--finance',type=Path,required=True);p.add_argument('--votes',type=Path,required=True);p.add_argument('--congress',type=int,required=True);p.add_argument('--organizations',nargs='+',required=True);p.add_argument('--vote-start',help='Inclusive ISO date');p.add_argument('--vote-end',help='Exclusive ISO date');p.add_argument('--knowledge-mode',choices=['public','hindsight'],default='public');p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'output');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    votes=normalize_votes(a.votes,a.congress)
    votes=[v for v in votes if (not a.vote_start or day(v['vote_date'])>=day(a.vote_start)) and (not a.vote_end or day(v['vote_date'])<day(a.vote_end))]
    result,summary,audit=join(read(a.finance/'transactions.csv'),read(a.finance/'candidate_links.csv'),read(a.finance/'committee_links.csv'),votes,a.organizations,a.knowledge_mode)
    write(a.out/'vote_exposures.csv',result);write(a.out/'rollcall_comparisons.csv',summary);audit['input_hashes']={name:hashlib.sha256((a.finance/name).read_bytes()).hexdigest() for name in ['transactions.csv','candidate_links.csv','committee_links.csv']};(a.out/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps({'joined_rows':len(result),'comparison_rows':len(summary),'mapped_transactions':audit['mapped_transaction_rows']}))

"""Refit BKT parameters from the designated, corrected ASSISTments CSV.
Usage: python ml/train.py /private/tmp/skill-builder.csv
Training-only dependencies: numpy and scipy. No network calls or student-level outputs.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize

SOURCE = 'https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010'
DOWNLOAD_PAGE = 'https://drive.google.com/file/d/1NNXHFRxcArrU0ZJSb9BIL56vmUt5FhlE/view'
SHA256 = '162ef8d2d28bcbfea6591a282994062bd8d5eaa00636544292a0d268dca6e5da'
# One release concept can map to one broad demo domain only. Exclude ambiguous mixed concepts.
TAGS = {
    'arithmetic': ('Addition and Subtraction Integers','Multiplication and Division Integers','Addition Whole Numbers','Subtraction Whole Numbers','Order of Operations All'),
    'fractions': ('Addition and Subtraction Fractions','Ordering Fractions','Multiplication Fractions','Division Fractions','Equivalent Fractions'),
    'decimals': ('Ordering Positive Decimals','Addition and Subtraction Positive Decimals','Multiplication and Division Positive Decimals'),
    'percentages': ('Finding Percents','Percent Of','Percents','Percent Discount'),
    'algebra': ('Equation Solving Two or Fewer Steps','Equation Solving More Than Two Steps','Solving for a variable','Algebraic Solving','Algebraic Simplification'),
    'geometry': ('Perimeter of a Polygon','Area Rectangle','Area Triangle','Area Circle','Circumference','Area Trapezoid','Volume Rectangular Prism','Volume Cylinder','Area Parallelogram'),
}
KEYS=['initial','learn','guess','slip']

def load(path):
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): digest.update(chunk)
    if digest.hexdigest()!=SHA256:
        raise ValueError('CSV does not match documented corrected release. Inspect it before changing allow-list.')
    mapping={s:k for k,names in TAGS.items() for s in names}
    events=defaultdict(list); raw=0
    with path.open(encoding='cp1252',newline='') as f:
        for r in csv.DictReader(f):
            raw+=1
            skill=mapping.get(r['skill_name'].strip())
            if (not skill or not r['user_id'] or r['original']!='1' or
                r['tutor_mode']!='tutor' or r['correct'] not in {'0','1'}): continue
            events[r['user_id'],skill].append((int(r['order_id']),int(r['correct'])))
    splits=[defaultdict(list),defaultdict(list)]; learners=[set(),set()]
    for (learner, skill), attempts in sorted(events.items()):
        digest=hashlib.sha256(('skillpath-split-v1:'+learner).encode()).hexdigest()
        heldout=(int(digest[:8],16)%5==0)
        splits[heldout][skill].append([v for _,v in sorted(attempts)])
        learners[heldout].add(learner)
    assert learners[0].isdisjoint(learners[1])
    return splits, [len(s) for s in learners],raw

def fit(sequences):
    # Standard two-state BKT with no forgetting: a latent trajectory can change
    # from unmastered to mastered just once. Sum each possible switch point.
    lengths=np.array([len(s) for s in sequences])
    starts=np.r_[0,np.cumsum(lengths)[:-1]]; z=np.concatenate(sequences)
    n=np.repeat(lengths,lengths); pos=np.arange(len(z))-np.repeat(starts,lengths)+1
    cum=np.r_[0,np.cumsum(z)]
    ok=cum[1:]-np.repeat(cum[starts],lengths)
    total=np.add.reduceat(z,starts)
    after=np.repeat(total,lengths)-ok
    last=pos==n
    def loss(p):
        prior,learn,guess,slip=p
        # Case m=0 is born mastered. Cases m=1,...,n count initial
        # unmastered observations. The m=n branch never needs a transition.
        terms=(np.log1p(-prior)+(pos-1)*np.log1p(-learn)
               +np.where(last,0,np.log(learn))+ok*np.log(guess)+(pos-ok)*np.log1p(-guess)
               +after*np.log1p(-slip)+(n-pos-after)*np.log(slip))
        first=np.log(prior)+total*np.log1p(-slip)+(lengths-total)*np.log(slip)
        maxima=np.maximum(np.maximum.reduceat(terms,starts),first)
        norm=np.exp(first-maxima)+np.add.reduceat(np.exp(terms-np.repeat(maxima,lengths)),starts)
        return -float(np.sum(maxima+np.log(norm)))/len(z)
    start=(.39,.08,.30,.15)
    optimum=minimize(loss,start,method='L-BFGS-B',
                     bounds=((.01,.99),(.001,.45),(.01,.49),(.01,.49)),
                     options={'ftol':1e-12,'gtol':1e-7,'maxiter':110})
    if not optimum.success: raise RuntimeError(optimum.message)
    return {k:round(float(v),9) for k,v in zip(KEYS,optimum.x)}

def online_predictions(seqs, params):
    prior,learn,guess,slip=[params[k] for k in KEYS]
    for seq in seqs:
        m=prior
        for y in seq:
            pred=m*(1-slip)+(1-m)*guess
            yield y,pred
            post=m*(1-slip)/pred if y else m*slip/(1-pred)
            m=post+(1-post)*learn

def metrics(pairs):
    y,p=np.asarray(pairs).T
    bins=np.minimum((p*10).astype(int),9)
    ece=sum(np.mean(bins==b)*abs(np.mean(y[bins==b])-np.mean(p[bins==b])) for b in range(10) if np.any(bins==b))
    return {k:round(float(v),6) for k,v in {
       'log_loss':-np.mean(y*np.log(p)+(1-y)*np.log1p(-p)),
       'brier':np.mean((y-p)**2),'accuracy':np.mean((p>=.5)==y),'ece_10_bins':ece}.items()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('parameters.json'))
    args=parser.parse_args(); (train,test),counts,raw=load(args.csv)
    source={'name':'ASSISTments 2009–2010 Skill Builder (corrected one-row-per-problem release)',
            'url':SOURCE,'download_page':DOWNLOAD_PAGE,'input_sha256':SHA256}
    meta={'id':'skillpath-bkt-v1','name':'Bayesian Knowledge Tracing','source':source,
          'training_status':'trained_on_real_data','evaluation_status':'held_out_learners',
          'train_learners':counts[0],'test_learners':counts[1],'raw_rows':raw,
          'split':'SHA-256 by learner, ~80/20; within-learner order_id order',
          'domain':'Six broad math topics mapped by an explicit allow-list. App exercises are new and not externally validated.',
          'baseline':'Per-topic constant correctness rate from the training cohort with Laplace smoothing.',
          'calibration':'ECE: 10 equal-width bins. Lower ECE, log loss, and Brier are better.'}
    pooled=fit([seq for group in train.values() for seq in group])
    domains={}; by_skill={}; all_bkt=[]; all_base=[]; train_n=0
    for skill in TAGS:
        seqs=train[skill]; t=sum(len(s) for s in seqs); train_n+=t
        params=fit(seqs) if len(seqs)>=50 and t>=500 else pooled
        domains[skill]=params
        bkt=list(online_predictions(test[skill],params)); rate=(sum(map(sum,seqs))+1)/(t+2)
        base=[(y,rate) for y,_ in bkt]; all_bkt.extend(bkt); all_base.extend(base)
        by_skill[skill]={'train_attempts':t,'train_learners':len(seqs),'test_attempts':len(bkt),
                         'test_learners':len(test[skill]),'bkt':metrics(bkt),'baseline':metrics(base)}
    meta.update(train_attempts=train_n,test_attempts=len(all_bkt),metrics={'bkt':metrics(all_bkt),'baseline':metrics(all_base)},by_skill=by_skill)
    artifact={'schema':1,'metadata':meta,'pooled':pooled,'topics':domains}
    args.out.write_text(json.dumps(artifact,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({k:meta[k] for k in ('train_learners','test_learners','train_attempts','test_attempts','metrics')}))
if __name__=='__main__': main()

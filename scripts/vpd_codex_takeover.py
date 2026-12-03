#!/usr/bin/env python3
"""One writer, existing VPD lock/checkpoint/ledger; never an aesthetic oracle."""
import argparse, copy, datetime, hashlib, json, pathlib, subprocess, os
ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCK = 'continuity/vpd/CURRENT_TASK_LOCK.json'
CP = 'continuity/vpd/LATEST_CHECKPOINT.json'
ADAPTER = 'PROJECT_CONTROL_ADAPTER.json'
BASE = 'continuity/vpd/codex_takeover_20261003/'
TASK = 'VPD-CHAZUO-CODEX-COMPLETE-POSTER-20261003-01'
BRANCH = 'visual-program-distillation-v2-photography-design-20260814'

def dump(rel, value):
    p=ROOT/rel; p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def ref(rel):
    from visual_memory.vpd_task_lock import digest
    return {'path':rel,'sha256':digest(ROOT/rel)}

def read(rel): return json.loads((ROOT/rel).read_text(encoding='utf-8'))

def remote_head():
    try:
        return subprocess.check_output(['gh','api','repos/vubaoha034-hash/shenmei/git/ref/heads/'+BRANCH,'--jq','.object.sha'],cwd=ROOT,text=True).strip()
    except subprocess.CalledProcessError:
        # A different transport, with TLS verification retained; one bounded fallback.
        try:
            raw=subprocess.check_output(['git','-c','http.sslBackend=openssl','ls-remote','https://github.com/vubaoha034-hash/shenmei.git','refs/heads/'+BRANCH],cwd=ROOT,text=True).split()
            if len(raw)!=2 or raw[1]!='refs/heads/'+BRANCH:raise ValueError('REMOTE_REF_UNVERIFIED')
            return raw[0]
        except subprocess.CalledProcessError:
            # Public official API through Python's verified TLS, one bounded
            # fallback when the Git/Go transports fail before any write.
            import urllib.request, ssl, re
            url='https://api.github.com/repos/vubaoha034-hash/shenmei/git/ref/heads/'+BRANCH
            request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/vnd.github+json'})
            with urllib.request.urlopen(request,timeout=20,context=ssl.create_default_context()) as response:
                if response.status!=200:raise ValueError('REMOTE_REF_HTTP_FAILED')
                value=json.load(response)
            sha=value.get('object',{}).get('sha','')
            if value.get('ref')!='refs/heads/'+BRANCH or value.get('object',{}).get('type')!='commit' or not re.fullmatch(r'[0-9a-f]{40}',sha):
                raise ValueError('REMOTE_REF_UNVERIFIED')
            return sha

def encoded(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')

def write_transaction(updates):
    originals={p:p.read_bytes() for p in updates}
    staged={}
    try:
        for p,content in updates.items():
            tmp=p.with_name(p.name+'.codex-staged')
            tmp.write_bytes(content);staged[p]=tmp
        for p,tmp in staged.items():os.replace(tmp,p)
    except BaseException:
        for p,content in originals.items():p.write_bytes(content)
        raise
    finally:
        for tmp in staged.values():
            if tmp.exists():tmp.unlink()

def main():
    a=argparse.ArgumentParser(); a.add_argument('--receipt'); a.add_argument('--status'); a.add_argument('--next'); a.add_argument('--focus'); a.add_argument('--versions',type=int,default=0); a.add_argument('--revisions',type=int,default=0); a.add_argument('--actor',choices=['ROOT_EXECUTOR']); a.add_argument('--check-writer',action='store_true'); args=a.parse_args()
    from visual_memory.vpd_root_authority import assert_actual_writer, next_record
    if args.check_writer:
        lock = read(LOCK)
        holder = assert_actual_writer(ROOT, lock, args.actor)
        print(json.dumps({'mode':'READ_ONLY_WRITER_IDENTITY_CHECK', 'active_thread_id':holder,
                          'actual_thread_id':os.environ.get('CODEX_THREAD_ID'),
                          'lock_revision':lock['revision'], 'business_state_writes':0}))
        return
    if any(getattr(args, name) is None for name in ['receipt','status','next','focus']):
        a.error('--receipt, --status, --next and --focus are required for mutation')
    if not 0<=args.versions<=3 or not 0<=args.revisions<=2: raise ValueError('BUDGET_EXCEEDED')
    current_branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    if current_branch!=BRANCH: raise ValueError('BRANCH_DRIFT')
    remote=remote_head()
    local=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if remote!=local: raise ValueError('REMOTE_ADVANCED_RECONCILE_BEFORE_WRITE')
    lock,cp,adapter=read(LOCK),read(CP),read(ADAPTER)
    assert_actual_writer(ROOT, lock, args.actor)
    from visual_memory.vpd_task_lock import evidence_bytes
    ledger='continuity/vpd/state_ledger/commercial_design_pipeline.jsonl'
    originals={ROOT/rel:(ROOT/rel).read_bytes() for rel in [LOCK,CP,ADAPTER,ledger]}
    ledger_bytes=originals[ROOT/ledger].replace(b'\r\n',b'\n')
    head_ledger=subprocess.check_output(['git','show','HEAD:'+ledger],cwd=ROOT)
    if not ledger_bytes.startswith(head_ledger):raise ValueError('HISTORICAL_LEDGER_PREFIX_CHANGED')
    last=json.loads(ledger_bytes.decode('utf-8').splitlines()[-1])
    receipt=read(args.receipt)
    if receipt.get('task_id')!=TASK or receipt.get('status')!=args.status or receipt.get('next_required_action')!=args.next:raise ValueError('RECEIPT_STATE_MISMATCH')
    if receipt.get('budget')!={'formal_versions_used':args.versions,'revisions_used':args.revisions}:raise ValueError('RECEIPT_BUDGET_MISMATCH')
    prior=lock.get('codex_takeover')
    authority_record = next_record(ROOT, lock, receipt)
    if prior and (args.versions<prior['budget']['formal_versions_used'] or args.revisions<prior['budget']['revisions_used']): raise ValueError('BUDGET_ROLLBACK')
    if prior and args.versions>prior['budget']['formal_versions_used']+1: raise ValueError('NON_SERIAL_VERSION')
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
    take={**(prior or {}),'task_id':TASK,'status':args.status,'next_required_action':args.next,'authorization':ref(BASE+'EXECUTION_AUTHORIZATION.json'),'photo_protection':ref(BASE+'PHOTO_PROTECTION.json'),'receipt':ref(args.receipt),'budget':{'formal_versions_max':3,'formal_versions_used':args.versions,'revisions_max':2,'revisions_used':args.revisions,'photo_generations':0,'paid_compute_usd':0,'training':0,'automations':0,'second_style':0},'human_verdict':receipt.get('human_verdict','PENDING'),'candidate_promoted':False,'state_writer':'ROOT_EXECUTOR_ONLY'}
    for key in ['human_feedback', 'source_identity_correction', 'source_recovery', 'worker_continuation']:
        if receipt.get(key):take[key]=receipt[key]
    if authority_record is not None:
        take['root_authority'] = authority_record
    unit = take.get('worker_continuation')
    if unit:
        old_unit = (prior or {}).get('worker_continuation')
        if old_unit:
            from visual_memory.vpd_correct_source_worker import validate_serial_transition
            validate_serial_transition(ROOT, old_unit, unit)
    entry='REUSE_FINAL.md' if (ROOT/BASE/'REUSE_FINAL.md').exists() else 'REUSE.md'
    if (ROOT/BASE/entry).exists():
        take['reuse_entry']=ref(BASE+entry)
    if receipt.get('reuse_entry'):take['reuse_entry']=receipt['reuse_entry']
    lock['revision']+=1; lock['codex_takeover']=take; lock['current_task_id']=TASK; lock['status']=args.status; lock['next_required_action']=args.next; lock['current_stage']=args.focus; lock['updated_at']=now; lock['latest_evidence']=ref(args.receipt); lock['completed_this_revision']=receipt.get('completed_this_revision') or ['本次授权范围内真实制作与证据按回执保存；历史已认可范围保留']
    lock['execution_boundary']['current_image_generation_authorization']=0
    lock['execution_boundary']['current_figma_canvas_authorization']=3-args.versions
    if unit:
        from visual_memory.vpd_correct_source_worker import available_canvas_slots
        lock['execution_boundary']['current_figma_canvas_authorization']=available_canvas_slots(unit, ROOT)
        from visual_memory.vpd_reference_typography_study import available_guide_calls
        if 'content_transfer_experiment' in unit and 'image_guide' in unit['content_transfer_experiment']:
            lock['execution_boundary']['typography_guide_generation_authorization']=available_guide_calls(unit, ROOT)
        else:
            lock['execution_boundary'].pop('typography_guide_generation_authorization', None)
        lock['execution_boundary']['independent_worker_contract']=unit['worker_contract']
        if unit.get('repair_authorization'):
            lock['execution_boundary']['wordmark_only_generation_authorization']=unit['repair_authorization']
        if unit['phase'] in ['REFERENCE_STUDY_ACTIVE', 'REFERENCE_STUDY_DELIVERED', 'REFERENCE_STUDY_ARCHIVE_BLOCKED']:
            lock['execution_boundary'].pop('wordmark_only_generation_authorization', None)
            lock['execution_boundary']['current_figma_authorization_scope']=(
                'LIUXIANSHENG_CONTENT_TRANSFER_AUTHORIZED_PAGE_ONLY'
                if 'content_transfer_experiment' in unit else 'NEW_SHANYEJI_TYPOGRAPHY_STUDY_PAGE_ONLY')
    lock['execution_boundary']['current_image_generation_authorization_scope']=TASK
    lock['execution_boundary']['successor_execution_authorized']=True
    lock['execution_boundary']['bounded_typography_design_versions_authorization']=take['authorization']
    lock['execution_boundary']['legacy_zero_figma_budget_scope']='SUPERSEDED_FOR_THIS_EXPLICIT_USER_BOUNDED_TASK_ONLY'
    lock['execution_boundary']['photo_repair_loop_closed']=True
    lock['render_allowed']=False
    if take.get('source_recovery'):
        lock['execution_boundary']['source_recovery_tool_trial'] = copy.deepcopy(take['source_recovery'])
    # Correct a current projection that accidentally used image SHA as JSON-receipt SHA.
    for d in [lock,cp]:
        rr=d['candidate88_external_review_r4']['revision']
        rr['output_sha256']='7d84d35523afcb2d7599c438fc946801608e85c5489a5cde08d55f13eea4c9ed'
        rr.update(ref('evidence/vpd/candidate88_external_review_20261002/r4/REVISION_EXECUTION_RECEIPT.json'))
        rr.pop('receipt',None)
    lr={'path':LOCK,'sha256':hashlib.sha256(encoded(lock)).hexdigest()}
    event={'schema_version':'upcp-state-ledger-event/v1','stream_id':'commercial_design_pipeline','event_id':'EVT-VPD-CODEX-CHAZUO-'+str(lock['revision'])+'-20261003','event_type':'CODEX_BOUNDED_DESIGN_NATIVE_STATE_UPDATE','project_id':lock['project_id'],'task_id':TASK,'recorded_at':now,'previous_event_id':last['event_id'],'previous_event_hash':last['event_hash'],'lock_sha256':lr['sha256'],'material':True,'authorization':take['authorization'],'evidence':[take['receipt'],take['photo_protection']],'before':{'revision':lock['revision']-1,'checkpoint':cp['sequence']},'after':{'revision':lock['revision'],'checkpoint':cp['sequence']+1,'status':args.status,'next_required_action':args.next,'budget':take['budget']},'reason':'Explicit complete-poster takeover; preserve old human verdict and mainline history. Technical state is not aesthetic acceptance.'}
    event['event_hash']=hashlib.sha256(json.dumps(event,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    new_ledger=ledger_bytes+(json.dumps(event,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    tail={'commercial_design_pipeline':{k:event[k] for k in ['event_id','event_hash']}}
    cp.update(sequence=cp['sequence']+1,recorded_at=now,updated_at=now,current_focus=args.focus,current_stage=args.focus,active_task_ids=[TASK],status=args.status,next_required_action=args.next,task_lock={**lr,'revision':lock['revision']},codex_takeover=copy.deepcopy(take),latest_evidence=lock['latest_evidence'],ledger_tails=tail,mainline_progress=copy.deepcopy(lock['mainline_progress']))
    cp['incomplete']=['本轮设计未通过内部审美审核，等待刘先生验收失败成品','长期视觉蒸馏及迁移收益未验证'] if args.status.endswith('DELIVERED_AI_FAIL_HUMAN_PENDING') else ['最终成品刘先生真人验收','长期视觉蒸馏及迁移收益未验证']
    if args.status.endswith('REJECTED_SOURCE_MISMATCH'):
        cp['incomplete']=['当前三版作品已被刘先生否定；R4作为认可第一张的绑定已撤回','已找回第一张真实原件，尚未取得其无字摄影层；先解决源文件保护缺口','字标和整体设计未完成，长期视觉收益未验证']
        if take.get('source_recovery', {}).get('phase') == 'HUMAN_REVIEW_REQUIRED':
            cp['incomplete']=['局部背景重建候选等待刘先生摄影保护验收；不冒充无字摄影原件','原三版海报仍否决；后续字标及完整设计未完成','视觉蒸馏收益及迁移能力未验证']
    adapter['task_lock']={**adapter['task_lock'],**lr,'revision':lock['revision']}; adapter['ledger_tails']=tail
    adapter['current_mainline']={'task_id':TASK,'status':args.status,'current_visual_unit':'FROZEN_R4_PHOTO_NEW_WORDMARK_TYPOGRAPHY','evidence':{'execution':take['receipt'],'human_verdict':lock['candidate88_human_final_review']},'next_required_action':args.next,'codex_takeover':copy.deepcopy(take)}
    if args.status.endswith('REJECTED_SOURCE_MISMATCH'):
        adapter['current_mainline']['current_visual_unit']='CONFIRMED_FIRST_IMAGE_SOURCE_RECOVERY_BEFORE_NEXT_DESIGN'
        adapter['current_mainline']['evidence']['latest_human_feedback']=take['human_feedback']
    if take.get('reuse_entry'):
        adapter['workflow']['current_bounded_delivery_entry']=take['reuse_entry']
    if unit:
        adapter['current_mainline']['current_visual_unit']='HUMAN_APPROVED_CORRECT_FIRST_PHOTO_WORDMARK_AND_TYPOGRAPHY'
        cp['incomplete']=['完整海报真人验收仍待完成；摄影修补候选已获真人认可','原三版否决记录保留；整体蒸馏、内容及画幅迁移尚未验证']
        if unit.get('repair_authorization') and unit['phase'] not in ['DELIVERED_AI_PASS']:
            cp['incomplete']=['同一方向持续制作、独立像素审稿与修复，直到独立AI_PASS；不送失败成品要求真人验收',
                '已认可摄影继续冻结；全部历史失败与版本计数保留',
                '成品真人认可及整体蒸馏、迁移能力尚未验证']
        if unit.get('poster_human_feedback'):
            adapter['current_mainline']['evidence']['latest_poster_human_feedback']=unit['poster_human_feedback']
        if unit.get('current_scoped_human_feedback'):
            adapter['current_mainline']['evidence']['latest_scoped_human_product_type_feedback']=copy.deepcopy(unit['current_scoped_human_feedback'])
            cp['latest_scoped_human_product_type_feedback']=copy.deepcopy(unit['current_scoped_human_feedback'])
        if unit.get('reference_typography_study'):
            study = unit['reference_typography_study']
            adapter['current_mainline']['current_visual_unit']='SHANYEJI_REFERENCE_WHOLE_TYPOGRAPHY_STUDY_ONLY'
            adapter['current_mainline']['evidence']['latest_reference_typography_study']=copy.deepcopy(study)
            cp['incomplete']=['V29文字被真人否定；原AI_PASS记录保留，不作真人认可',
                '只做山野集整套文字临摹与Figma对照；茶作及已认可摄影暂停修改',
                '临摹研究真人验收、茶作文字迁移与整体蒸馏收益仍未验证']
        if 'content_transfer_experiment' in unit:
            transfer = unit['content_transfer_experiment']
            adapter['current_mainline']['current_visual_unit']='LIUXIANSHENG_REFERENCE_TYPOGRAPHY_CONTENT_TRANSFER_EXPERIMENT'
            adapter['current_mainline']['evidence']['current_content_transfer_experiment']=copy.deepcopy(transfer)
            cp['incomplete']=['刘先生新文案字体迁移实验的独立审稿与真人验收以当前证据为准',
                '原S2研究真人验收仍为PENDING；茶作V29及已认可摄影继续冻结，正式计数29/28不变',
                '本地迁移实验不作茶作AI_PASS、主线晋升或整体蒸馏收益证明']
        if unit['poster_human_verdict'] == 'REJECTED' and not unit.get('repair_authorization'):
            cp['incomplete']=['V3文字及完整设计已被刘先生否定；失败成品验收请求已撤回',
                '三版两修订已用尽；继续制作须明确同一任务新增正式版本范围，不能清零或隐瞒既有失败',
                '已认可摄影继续冻结；字标设计及整体蒸馏、内容和画幅迁移尚未完成']
            adapter['current_mainline']['evidence']['latest_poster_human_feedback']=unit['poster_human_feedback']
    fresh_remote=remote_head()
    if fresh_remote!=remote:raise ValueError('REMOTE_ADVANCED_DURING_PREPARATION')
    if any(p.read_bytes()!=v for p,v in originals.items()):raise ValueError('LOCAL_CONCURRENT_STATE_WRITE')
    for rel in [LOCK,CP,ADAPTER]:
        p=ROOT/BASE/'history'/('revision_'+str(lock['revision']-1))/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(evidence_bytes(ROOT/rel))
    write_transaction({ROOT/LOCK:encoded(lock),ROOT/CP:encoded(cp),ROOT/ADAPTER:encoded(adapter),ROOT/ledger:new_ledger})
    try:
        from visual_memory.vpd_locked_mainline_state import validate_locked_mainline
        validate_locked_mainline(ROOT)
    except BaseException:
        write_transaction(originals)
        raise
    print(json.dumps({'revision':lock['revision'],'checkpoint':cp['sequence'],'next':args.next,'remote_parent':remote},ensure_ascii=False))

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(ROOT))
    main()

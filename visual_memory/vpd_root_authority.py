"""One scoped root handoff in the native lock; no separate task or host lock."""
import copy
import json
import os
import subprocess

from .vpd_task_lock import check_ref, read, require

TASK = 'VPD-CHAZUO-CODEX-COMPLETE-POSTER-20261003-01'
OLD = '01a0ffab-c9b7-7c40-b55b-e51535c156dd'
NEW = '01a23a0f-c76f-7450-846f-fa08be9fab38'
AUTH_PATH = 'evidence/vpd/root_handoff_20261203/AUTHORIZATION_AND_IDENTITIES.json'
WORKSPACE = 'C:/Users/Administrator/OneDrive/文档/ChatGPT/蒸馏审美'
CUTOVER = 356


def _authorization(root, ref):
    require(isinstance(ref, dict) and ref.get('path') == AUTH_PATH,
            'ROOT_HANDOFF_AUTHORIZATION_REQUIRED')
    check_ref(root, ref)
    auth = read(root, ref['path'])
    require(auth.get('schema') == 'vpd-explicit-single-root-handoff-authorization/v1'
            and auth.get('project_id') == 'visual-aesthetic-vpd'
            and auth.get('task_id') == TASK
            and auth.get('source_commit') == 'bea5098849448a5b5960b129a5d1b927e90abc36'
            and auth.get('expected_lock_revision') == CUTOVER - 1
            and auth.get('expected_checkpoint_sequence') == 377
            and auth.get('user_instruction') == '授权交接。你直接给原接管聊天发消息，把写入权转到这里。修好验证问题后，接着把这个项目做完。'
            and auth.get('previous_root', {}).get('thread_id') == OLD
            and auth.get('successor_root', {}).get('thread_id') == NEW
            and auth.get('successor_root', {}).get('kind') == 'codex'
            and auth.get('successor_root', {}).get('host_id') == 'local'
            and auth.get('successor_root', {}).get('workspace') == WORKSPACE
            and auth.get('user_instruction_observed', {}).get('thread_id') == NEW,
            'ROOT_HANDOFF_IDENTITY_EVIDENCE_INVALID')
    return auth


def expected_record(ref):
    return {'schema': 'vpd-single-root-authority/v1', 'task_id': TASK,
            'active_thread_id': NEW, 'previous_thread_id': OLD,
            'successor_workspace': WORKSPACE, 'effective_from_lock_revision': CUTOVER,
            'authorization': copy.deepcopy(ref),
            'enforcement_scope': 'COOPERATING_NATIVE_STATE_ENTRYPOINT_NOT_HOST_GLOBAL_LOCK'}


def active_root(root, lock):
    require(lock.get('current_task_id') == TASK, 'ROOT_AUTHORITY_TASK_MISMATCH')
    record = lock.get('codex_takeover', {}).get('root_authority')
    if record is None:
        require(type(lock.get('revision')) is int and lock['revision'] < CUTOVER,
                'ROOT_AUTHORITY_MISSING_AFTER_HANDOFF')
        return OLD
    require(isinstance(record, dict) and lock.get('current_task_id') == TASK
            and type(lock.get('revision')) is int and lock['revision'] >= CUTOVER,
            'ROOT_AUTHORITY_INVALID')
    _authorization(root, record.get('authorization'))
    require(record == expected_record(record['authorization']), 'ROOT_AUTHORITY_INVALID')
    return record['active_thread_id']


def check_actor(root, lock, actor, actual_thread_id):
    """Pure policy inputs are also used in tests; production supplies the real env."""
    holder = active_root(root, lock)
    require(actor == 'ROOT_EXECUTOR' and actual_thread_id == holder,
            'WORKER_STATE_WRITE_NOT_AUTHORIZED')
    return holder


def assert_actual_writer(root, lock, actor):
    holder = check_actor(root, lock, actor, os.environ.get('CODEX_THREAD_ID'))
    committed = json.loads(subprocess.check_output(
        ['git', 'show', 'HEAD:continuity/vpd/CURRENT_TASK_LOCK.json'], cwd=root))
    require(committed.get('codex_takeover', {}).get('root_authority')
            == lock['codex_takeover'].get('root_authority'),
            'ROOT_HANDOFF_NOT_COMMITTED')
    return holder


def next_record(root, lock, receipt):
    current = lock['codex_takeover'].get('root_authority')
    request = receipt.get('root_handoff')
    if request is None:
        return copy.deepcopy(current)
    require(current is None and lock['revision'] == CUTOVER - 1,
            'ROOT_HANDOFF_ALREADY_APPLIED_OR_STALE')
    prior = lock['codex_takeover']
    require(receipt.get('task_id') == TASK
            and receipt.get('status') == prior.get('status')
            and receipt.get('next_required_action') == prior.get('next_required_action')
            and receipt.get('worker_continuation') == prior.get('worker_continuation')
            and receipt.get('budget') == {'formal_versions_used': 3, 'revisions_used': 2},
            'ROOT_HANDOFF_BUSINESS_STATE_CHANGED')
    for key in ['human_verdict', 'human_feedback', 'source_identity_correction',
                'source_recovery', 'reuse_entry']:
        require(receipt.get(key) == prior.get(key), 'ROOT_HANDOFF_BUSINESS_STATE_CHANGED:' + key)
    require(isinstance(request, dict)
            and set(request) == {'from_thread_id', 'to_thread_id', 'authorization'}
            and request['from_thread_id'] == OLD and request['to_thread_id'] == NEW,
            'ROOT_HANDOFF_REQUEST_INVALID')
    _authorization(root, request['authorization'])
    return expected_record(request['authorization'])


def validate_native_mirrors(root, lock, checkpoint, adapter):
    holder = active_root(root, lock)
    record = lock['codex_takeover'].get('root_authority')
    require(record == checkpoint['codex_takeover'].get('root_authority')
            == adapter['current_mainline']['codex_takeover'].get('root_authority'),
            'ROOT_AUTHORITY_MIRROR_CONFLICT')
    return holder

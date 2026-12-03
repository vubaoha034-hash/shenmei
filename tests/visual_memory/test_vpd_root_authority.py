"""Policy simulations only: never forge CODEX_THREAD_ID or run a state writer."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from visual_memory.vpd_root_authority import (
    AUTH_PATH, NEW, OLD, TASK, active_root, check_actor, expected_record,
    next_record, validate_native_mirrors,
)

REPO = Path(__file__).resolve().parents[2]


class RootAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        data = (REPO / AUTH_PATH).read_bytes()
        p = self.root / AUTH_PATH
        p.parent.mkdir(parents=True)
        p.write_bytes(data)
        self.ref = {'path': AUTH_PATH, 'sha256': hashlib.sha256(data).hexdigest()}
        self.old = {'revision': 355, 'current_task_id': TASK, 'codex_takeover': {
            'status': 'UNCHANGED', 'next_required_action': 'UNCHANGED',
            'worker_continuation': {'preserved': True}}}
        self.receipt = {'task_id': TASK, 'status': 'UNCHANGED',
                        'next_required_action': 'UNCHANGED',
                        'worker_continuation': {'preserved': True},
                        'budget': {'formal_versions_used': 3, 'revisions_used': 2},
                        'root_handoff': {'from_thread_id': OLD, 'to_thread_id': NEW,
                                         'authorization': self.ref}}
        self.new = copy.deepcopy(self.old)
        self.new['revision'] = 356
        self.new['codex_takeover']['root_authority'] = expected_record(self.ref)

    def test_only_old_actor_before_cutover(self):
        self.assertEqual(check_actor(self.root, self.old, 'ROOT_EXECUTOR', OLD), OLD)
        for actor in [NEW, None, '', 'unrelated']:
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                check_actor(self.root, self.old, 'ROOT_EXECUTOR', actor)

    def test_only_successor_after_cutover(self):
        self.assertEqual(check_actor(self.root, self.new, 'ROOT_EXECUTOR', NEW), NEW)
        for actor in [OLD, None, '', 'unrelated']:
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                check_actor(self.root, self.new, 'ROOT_EXECUTOR', actor)

    def test_root_role_still_required(self):
        for actor in [None, 'WORKER', 'ROOT']:
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                check_actor(self.root, self.new, actor, NEW)

    def test_missing_record_cannot_reactivate_old_writer(self):
        missing = copy.deepcopy(self.new)
        missing['codex_takeover'].pop('root_authority')
        with self.assertRaisesRegex(ValueError, 'MISSING_AFTER_HANDOFF'):
            active_root(self.root, missing)

    def test_single_exact_successor_and_fixed_epoch(self):
        for key, val in [('active_thread_id', [OLD, NEW]), ('active_thread_id', OLD),
                         ('effective_from_lock_revision', 355), ('task_id', 'OTHER')]:
            with self.subTest(key=key, val=val):
                state = copy.deepcopy(self.new)
                state['codex_takeover']['root_authority'][key] = val
                with self.assertRaises(ValueError):
                    active_root(self.root, state)

    def test_authorization_bytes_are_verified(self):
        (self.root / AUTH_PATH).write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'EVIDENCE_HASH_MISMATCH'):
            active_root(self.root, self.new)

    def test_all_native_mirrors_must_agree(self):
        cp = {'codex_takeover': copy.deepcopy(self.new['codex_takeover'])}
        adapter = {'current_mainline': copy.deepcopy(cp)}
        self.assertEqual(validate_native_mirrors(self.root, self.new, cp, adapter), NEW)
        cp['codex_takeover']['root_authority']['active_thread_id'] = OLD
        with self.assertRaisesRegex(ValueError, 'MIRROR_CONFLICT'):
            validate_native_mirrors(self.root, self.new, cp, adapter)

    def test_one_scoped_transition_and_no_implicit_handoff(self):
        self.assertIsNone(next_record(self.root, self.old, {}))
        self.assertEqual(next_record(self.root, self.old, self.receipt), expected_record(self.ref))
        self.assertEqual(next_record(self.root, self.new, {}), expected_record(self.ref))
        with self.assertRaisesRegex(ValueError, 'ALREADY_APPLIED_OR_STALE'):
            next_record(self.root, self.new, self.receipt)

    def test_handoff_cannot_change_work_or_counters(self):
        for key, val in [('status', 'PASS'), ('next_required_action', 'GENERATE'),
                         ('worker_continuation', {'preserved': False}),
                         ('budget', {'formal_versions_used': 0, 'revisions_used': 0})]:
            with self.subTest(key=key):
                receipt = copy.deepcopy(self.receipt)
                receipt[key] = val
                with self.assertRaisesRegex(ValueError, 'BUSINESS_STATE_CHANGED'):
                    next_record(self.root, self.old, receipt)

    def test_handoff_preserves_feedback_recovery_and_entry(self):
        for key in ['human_verdict', 'human_feedback', 'source_identity_correction',
                    'source_recovery', 'reuse_entry']:
            with self.subTest(key=key):
                receipt = copy.deepcopy(self.receipt)
                receipt[key] = 'changed'
                with self.assertRaisesRegex(ValueError, 'BUSINESS_STATE_CHANGED'):
                    next_record(self.root, self.old, receipt)

    def test_other_task_is_rejected(self):
        state = copy.deepcopy(self.old)
        state['current_task_id'] = 'OTHER'
        with self.assertRaisesRegex(ValueError, 'TASK_MISMATCH'):
            active_root(self.root, state)


if __name__ == '__main__':
    unittest.main()

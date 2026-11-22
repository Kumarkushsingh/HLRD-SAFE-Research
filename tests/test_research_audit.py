import unittest
from hlrd_safe.research_audit import reconcile_receipts


def receipt(attempts=1, complete=True):
    return dict(measured_terminal_usage=dict(input_tokens=10, output_tokens=3, total_tokens=13),
                request_metadata=dict(provider_transport_attempt_count=attempts,
                    provider_transport_attempts=[dict(attempt=i+1) for i in range(attempts)]),
                accounted_tokens=100 if attempts > 1 else 13, transport_usage_complete=complete)


class ReceiptReconciliationTests(unittest.TestCase):
    def test_completed_single_attempt_measurement(self):
        result = reconcile_receipts([('call', receipt())])
        self.assertTrue(result['usage_complete'])
        self.assertEqual(result['total_measured_tokens'], 13)

    def test_retry_reservation_is_not_measured_usage(self):
        result = reconcile_receipts([('one', receipt()), ('two', receipt(2, False))])
        self.assertEqual(result['observed_provider_attempts'], 3)
        self.assertEqual(result['measured_terminal_usage_lower_bound']['total_tokens'], 26)
        self.assertEqual(result['conservative_accounted_tokens'], 113)
        self.assertIsNone(result['total_measured_tokens'])

    def test_false_completion_flag_does_not_hide_retry(self):
        result = reconcile_receipts([('retry', receipt(2, True))])
        self.assertFalse(result['usage_complete'])
        self.assertIsNone(result['total_measured_tokens'])

    def test_inconsistent_measured_total_rejected(self):
        row = receipt();row['measured_terminal_usage']['total_tokens'] = 14
        with self.assertRaisesRegex(ValueError, 'USAGE_TOTAL_MISMATCH'):
            reconcile_receipts([('bad', row)])

    def test_attempt_count_without_matching_records_rejected(self):
        row = receipt();row['request_metadata']['provider_transport_attempt_count'] = 2
        with self.assertRaisesRegex(ValueError, 'USAGE_ATTEMPT_METADATA_MISMATCH'):
            reconcile_receipts([('bad', row)])

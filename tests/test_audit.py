import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from nl_identiteitskaartnummer_validation_claim_audit.audit import NEGATIVE_ID, POSITIVE_ID, audit_path, main

ROOT = Path(__file__).resolve().parents[1]

def write(root, name, text):
    path = Path(root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

class AuditTests(unittest.TestCase):
    def test_self_audit(self):
        self.assertEqual(audit_path(ROOT)[0], [])

    def test_subjects_and_fences(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, 'README.md', 'Validates passport number.\nValidates Dutch passport number number.\nValidates Netherlands passport number.\nValidates identiteitskaartnummer.\nValidates paspoortnummer.\nValidates Dutch identity card number.\nValidates nl.identiteitskaartnummer.\nValidates stdnum.nl.identiteitskaartnummer.\n```\nValidates Dutch identity card number\n```\n')
            findings, _ = audit_path(tmp)
            self.assertEqual([f['line'] for f in findings], [2, 3, 4, 5, 6, 7, 8])
            self.assertTrue(all(f['id'] == POSITIVE_ID for f in findings))

    def test_evidence_calls_and_severity(self):
        examples = ['from stdnum.nl import identiteitskaartnummer\nidentiteitskaartnummer.validate("x")', 'import stdnum.nl.identiteitskaartnummer as v\nv.is_valid("x")', 'from stdnum.nl.identiteitskaartnummer import validate as check\ncheck("x")', 'from stdnum import nl as m\nm.identiteitskaartnummer.validate("x")', 'import stdnum.nl.identiteitskaartnummer\nstdnum.nl.identiteitskaartnummer.is_valid("x")']
        for source in examples:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                write(tmp, 'README.md', 'No Dutch passport number validation is provided.\n')
                write(tmp, 'tests/test_x.py', source)
                findings, _ = audit_path(tmp)
                self.assertEqual([(f['id'], f['severity']) for f in findings], [(NEGATIVE_ID, 'medium')])
                write(tmp, 'app.py', source)
                self.assertEqual(audit_path(tmp)[0][0]['severity'], 'high')

    def test_non_evidence(self):
        sources = ['from stdnum.nl.identiteitskaartnummer import validate', 'from stdnum.nl import identiteitskaartnummer\nidentiteitskaartnummer.compact("x")', 'def validate_nl_identiteitskaartnummer(x): return True']
        sources += [f'from stdnum.{module} import validate\nvalidate("x")' for module in ('nl.btw', 'nl.brin', 'nl.bsn', 'luhn')]
        for source in sources:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                write(tmp, 'README.md', 'Validates Dutch passport number numbers.\n')
                write(tmp, 'app.py', source)
                self.assertEqual([f['id'] for f in audit_path(tmp)[0]], [POSITIVE_ID])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, 'README.md', 'Dutch passport number validation is supported.\n')
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(['audit', tmp, '--json', '--verbose']), 1)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload['findings'][0]['id'], POSITIVE_ID)
            self.assertIn('scanned', payload)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(['audit', tmp, '--ignore', POSITIVE_ID]), 0)
                with self.assertRaises(SystemExit) as ctx:
                    main(['--version'])
                self.assertEqual(ctx.exception.code, 0)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(['audit', str(Path(tmp) / 'missing')]), 2)
                self.assertEqual(main([]), 2)

class StdnumFactsTests(unittest.TestCase):
    def test_live_facts(self):
        try:
            from stdnum.nl import identiteitskaartnummer as module
            from stdnum.exceptions import InvalidComponent, InvalidFormat, InvalidLength
        except ImportError:
            self.skipTest('python-stdnum not installed')
        for name in ('compact', 'validate', 'is_valid'):
            self.assertTrue(hasattr(module, name), name)
        for name in ('format', 'checksum', 'calc_check_digit', 'calc_check_digits', 'info', 'split', 'mask', 'get_type', 'convert'):
            self.assertFalse(hasattr(module, name), name)
        for value in ('EM0000000', 'XR1001R58', 'EM00000A0'):
            self.assertEqual(module.validate(value), value)
            self.assertTrue(module.is_valid(value))
        for value, expected in [('  em 000 0000  ', 'EM0000000'), ('EM-000.00_00', 'EM-000.00_00'), ('ＥＭ０００００００', 'ＥＭ0000000'), ('NL EM0000000', 'NLEM0000000'), ('abc', 'ABC')]:
            self.assertEqual(module.compact(value), expected)
        for error, values in [(InvalidLength, ('XR1001R', '', 'EM00000000', 'EM-0000000', 'NL EM0000000')), (InvalidFormat, ('581001RXR', 'E10000000', 'EM000000A', 'EM000000O', 'ＥＭ０００００００')), (InvalidComponent, ('XR1O01R58', 'OO0000000'))]:
            for value in values:
                with self.subTest(value=value), self.assertRaises(error):
                    module.validate(value)
                self.assertFalse(module.is_valid(value))

if __name__ == '__main__':
    unittest.main()

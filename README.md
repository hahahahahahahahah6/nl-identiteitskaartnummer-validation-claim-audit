# Dutch identity document claim auditor

This static auditor compares documentation claims about Dutch passport numbers and Dutch identity card numbers with Python source evidence, without executing the source. It recognizes Dutch and Netherlands passport number and identity card number phrases, identiteitskaartnummer, paspoortnummer, and nl.identiteitskaartnummer. Bare passport number or identity card number alone is not a subject. Fenced Markdown blocks are ignored.

Evidence consists of calls to `validate` or `is_valid` from `stdnum.nl.identiteitskaartnummer`, including imported aliases. Calls to `compact` and other modules do not count. Finding IDs are:

```text
documented-nl-identiteitskaartnummer-validation-claim-false
documented-no-nl-identiteitskaartnummer-validation-claim-false
```

Install with `python3 -m pip install .`, then run:

```sh
nl-identiteitskaartnummer-validation-claim-audit audit PATH --json --verbose
```

Findings return exit status 1; clean audits return 0, and usage or I/O errors return 2. Use `--ignore ID` to suppress a finding and `--version` to display the version. Evidence confined to tests yields medium severity for a contradicted denial; production evidence yields high severity.

Runtime uses only the Python standard library and requires Python 3.9 or newer. Run tests with `python3 -m unittest discover -s tests`; optional live checks require python-stdnum 2.2.

# IT22516916 — R.H.F. Hamna

## Role in CodeGuardian
**SecurityAgent** — scans every reviewed file for OWASP Top-10-style
vulnerabilities and converts each raw pattern hit into a structured
`Finding` annotated with OWASP category and a minimal fix.

## My Deliverables

| # | Requirement | File(s) in main repo |
|---|------|--------|
| 1 | **Agent built** | [app/agents/security_agent.py](../../app/agents/security_agent.py) |
| 2 | **Tool built** | [app/tools/security_scanner.py](../../app/tools/security_scanner.py) |
| 3 | **System prompt designed** | [app/prompts/security.md](../../app/prompts/security.md) |
| 4 | **Test cases** | [tests/test_security_agent.py](../../tests/test_security_agent.py) |

Mirror copies:
- [agent.py](agent.py), [tool.py](tool.py), [test_agent.py](test_agent.py)

## Agent Design
- **Persona:** offensive-security-aware reviewer, defensive tone, cites OWASP
  mapping on every finding.
- **Constraints:** can only produce findings whose `rule_id` appears in the
  scanner output (closed-world enforcement happens at the agent boundary);
  severity may drop one tier in test-only paths.
- **Reasoning:** tool provides recall, LLM provides rationale + fix. The
  split keeps every finding defensible.

## Tool: `security_scanner.scan_file_for_vulnerabilities`
13 regex rules (`SEC001…SEC013`) covering: hardcoded secrets, AWS keys,
`eval`/`exec`, unsafe `pickle.loads`, `yaml.load` without `SafeLoader`,
`subprocess(..., shell=True)`, SQL via string concat + f-string, MD5/SHA1
weak hashes, `verify=False`, and `debug=True` in prod entrypoints. Skips
comment-only lines to suppress the obvious false-positive class.

## Tests I Wrote
- `test_scanner_rejects_missing_file` — error contract
- `test_scanner_detects_hardcoded_secrets` — SEC001 recall
- `test_scanner_detects_sql_injection` — SEC008 recall
- `test_scanner_detects_weak_md5` — SEC010 recall
- `test_scanner_detects_unsafe_pickle` — SEC005 recall
- `test_scanner_detects_shell_true_and_yaml_load` — SEC007, SEC006
- `test_scanner_detects_eval_and_debug_and_verify_false` — SEC003, SEC012, SEC013
- `test_scanner_clean_file_produces_no_hits` — **precision / no-false-positive**
- `test_scanner_skips_comment_lines` — **property-based invariant**
- `test_fallback_produces_valid_findings` — schema validation

## Challenges Faced
1. **Regex false positives** — early `eval` pattern matched `isinstance(x,
   eval)`. Tightened with word-boundary + paren-lookahead.
2. **yaml.load(SafeLoader)** — had to add negative lookahead to avoid
   flagging the safe idiom.
3. **Commented-out vulnerabilities** — first pass flagged commented code as
   findings. Added a cheap `line.lstrip().startswith("#")` guard.

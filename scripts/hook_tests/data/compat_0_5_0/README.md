# runguard 0.5.0 compatibility fixture

Test data only, never loaded by the plugin.

- source commit: 014b83e4df666370f16c573893d73d83f2f766a8 (runguard 0.5.0, PRD ecosystem Phase 2)
- version: 0.5.0
- extracted with: `git -c core.autocrlf=false show 014b83e4df666370f16c573893d73d83f2f766a8:<path>`
- snapshot: plugins/runguard/hooks (26 files) + plugins/runguard/.claude-plugin/plugin.json, byte copies
- check: every file below equals its git blob in the source commit (git hash-object)
- used by: scripts/hook_tests/p3_3a_compat.jsonl (act-prd-phase3 TASK-3A-03, REQ-051)

## files (sha1)

```
1cfdf9ce63608cb00262c03082e56e9f52710cdd  plugins/runguard/.claude-plugin/plugin.json
ab2f80ed06be8e874093ceecf7f3be3df38ae0d1  plugins/runguard/hooks/breaker.py
819a94c90e76149db93bf111fb831073962443ea  plugins/runguard/hooks/edit.py
eb34454fc467209772f7cb683467a5c60e2bb8d1  plugins/runguard/hooks/gate.py
804bc2c20963999320d91a6392e7fa9082d27f4e  plugins/runguard/hooks/hooks.json
b03bda074de7455f0a81e848b5aa8a1f99a39883  plugins/runguard/hooks/record.py
a73344edb164f5cac64a248bfd17f41125b620d6  plugins/runguard/hooks/rg_breaker.py
e79be5c1bef79071ebc6a9241c555e0bca4d4448  plugins/runguard/hooks/rg_cache.py
99febce1da804f599ccd30242b32b814b3019d38  plugins/runguard/hooks/rg_caps.py
64c57fdb97e13ca7726f687fcabf207d087bbe07  plugins/runguard/hooks/rg_chain.py
be2a540f807534fa0d32fee8ff93e92a132d2064  plugins/runguard/hooks/rg_claims.py
5d78f6fdf0d5bc94996525fc82705ddb6c3c50b6  plugins/runguard/hooks/rg_compact.py
e61b494399d5a54d8238fa51e958274f960b4f06  plugins/runguard/hooks/rg_core.py
9396afae3211db327dbd5356a5aebdce67d1dbd8  plugins/runguard/hooks/rg_events.py
1a2934ec8766430430093477676f9b413548e315  plugins/runguard/hooks/rg_feat.py
43f969ba210c25043297612810bc53506bb303e6  plugins/runguard/hooks/rg_freeze.py
42f965e823c4332cf0e07b953a33b0dd42b7f04c  plugins/runguard/hooks/rg_gate.py
0e0c4255d6198808ac552c68f536562fe79017a5  plugins/runguard/hooks/rg_log.py
916a1fb000c31e6f3928156519c98949e6c78c00  plugins/runguard/hooks/rg_mask.py
2ccb0e3dd4408ea94fb3d729a3c606096ce8488d  plugins/runguard/hooks/rg_notify.py
8c19034b3d07bc4e9eca46bf3282eb79e5ef61fb  plugins/runguard/hooks/rg_runs.py
9461347800542b64d819aa3db4abd2bfd2f9cc46  plugins/runguard/hooks/rg_scope.py
76915d7bc9d93ff5fa6ffe0358b3235fc6cedb0f  plugins/runguard/hooks/rg_shparse.py
d3a958b781ebcb435df1841338d5010b70f832ac  plugins/runguard/hooks/rg_signals.py
9b21bb6c73e3b20af08e48690179c415f5bdd7af  plugins/runguard/hooks/rg_store.py
c0ca5e76dc55588a1e1ce1793d6dae985206ce36  plugins/runguard/hooks/rg_tokens.py
29312d463a39460852a72e86eafaa0505683c825  plugins/runguard/hooks/rg_wt.py
```

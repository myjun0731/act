# runguard 0.4.0 compatibility fixture

Test data only, never loaded by the plugin.

- version: 0.4.0
- source commit: none. runguard 0.4.0 was never committed on its own: Phase 2c ended at 0.4.0 in the work tree,
  and Phase 2d shipped it as 0.5.0 in 014b83e4df666370f16c573893d73d83f2f766a8.
- base commit: b9cd01c412f4c873a20a3334e72d96d03c35ddf3 (HEAD while 2c and 2d ran; 0.4.0 = this commit + the
  uncommitted 2b/2c work tree)
- taken from: the Phase 2d start checkpoint (.sdlc/act-prd-phase2d/cp/cp-01, created 2026-12-01T18:26:18Z, the 2c
  final work tree), byte copies
- check: every file below matches the sha1 line of the same path in that checkpoint's sha1.txt (sha1sum -c)
- snapshot: plugins/runguard/hooks (26 files) + plugins/runguard/.claude-plugin/plugin.json
- used by: scripts/hook_tests/p3_3a_compat.jsonl (act-prd-phase3 TASK-3A-03, REQ-051)

## files (sha1)

```
cbd9a0d584e4def2fe3b11f9a1c69ddd518a7830  plugins/runguard/.claude-plugin/plugin.json
ab2f80ed06be8e874093ceecf7f3be3df38ae0d1  plugins/runguard/hooks/breaker.py
819a94c90e76149db93bf111fb831073962443ea  plugins/runguard/hooks/edit.py
eb34454fc467209772f7cb683467a5c60e2bb8d1  plugins/runguard/hooks/gate.py
804bc2c20963999320d91a6392e7fa9082d27f4e  plugins/runguard/hooks/hooks.json
b03bda074de7455f0a81e848b5aa8a1f99a39883  plugins/runguard/hooks/record.py
0fa2202f81050396b1e4156653c27e8b000c4279  plugins/runguard/hooks/rg_breaker.py
e79be5c1bef79071ebc6a9241c555e0bca4d4448  plugins/runguard/hooks/rg_cache.py
99febce1da804f599ccd30242b32b814b3019d38  plugins/runguard/hooks/rg_caps.py
64c57fdb97e13ca7726f687fcabf207d087bbe07  plugins/runguard/hooks/rg_chain.py
be2a540f807534fa0d32fee8ff93e92a132d2064  plugins/runguard/hooks/rg_claims.py
5d78f6fdf0d5bc94996525fc82705ddb6c3c50b6  plugins/runguard/hooks/rg_compact.py
d0ea941517a272af4b282e3d2c675a418bc4feb6  plugins/runguard/hooks/rg_core.py
9396afae3211db327dbd5356a5aebdce67d1dbd8  plugins/runguard/hooks/rg_events.py
1a2934ec8766430430093477676f9b413548e315  plugins/runguard/hooks/rg_feat.py
43f969ba210c25043297612810bc53506bb303e6  plugins/runguard/hooks/rg_freeze.py
4672deb1354e6562028f10a37a84762a943a2827  plugins/runguard/hooks/rg_gate.py
0e0c4255d6198808ac552c68f536562fe79017a5  plugins/runguard/hooks/rg_log.py
1febf12d79ba943a15a1b57170988235690d365e  plugins/runguard/hooks/rg_mask.py
2ccb0e3dd4408ea94fb3d729a3c606096ce8488d  plugins/runguard/hooks/rg_notify.py
bc2671c50c24b099c004b294113488eac69c69b1  plugins/runguard/hooks/rg_runs.py
9461347800542b64d819aa3db4abd2bfd2f9cc46  plugins/runguard/hooks/rg_scope.py
76915d7bc9d93ff5fa6ffe0358b3235fc6cedb0f  plugins/runguard/hooks/rg_shparse.py
b49e92eb7cf82a41acd64b1f83b8ebbefddfa014  plugins/runguard/hooks/rg_signals.py
9b21bb6c73e3b20af08e48690179c415f5bdd7af  plugins/runguard/hooks/rg_store.py
c0ca5e76dc55588a1e1ce1793d6dae985206ce36  plugins/runguard/hooks/rg_tokens.py
29312d463a39460852a72e86eafaa0505683c825  plugins/runguard/hooks/rg_wt.py
```

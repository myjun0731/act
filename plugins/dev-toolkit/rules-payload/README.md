# rules-payload

Claude Code plugins cannot ship rules, so only the rule sources live here.
This assumes `core:setup` copies this folder to `~/.claude/rules/dev-toolkit/` (implemented in the core plugin).

- `java/*.md`: frontmatter `paths: **/*.java` → applied only when working on Java files
- `common/security.md`: language-agnostic security principles (always applied)

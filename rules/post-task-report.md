# Post-Task Report (always on)

Every final report delivered to the user **MUST** follow `.agents/skills/post-task-report/SKILL.md`:

1. Read `.agents/skills/post-task-report/SKILL.md` before writing the final report.
2. Write the final report in **Vietnamese**, concisely, without narrating the process.
3. Use the exact 6-section template defined in the skill (omitting section 5 when no user decision is needed; section 6 is optional).
4. Obey all constraints in the skill:
   - Never paste entire code blocks; only list file paths and describe changes.
   - Keep reports under 200 words for small tasks.
   - Never repeat the user's original request.
   - Use project terminology without re-explaining known concepts.
   - Only report checks/tests that were actually executed; if not tested, state `"Chưa test: <lý do>"`.
   - When `odoo-routing` pipeline metadata applies, place it concisely inside sections 1 and 3 without breaking the 6-section structure.

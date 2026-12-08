---
name: odoo-test
description: Run Odoo unit tests (TransactionCase/HttpCase) and end-to-end XML-RPC scenarios against a throw-away test database, and read the resulting logs. Use whenever Odoo code must be verified, a test must be written or run, or a log must be inspected.
---

# odoo-test

Everything needed to verify Odoo code lives in this folder. Stdlib Python + bash, no extra installs.

```
odoo-test/
  SKILL.md            this file
  odoo_test.sh        unit tests, background test server, scenario runner
  rpc_test.py         XML-RPC client + assertions
  scenarios/          XML-RPC scenarios: scenarios/<module>/NN_name.py
  .env.example        settings template
```

---

## Quick Start

```bash
cd .agents/skills/odoo-test
cp .env.example .env            # set ODOO_TEST_DB (name must contain "test")
./odoo_test.sh all my_module    # unit tests → test server → XML-RPC scenarios → stop
```

---

## Command Reference

| Goal | Command |
|------|---------|
| Unit tests, first run (installs module on fresh DB) | `./odoo_test.sh unit my_module` |
| Unit tests after code changes | `ODOO_TEST_ACTION=-u ./odoo_test.sh unit my_module` |
| Only specific tests | `./odoo_test.sh unit my_module '/my_module:TestClass.test_method'` |
| Start / stop the test server | `./odoo_test.sh serve my_module` / `./odoo_test.sh stop` |
| Smoke test (login + module installed) | `./odoo_test.sh rpc --module my_module` |
| Run scenario files | `./odoo_test.sh rpc --scenario-dir scenarios/my_module` |
| Ad-hoc data lookup | `./odoo_test.sh rpc --call res.partner search_read --args '[[]]' --kwargs '{"limit":3}'` |

Exit code 0 = everything passed. Output ends with `RESULT: PASS` or `RESULT: FAIL`.

`rpc_test.py` also works standalone: `python rpc_test.py --help`.

---

## Reading Logs

| Log | Written by |
|-----|-----------|
| `/tmp/odoo_unit_<module>.log` | `odoo_test.sh unit` |
| `/tmp/odoo_test_server.log` | `odoo_test.sh serve` |
| path in `logfile =` of `odoo.conf` | normal debug instance |

```bash
tail -n 200 <log>
grep -nE " (ERROR|CRITICAL|WARNING) |Traceback" <log>
```
Search backwards from the first `Traceback` or `FAIL:` line — the root cause is usually the last frame inside the module under test.

---

## Writing Unit Tests (inside the module)

```python
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged

@tagged("post_install", "-at_install")
class TestMyFeature(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test partner"})

    def test_happy_path(self):
        ...

    def test_rejects_bad_input(self):
        with self.assertRaises(ValidationError):
            ...

    def test_restricted_user(self):
        user = self.env["res.users"].create({...})
        with self.assertRaises(AccessError):
            self.partner.with_user(user).unlink()
```

- Files: `<module>/tests/__init__.py` (imports each test file) and `tests/test_*.py`.
- `TransactionCase` for model logic; `HttpCase` for controllers/tours.
- One behaviour per test; assert results, not just "no error".

---

## Multi-User Access Testing (mandatory)

Every feature that touches security-sensitive data, creates accounting entries, or exposes menus/actions **MUST** be tested with multiple users, not just admin.

Full user matrix, test methods, menu/button reachability patterns, and checklist:
**see `references/writing-scenarios.md`**.

---

## Writing XML-RPC Scenarios

```python
def run(t):
    rpc = t.rpc                                   # admin client
    order_id = rpc.create("sale.order", {...})    # tracked, auto-deleted afterwards
    rpc.call("sale.order", "action_confirm", [order_id])
    t.eq("state", rpc.read("sale.order", order_id, ["state"])[0]["state"], "sale")
    t.raises("cannot delete confirmed", lambda: rpc.unlink("sale.order", order_id), contains="UserError")
    user = rpc.as_user("limited_login", "password")
    t.raises("no access", lambda: user.read("sale.order", order_id, ["name"]), contains="AccessError")
```

Helpers on `t.rpc`: `call, search, search_read, search_count, read, create, write, unlink, module_state, as_user, cleanup`.
Assertions on `t`: `check, eq, close, raises, step, info`.
Files starting with `_` are skipped by `--scenario-dir`; run them explicitly with `--scenario`.
Number files (`10_`, `20_`) when order matters.

See more examples and troubleshooting in `references/writing-scenarios.md`.

---

## Safety Rules

- DB name must contain `test`; URL must be local.
- `odoo_test.sh stop` kills only the pid it started itself.
- Scenarios must clean up through tracked `create()`; never run on a DB with real data.
- **Agents must never**: run `dropdb`, destructive SQL, or edit `odoo.conf`/`.env`.

---

## Quick Troubleshooting

| Symptom | Likely cause / fix |
|---------|-------------------|
| `database ... does not contain 'test'` | rename `ODOO_TEST_DB` |
| `cannot reach Odoo` | server not started: `./odoo_test.sh serve`, or add `--wait 120` |
| `authentication failed` | wrong `ODOO_USER`/`ODOO_PASSWORD` for the test DB |
| unit run finds 0 tests | module not installed (`-i` once), missing `tests/__init__.py`, or wrong tag |
| `Address already in use` | change `ODOO_UNIT_PORT` / `ODOO_TEST_PORT` |
| field "does not exist" | module not upgraded: add `ODOO_TEST_ACTION=-u` |

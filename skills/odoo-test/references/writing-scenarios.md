# Writing Scenarios & Multi-User Testing — odoo-test

Detailed guide for writing XML-RPC scenarios, multi-user test matrices, and advanced troubleshooting.

---

## Multi-User Access Testing (mandatory)

**Every feature that touches security-sensitive data, creates accounting entries, or exposes menus/actions MUST be tested with multiple users, not just admin.**

### Why This Matters

A common failure mode: a warehouse user clicks a button that opens a Journal Entry view — Odoo raises `window action not found` or `AccessError` because the action requires `account.group_account_user` and the button has no `groups=` guard. These bugs are invisible until a real user hits them.

### Standard User Matrix

```python
@classmethod
def setUpClass(cls):
    super().setUpClass()

    # User with the primary operational role (e.g. warehouse)
    cls.user_warehouse = cls.env["res.users"].create({
        "name": "Test Warehouse User",
        "login": "test_warehouse",
        "groups_id": [(6, 0, [
            cls.env.ref("stock.group_stock_user").id,
        ])],
    })

    # User with the secondary role that sees related documents (e.g. accountant)
    cls.user_accountant = cls.env["res.users"].create({
        "name": "Test Accountant",
        "login": "test_accountant",
        "groups_id": [(6, 0, [
            cls.env.ref("account.group_account_user").id,
        ])],
    })

    # Manager / full-access user (optional, for positive-path baseline)
    cls.user_manager = cls.env["res.users"].create({
        "name": "Test Manager",
        "login": "test_manager",
        "groups_id": [(6, 0, [
            cls.env.ref("stock.group_stock_manager").id,
            cls.env.ref("account.group_account_manager").id,
        ])],
    })
```

### Test Methods Per User Role

```python
def test_warehouse_user_can_validate_picking(self):
    """Warehouse user can confirm and validate a picking."""
    picking = self._create_picking()
    picking.with_user(self.user_warehouse).button_validate()
    self.assertEqual(picking.state, "done")

def test_warehouse_user_cannot_open_journal_entry(self):
    """Warehouse user must NOT be able to open the linked JE view — no account group."""
    move = self._create_stock_move_with_svl()
    with self.assertRaises(AccessError):
        move.stock_valuation_layer_ids.account_move_id.with_user(
            self.user_warehouse
        ).check_access("read")

def test_accountant_can_read_journal_entry(self):
    """Accountant user CAN read the JE created by stock valuation."""
    move = self._create_stock_move_with_svl()
    je = move.stock_valuation_layer_ids.account_move_id
    # Must not raise
    je.with_user(self.user_accountant).read(["name", "state"])
```

### Menu and Window Action Reachability

**Always test that every menu item and button the feature adds is reachable by the intended user role.**

```python
def test_svl_menu_reachable_by_warehouse_user(self):
    """
    The 'Stock Valuation' menu must be visible and its action loadable
    for warehouse users. If the action requires account group, the menu
    itself must carry groups="stock.group_stock_manager" or similar guard.
    """
    action_xmlid = "stock_account.action_stock_account_valuation"
    action = self.env.ref(action_xmlid).with_user(self.user_warehouse)
    try:
        action.read(["name", "res_model"])
    except AccessError:
        self.fail(
            f"Window action {action_xmlid!r} is not accessible to warehouse user. "
            "Add groups= to the menu item or the action, or grant the right group."
        )

def test_button_open_je_has_group_guard_or_raises_gracefully(self):
    """
    Any button that opens a Journal Entry view must either:
    (a) carry groups="account.group_account_user" so it is hidden, or
    (b) raise UserError with a friendly message — never an unhandled AccessError
        that shows as 'window action not found'.
    """
    move = self._create_stock_move_with_svl()
    with self.assertRaises((AccessError, UserError)):
        move.with_user(self.user_warehouse).action_open_journal_entry()
```

### Checklist Before Marking a Test Suite Complete

- [ ] Admin / manager positive path tested
- [ ] Primary operational user (warehouse, sales) tested for every action they can trigger
- [ ] Cross-domain access (warehouse → accounting) tested and **expected to fail with AccessError or be hidden via `groups=`**
- [ ] Every new menu item: reachability tested with the target user role
- [ ] Every button that opens a window action: tested that it either works or is hidden (`groups=`) for users without the required access
- [ ] No test only tests `self.env` (admin); at least one `.with_user(non_admin)` per feature

---

## Writing XML-RPC Scenarios — Full Guide

### Scenario File Structure

```python
def run(t):
    rpc = t.rpc                                     # admin XML-RPC client

    # --- Setup ---
    t.step("Create test data")
    partner_id = rpc.create("res.partner", {        # tracked → auto-deleted
        "name": "Test Partner",
        "email": "test@example.com",
    })

    # --- Action ---
    t.step("Perform the operation")
    order_id = rpc.create("sale.order", {
        "partner_id": partner_id,
        "order_line": [(0, 0, {
            "product_id": rpc.search("product.product", [("name", "=", "Service")])[0],
            "product_uom_qty": 1,
        })],
    })
    rpc.call("sale.order", "action_confirm", [order_id])

    # --- Assertions ---
    t.step("Assert results")
    state = rpc.read("sale.order", order_id, ["state"])[0]["state"]
    t.eq("state should be sale", state, "sale")

    # --- Negative tests ---
    t.raises(
        "cannot delete confirmed order",
        lambda: rpc.unlink("sale.order", order_id),
        contains="UserError"
    )

    # --- Multi-user test ---
    limited_user = rpc.as_user("limited_login", "password")
    t.raises(
        "limited user cannot read order",
        lambda: limited_user.read("sale.order", order_id, ["name"]),
        contains="AccessError"
    )
```

### Full Helpers API

**On `t.rpc`:**

| Helper | Use when |
|--------|---------|
| `rpc.call(model, method, args, kwargs)` | Call any method |
| `rpc.search(model, domain, **kwargs)` | Find IDs |
| `rpc.search_read(model, domain, fields, **kwargs)` | Find + read |
| `rpc.search_count(model, domain)` | Count records |
| `rpc.read(model, ids_or_id, fields)` | Read records |
| `rpc.create(model, vals)` | Create record (tracked → auto-deleted) |
| `rpc.write(model, ids, vals)` | Update records |
| `rpc.unlink(model, ids)` | Delete records |
| `rpc.module_state(module_name)` | Get module state |
| `rpc.as_user(login, password)` | Client as a different user |
| `rpc.cleanup()` | Force cleanup of tracked records |

**Assertions on `t`:**

| Assertion | Description |
|-----------|-------------|
| `t.check(label, condition)` | Assert condition is True |
| `t.eq(label, actual, expected)` | Assert actual == expected |
| `t.close(label, actual, expected, delta)` | Assert numbers are close |
| `t.raises(label, callable, contains="")` | Assert exception is raised |
| `t.step(label)` | Log a step label |
| `t.info(label)` | Log an info message |

### File Naming and Order

```
scenarios/
└── my_module/
    ├── _helper.py          # _ prefix → skipped by --scenario-dir
    ├── 10_create_order.py  # Number prefix → runs in order
    ├── 20_confirm_order.py
    └── 30_validate_order.py
```

```bash
# Run all
./odoo_test.sh rpc --scenario-dir scenarios/my_module

# Run explicitly (including _ files)
./odoo_test.sh rpc --scenario scenarios/my_module/_helper.py
```

---

## Advanced Troubleshooting

### Unit run finds 0 tests
1. Check that `tests/__init__.py` imports the test file.
2. Check the `@tagged` decorator: `-at_install` requires `--test-tags` to be set.
3. Module not installed yet: run with `-i my_module` once.
4. Test file does not match the `test_*.py` pattern.

### Scenario cleanup not working
Scenarios using `rpc.create()` → records are tracked and auto-deleted.
If you call `rpc.call('sale.order', 'create', ...)` (raw, not through the helper) → not tracked → must clean up manually.

### Code changes not picked up by the test server
```bash
ODOO_TEST_ACTION=-u ./odoo_test.sh unit my_module
```
Or restart the server:
```bash
./odoo_test.sh stop
./odoo_test.sh serve my_module
```

### Authentication failed for a test user
The test user with login `test_warehouse` must exist in the test DB.
Use `setUpClass` to create users; never hardcode the login/password of real users.

### AccessError instead of UserError
Check that the button/action has the correct `groups=` guard.
For a friendly message: wrap in `try/except AccessError` and raise `UserError` instead.

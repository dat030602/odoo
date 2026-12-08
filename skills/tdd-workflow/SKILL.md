---
name: tdd-workflow
description: Use this skill when writing new features, fixing bugs, or refactoring code. Enforces test-driven development with 80%+ coverage including unit, integration, and E2E tests.
license: MIT
---

# Test-Driven Development Workflow

> All production code must have tests written FIRST (Red → Green → Refactor).
> Detailed code patterns and examples: see `references/tdd-examples.md`.

## When to Activate

- Writing new features or functionality
- Fixing bugs or issues
- Refactoring existing code
- Adding API endpoints
- Creating new components

---

## Coverage Requirements

| Test Type | Minimum Coverage |
|-----------|-----------------|
| Unit | 80% branches/lines/functions |
| Integration | All API endpoints + DB operations |
| E2E (Playwright) | All critical user flows |
| Edge cases | Null, undefined, empty, boundary values |
| Error paths | All exception/error scenarios |

---

## Step 0 — Detect the Test Runner

```bash
node scripts/setup-package-manager.js --detect
```

Distinguish the package manager from the test runner (they are not the same):

| Runner | `<test>` | `<coverage>` |
|--------|----------|--------------|
| npm | `npm test` | `npm run test:coverage` |
| pnpm | `pnpm test` | `pnpm test:coverage` |
| yarn | `yarn test` | `yarn test:coverage` |
| Bun (script jest/vitest) | `bun run test` | `bun run test:coverage` |
| Bun native (`bun:test`) | `bun test` | `bun test --coverage` |

> `bun test` ≠ `bun run test`. Confirm the correct runner before the RED gate.

---

## TDD Loop (7 Steps)

### Step 1 — Write User Journey
```
As a [role], I want to [action], so that [benefit]
```

### Step 2 — Generate Test Cases
Create a test file with full coverage: happy path, edge cases, error paths.
See Jest/Vitest/Bun/Playwright examples in `references/tdd-examples.md`.

### Step 3 — Run Tests (must FAIL)
```bash
<test>
# RED: tests fail — not implemented yet
```

### Step 4 — Implement Code
Write the minimum code needed to make tests pass.

### Step 5 — Run Tests Again (must PASS)
```bash
<test>
# GREEN: tests pass
```

### Step 6 — Refactor
Improve code quality: remove duplication, improve naming, optimize performance. Tests stay green.

### Step 7 — Verify Coverage
```bash
<coverage>
# Must reach 80%+
```

---

## Test File Organization

```
src/
├── components/Button/
│   ├── Button.tsx
│   └── Button.test.tsx       # Unit tests
├── app/api/markets/
│   ├── route.ts
│   └── route.test.ts         # Integration tests
└── e2e/
    └── markets.spec.ts       # E2E tests
```

---

## Coverage Thresholds (Jest/Vitest)
```json
{
  "jest": {
    "coverageThresholds": {
      "global": { "branches": 80, "functions": 80, "lines": 80, "statements": 80 }
    }
  }
}
```

For Bun native: configure in `bunfig.toml` under `[test]`.

---

## Anti-patterns to Avoid (full detail in references/tdd-examples.md)

| ❌ WRONG | ✅ CORRECT |
|---------|----------|
| Test internal state (`component.state.count`) | Test user-visible behavior (`screen.getByText(...)`) |
| Brittle CSS selectors (`.css-class-xyz`) | Semantic selectors (`button:has-text("Submit")`) |
| Tests that depend on each other's order | Each test sets up its own independent data |

## Continuous Testing

```bash
<test-watch>  # Watch mode: runs automatically on file changes
<test> && <lint>  # Pre-commit hook
```

---

## Success Metrics

- [ ] 80%+ code coverage
- [ ] All tests PASS (green)
- [ ] No skipped or disabled tests
- [ ] Unit tests < 50ms each; full suite < 30s
- [ ] E2E tests cover critical user flows
- [ ] Tests catch bugs before production

---

**Remember**: Tests are not optional. They are the safety net for confident refactoring and production reliability.

---
name: security-review
description: Use this skill when adding authentication, handling user input, working with secrets, creating API endpoints, or implementing payment/sensitive features. Provides comprehensive security checklist and patterns.
license: MIT
---

# Security Review Skill

> All code involving auth/input/secrets/payment must go through this checklist.
> Detailed code patterns (Bad vs Good) for each vulnerability: see `references/vulnerability-patterns.md`.

## When to Activate

- Implementing authentication or authorization
- Handling user input or file uploads
- Creating new API endpoints
- Working with secrets or credentials
- Implementing payment features
- Storing or transmitting sensitive data
- Integrating third-party APIs

---

## Security Quick Checklist (10 items)

For each item, only read `references/vulnerability-patterns.md` for the relevant section **when a vulnerability is suspected**.

### 1. Secrets Management
- [ ] No hardcoded API keys, tokens, or passwords in source code
- [ ] All secrets in environment variables
- [ ] `.env.local` in `.gitignore`
- [ ] No secrets in git history

### 2. Input Validation
- [ ] All user inputs validated with a schema (Zod or equivalent)
- [ ] File uploads restricted (size, type, extension — whitelist, not blacklist)
- [ ] Error messages do not leak internal information

### 3. SQL Injection Prevention
- [ ] All DB queries use parameterized queries / ORM
- [ ] No string concatenation in SQL

### 4. Authentication & Authorization
- [ ] Tokens stored in httpOnly cookies (not localStorage — XSS vulnerable)
- [ ] Authorization check before every sensitive operation
- [ ] Row Level Security (RLS) enabled in Supabase
- [ ] Role-based access control implemented correctly

### 5. XSS Prevention
- [ ] User-provided HTML sanitized with DOMPurify
- [ ] Content Security Policy (CSP) header configured
- [ ] No unvalidated dynamic content rendering

### 6. CSRF Protection
- [ ] CSRF tokens on all state-changing operations
- [ ] `SameSite=Strict` on all cookies

### 7. Rate Limiting
- [ ] Rate limiting on all API endpoints
- [ ] Stricter limits for expensive operations (search, auth)

### 8. Sensitive Data Exposure
- [ ] No passwords, tokens, or card numbers in logs
- [ ] Error messages are generic for users; details only in server logs
- [ ] No stack traces exposed to users

### 9. Blockchain Security (Solana — if applicable)
- [ ] Wallet signatures verified
- [ ] Transaction details validated (recipient, amount, balance)
- [ ] No blind signing

### 10. Dependency Security
- [ ] `npm audit` clean (no known vulnerabilities)
- [ ] Lock files (`package-lock.json`) committed
- [ ] Dependabot enabled on GitHub

---

## Pre-Deployment Security Checklist

Before ANY production deployment:

- [ ] **Secrets**: No hardcoded secrets, all in env vars
- [ ] **Input Validation**: All user inputs validated
- [ ] **SQL**: All queries parameterized
- [ ] **XSS**: User content sanitized
- [ ] **CSRF**: Protection enabled
- [ ] **Auth**: Proper token handling (httpOnly cookies)
- [ ] **AuthZ**: Role checks in place
- [ ] **Rate Limiting**: Enabled on all endpoints
- [ ] **HTTPS**: Enforced in production
- [ ] **Security Headers**: CSP, X-Frame-Options configured
- [ ] **Error Handling**: No sensitive data in errors
- [ ] **Logging**: No sensitive data logged
- [ ] **Dependencies**: Up to date, no vulnerabilities
- [ ] **RLS**: Enabled in Supabase
- [ ] **CORS**: Properly configured
- [ ] **File Uploads**: Validated (size, type)
- [ ] **Wallet Signatures**: Verified (if blockchain)

---

## Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Next.js Security](https://nextjs.org/docs/security)
- [Supabase Security](https://supabase.com/docs/guides/auth)
- [Web Security Academy](https://portswigger.net/web-security)

---

**Remember**: Security is not optional. One vulnerability can compromise the entire platform. When in doubt, err on the side of caution.

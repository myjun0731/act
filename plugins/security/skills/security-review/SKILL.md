---
name: security-review
description: Security review checklist and patterns for adding authentication, handling user input, managing secrets, creating API endpoints, or implementing payment and sensitive features.
metadata:
  origin: ECC
---

# Security Review Skill

This skill ensures all code follows security best practices and identifies potential vulnerabilities.

## When to Activate

- Implementing authentication or authorization
- Handling user input or file uploads
- Creating new API endpoints
- Working with secrets or credentials
- Implementing payment features
- Storing or transmitting sensitive data
- Integrating third-party APIs

## Security Checklist

### 1. Secrets Management

#### FAIL: NEVER Do This
```typescript
const apiKey = "sk-proj-xxxxx"  // Hardcoded secret
const dbPassword = "password123" // In source code
```

#### PASS: ALWAYS Do This
```typescript
const apiKey = process.env.OPENAI_API_KEY
const dbUrl = process.env.DATABASE_URL

// Verify secrets exist
if (!apiKey) {
  throw new Error('OPENAI_API_KEY not configured')
}
```

Environment variables are the minimum bar (never in source). In cloud production, prefer a secrets manager
with rotation and audit, injecting values at runtime -- env vars can leak through process listings, logs
and crash dumps. See `cloud-infrastructure-security.md` §2.

#### Verification Steps
- [ ] No hardcoded API keys, tokens, or passwords
- [ ] All secrets in environment variables or a secrets manager (secrets manager preferred in production)
- [ ] `.env.local` in .gitignore
- [ ] No secrets in git history
- [ ] Production secrets in hosting platform (Vercel, Railway)

### 2. Input Validation

#### Always Validate User Input
```typescript
import { z } from 'zod'

// Define validation schema
const CreateUserSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1).max(100),
  age: z.number().int().min(0).max(150)
})

// Validate before processing
export async function createUser(input: unknown) {
  try {
    const validated = CreateUserSchema.parse(input)
    return await db.users.create(validated)
  } catch (error) {
    if (error instanceof z.ZodError) {
      return { success: false, errors: error.issues }
    }
    throw error
  }
}
```

#### File Upload Validation

`file.type` (the Content-Type) and the file name come from the client and are trivially spoofed. Check the
actual bytes on the server, then store under a generated name outside the webroot.

```typescript
import { fileTypeFromBuffer } from 'file-type' // ESM-only package

async function validateFileUpload(file: File) {
  // Size check (5MB max)
  const maxSize = 5 * 1024 * 1024
  if (file.size > maxSize) {
    throw new Error('File too large (max 5MB)')
  }

  // Extension check (client-supplied: a first filter only)
  const allowedExtensions = ['.jpg', '.jpeg', '.png', '.gif']
  const extension = file.name.toLowerCase().match(/\.[^.]+$/)?.[0]
  if (!extension || !allowedExtensions.includes(extension)) {
    throw new Error('Invalid file extension')
  }

  // Content check: detect the type from the file's magic bytes, not file.type
  const allowedTypes = ['image/jpeg', 'image/png', 'image/gif']
  const detected = await fileTypeFromBuffer(new Uint8Array(await file.arrayBuffer()))
  if (!detected || !allowedTypes.includes(detected.mime)) {
    throw new Error('Invalid file type')
  }

  return detected // store as `${crypto.randomUUID()}.${detected.ext}`
}
```

#### Verification Steps
- [ ] All user inputs validated with schemas
- [ ] File uploads restricted (size, extension, server-side content/magic-byte check -- never `file.type` alone)
- [ ] Uploads renamed by the server and stored outside the webroot (or on separate storage)
- [ ] No direct use of user input in queries
- [ ] Whitelist validation (not blacklist)
- [ ] Error messages don't leak sensitive info

### 3. SQL Injection Prevention

#### FAIL: NEVER Concatenate SQL
```typescript
// DANGEROUS - SQL Injection vulnerability
const query = `SELECT * FROM users WHERE email = '${userEmail}'`
await db.query(query)
```

#### PASS: ALWAYS Use Parameterized Queries
```typescript
// Safe - parameterized query
const { data } = await supabase
  .from('users')
  .select('*')
  .eq('email', userEmail)

// Or with raw SQL -- the value goes in the params array, never in the
// string. Use your driver's placeholder syntax (Postgres numbers its
// placeholders, MySQL uses "?").
await db.query(
  'SELECT * FROM users WHERE email = ?',
  [userEmail]
)
```

<!-- Do not write a literal dollar-sign-N placeholder anywhere in this file.
     Invoking this skill with arguments substitutes it away, and the example
     above then renders as concatenated SQL -- the exact anti-pattern this
     section warns against. Use "?" and name the Postgres form in prose. -->

#### Verification Steps
- [ ] All database queries use parameterized queries
- [ ] No string concatenation in SQL
- [ ] ORM/query builder used correctly
- [ ] Supabase queries use the query builder's filter methods (parameterized), never string-built filters

### 3a. Code & Command Injection

`eval`, `new Function`, string-form `setTimeout`/`setInterval`, and `vm` (which is not a sandbox) run strings as code. With user input that is remote code execution. `child_process.exec` passes its command to a shell, so interpolated input can run arbitrary commands.

#### FAIL: NEVER Execute User Input
```typescript
const result = eval(req.body.expr)                 // RCE
const fn = new Function('x', req.body.code)        // RCE
exec(`convert ${req.query.file} out.png`)          // shell command injection
```

#### PASS: Parse Data, Pass Arguments as an Array
```typescript
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'

const run = promisify(execFile)

// No shell: the file name is a single argv entry, validated against an allowlist pattern
if (!/^[\w.-]+\.png$/.test(fileName) || fileName.startsWith('-')) {
  throw new Error('Invalid file name')
}
await run('convert', [fileName, 'out.png'])
// ImageMagick picks the decoder from the file's content, not its name: also force the input
// format ('png:' + fileName) and restrict coders in policy.xml (MVG, MSL, URL, EPHEMERAL).

// For "calculator" style input, use a parser that accepts only the grammar you
// need (numbers and + - * /), never eval or vm.
```

#### Verification Steps
- [ ] No `eval`, `new Function`, string `setTimeout`/`setInterval`, or `vm` on user-influenced data
- [ ] No `exec`/`execSync` or `shell: true` with interpolated input; use `execFile`/`spawn` with an argument array
- [ ] Arguments validated so they cannot start with `-` (option injection)

### 3b. Server-Side Request Forgery (SSRF)

Any server-side fetch of a user-supplied URL (webhooks, link previews, image import, "proxy" endpoints) can reach internal services and cloud metadata (`169.254.169.254`). Deny-lists are easy to bypass; prefer an allowlist and build the request from fixed parts.

#### FAIL: Fetch Whatever the Client Sends
```typescript
const upstream = await fetch(req.query.url as string)  // internal hosts, metadata, redirects
res.send(await upstream.text())  // reflects attacker HTML from your origin (text/html)
```

#### PASS: Allowlist Host, Fixed Scheme, No Redirects
```typescript
const ALLOWED_HOSTS = new Set(['api.partner.example', 'images.cdn.example'])

export async function fetchExternal(rawUrl: string) {
  let url: URL
  try {
    url = new URL(rawUrl)
  } catch {
    throw new Error('Invalid URL')
  }
  if (url.protocol !== 'https:' || !ALLOWED_HOSTS.has(url.hostname)) {
    throw new Error('Destination not allowed')
  }
  // Rebuild from validated parts (drops userinfo and custom ports) and
  // do not follow redirects to unvalidated destinations.
  return fetch(`https://${url.hostname}${url.pathname}${url.search}`, {
    redirect: 'manual',
  })
}
```

If an allowlist is impossible: resolve DNS, reject private, loopback, link-local and metadata ranges (normalize IPv4-mapped IPv6 first), then connect to the validated IP so a second lookup cannot rebind. On AWS, require IMDSv2.

#### Verification Steps
- [ ] Every server-side fetch of user-influenced URLs checks an allowlist of hosts and schemes
- [ ] Redirects disabled or re-validated on every hop
- [ ] Private, loopback, link-local and metadata addresses unreachable (app check plus network egress rules)
- [ ] Fetched content not reflected to the client as `text/html`

### 4. Authentication & Authorization

#### JWT Token Handling
```typescript
// FAIL: WRONG: localStorage (vulnerable to XSS)
localStorage.setItem('token', token)

// PASS: CORRECT: httpOnly cookies
res.setHeader('Set-Cookie',
  `token=${token}; HttpOnly; Secure; SameSite=Strict; Max-Age=3600`)
```

#### JWT Signing and Verification
HMAC secrets must be random and long (at least 256 bits for HS256), never a human-chosen string like
`"dev-secret-123"`. Pin the accepted algorithm so `alg: none` or algorithm confusion cannot be used, and
check issuer, audience and expiry. `jwt.verify` only checks `exp` when the token has one, so a token
signed without `exp` never expires: pass `maxAge`, which bounds the token's age from its `iat` claim and
rejects tokens that have no `iat` (or reject tokens whose `exp` is missing).

```typescript
import jwt from 'jsonwebtoken'
// Generate once: node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
const secret = process.env.JWT_SECRET
if (!secret || Buffer.byteLength(secret) < 32) {
  throw new Error('JWT_SECRET missing or too short')
}

const claims = jwt.verify(token, secret, {
  algorithms: ['HS256'],          // never accept 'none' or unexpected algorithms
  issuer: 'https://auth.example.com',
  audience: 'my-api',
  maxAge: '15m',                  // rejects tokens with no iat or an iat older than 15m, so a token without exp still expires
})                                 // throws on bad signature, wrong iss/aud, or expired token
```

#### Authorization Checks
```typescript
export async function deleteUser(userId: string, requesterId: string) {
  // ALWAYS verify authorization first
  const requester = await db.users.findUnique({
    where: { id: requesterId }
  })

  // Unknown requester must be denied, not crash with a TypeError
  if (!requester || requester.role !== 'admin') {
    return NextResponse.json(
      { error: 'Forbidden' },
      { status: 403 }
    )
  }

  // Proceed with deletion
  await db.users.delete({ where: { id: userId } })
}
```

#### Row Level Security (Supabase)
```sql
-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Users can only view their own data
CREATE POLICY "Users view own data"
  ON users FOR SELECT
  USING (auth.uid() = id);

-- Users can only update their own data
CREATE POLICY "Users update own data"
  ON users FOR UPDATE
  USING (auth.uid() = id)
  WITH CHECK (auth.uid() = id);

-- RLS limits rows, not columns: keep privilege columns (role, id) out of user reach
REVOKE UPDATE ON users FROM anon, authenticated;
GRANT UPDATE (name, avatar_url) ON users TO authenticated;  -- only self-editable columns
```

Without the column grant, any signed-in user can run `update({ role: 'admin' })` on their own row and pass
the admin check above. Store roles in a table users cannot write (or in `app_metadata`), never in a
self-updatable row.

#### Verification Steps
- [ ] Tokens stored in httpOnly cookies (not localStorage)
- [ ] JWT secret is random and at least 256 bits; verification pins `algorithms`, checks `iss`/`aud`, and enforces expiry (`maxAge`, or `exp` required)
- [ ] Authorization checks before sensitive operations (deny when the user or role is missing)
- [ ] Row Level Security enabled in Supabase
- [ ] Role-based access control implemented
- [ ] Session management secure

### 5. XSS Prevention

#### Sanitize HTML
```typescript
import DOMPurify from 'isomorphic-dompurify'

// ALWAYS sanitize user-provided HTML
function renderUserContent(html: string) {
  const clean = DOMPurify.sanitize(html, {
    ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'p'],
    ALLOWED_ATTR: []
  })
  return <div dangerouslySetInnerHTML={{ __html: clean }} />
}
```

#### Server-Rendered Output (Express and other non-React responses)

Encode untrusted data for the context it lands in. Express `res.send(string)` defaults to `text/html`, so
reflected input becomes markup on your origin.

```typescript
import escapeHtml from 'escape-html'

// FAIL: WRONG: reflected as HTML
res.send(`<p>Hello ${req.query.name}</p>`)

// PASS: CORRECT: HTML-encode for HTML context, or don't serve it as HTML at all
res.send(`<p>Hello ${escapeHtml(String(req.query.name ?? ''))}</p>`)
res.type('text/plain').send(untrustedText)
res.json(data) // application/json
```

#### Content Security Policy

Start strict and loosen only with a documented removal plan. Do not default to
`'unsafe-inline'` or `'unsafe-eval'`; they neutralize much of CSP's protection
and should be treated as temporary compatibility debt.

```typescript
// next.config.js
const securityHeaders = [
  {
    key: 'Content-Security-Policy',
    value: `
      default-src 'self';
      base-uri 'self';
      object-src 'none';
      frame-ancestors 'none';
      script-src 'self';
      style-src 'self';
      img-src 'self' data: https:;
      font-src 'self';
      connect-src 'self' https://api.example.com;
    `.replace(/\s{2,}/g, ' ').trim()
  }
]
```

#### Verification Steps
- [ ] User-provided HTML sanitized
- [ ] Server-rendered output encoded for its context; untrusted text served as `text/plain` or JSON, not `text/html`
- [ ] CSP headers configured
- [ ] No unvalidated dynamic content rendering
- [ ] React's built-in XSS protection used

### 6. CSRF Protection

#### CSRF Tokens
```typescript
import { csrf } from '@/lib/csrf'

export async function POST(request: Request) {
  const token = request.headers.get('X-CSRF-Token')

  if (!csrf.verify(token)) {
    return NextResponse.json(
      { error: 'Invalid CSRF token' },
      { status: 403 }
    )
  }

  // Process request
}
```

#### SameSite Cookies
SameSite is defense in depth, not a replacement for CSRF tokens. `Strict` also drops the cookie on
top-level navigation from other sites (e.g. links into your app); `Lax` is the usual choice for session
cookies, but still sends them on cross-site top-level navigations (a link or redirect using GET), so GET must
never change state.

```typescript
res.setHeader('Set-Cookie',
  `session=${sessionId}; HttpOnly; Secure; SameSite=Strict`)
```

#### Verification Steps
- [ ] CSRF tokens on state-changing operations
- [ ] SameSite=Lax or Strict on session cookies, as defense in depth alongside tokens (not instead of them)
- [ ] No state changes on GET
- [ ] Double-submit cookie pattern (if used) is the signed variant, bound to the session -- not the naive one

### 7. Rate Limiting

#### API Rate Limiting
```typescript
import rateLimit from 'express-rate-limit'

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  limit: 100, // 100 requests per window (`max` before v7)
  message: 'Too many requests'
})

// Apply to routes
app.use('/api/', limiter)
```

#### Expensive Operations
```typescript
// Aggressive rate limiting for searches
const searchLimiter = rateLimit({
  windowMs: 60 * 1000, // 1 minute
  limit: 10, // 10 requests per minute
  message: 'Too many search requests'
})

app.use('/api/search', searchLimiter)
```

#### Verification Steps
- [ ] Rate limiting on all API endpoints
- [ ] Stricter limits on expensive operations
- [ ] IP-based rate limiting
- [ ] User-based rate limiting (authenticated)

### 8. Sensitive Data Exposure

#### Logging
```typescript
// FAIL: WRONG: Logging sensitive data
console.log('User login:', { email, password })
console.log('Payment:', { cardNumber, cvv })

// PASS: CORRECT: Redact sensitive data
console.log('User login:', { email, userId })
console.log('Payment:', { last4: card.last4, userId })
```

#### Error Messages
```typescript
// FAIL: WRONG: Exposing internal details
catch (error) {
  return NextResponse.json(
    { error: error.message, stack: error.stack },
    { status: 500 }
  )
}

// PASS: CORRECT: Generic error messages
catch (error) {
  console.error('Internal error:', error)
  return NextResponse.json(
    { error: 'An error occurred. Please try again.' },
    { status: 500 }
  )
}
```

#### Verification Steps
- [ ] No passwords, tokens, or secrets in logs
- [ ] Error messages generic for users
- [ ] Detailed errors only in server logs
- [ ] No stack traces exposed to users

### 9. Blockchain Security (Solana)

#### Wallet Verification
```typescript
// @solana/web3.js has no `verify` export -- use tweetnacl (ed25519) + bs58.
// Solana public keys and signatures are base58, not base64.
import nacl from 'tweetnacl'
import bs58 from 'bs58'
import { PublicKey } from '@solana/web3.js'

async function verifyWalletOwnership(
  publicKey: string,
  signature: string,
  message: string
) {
  try {
    const isValid = nacl.sign.detached.verify(
      new TextEncoder().encode(message),
      bs58.decode(signature),
      new PublicKey(publicKey).toBytes()
    )
    return isValid
  } catch (error) {
    return false
  }
}
```

#### Transaction Verification
```typescript
async function verifyTransaction(transaction: Transaction) {
  // Verify recipient
  if (transaction.to !== expectedRecipient) {
    throw new Error('Invalid recipient')
  }

  // Verify amount
  if (transaction.amount > maxAmount) {
    throw new Error('Amount exceeds limit')
  }

  // Verify user has sufficient balance
  const balance = await getBalance(transaction.from)
  if (balance < transaction.amount) {
    throw new Error('Insufficient balance')
  }

  return true
}
```

#### Verification Steps
- [ ] Wallet signatures verified
- [ ] Transaction details validated
- [ ] Balance checks before transactions
- [ ] No blind transaction signing

### 10. Dependency Security

#### Regular Updates
```bash
# Check for vulnerabilities
npm audit

# Fix automatically fixable issues
npm audit fix

# Update dependencies
npm update

# Check for outdated packages
npm outdated
```

#### Lock Files
```bash
# ALWAYS commit lock files
git add package-lock.json

# Use in CI/CD for reproducible builds
npm ci  # Instead of npm install
```

#### Verification Steps
- [ ] Dependencies up to date
- [ ] No known vulnerabilities (npm audit clean)
- [ ] Lock files committed
- [ ] Dependabot enabled on GitHub
- [ ] Regular security updates

## Security Testing

### Automated Security Tests
```typescript
// Test authentication
test('requires authentication', async () => {
  const response = await fetch('/api/protected')
  expect(response.status).toBe(401)
})

// Test authorization
test('requires admin role', async () => {
  const response = await fetch('/api/admin', {
    headers: { Authorization: `Bearer ${userToken}` }
  })
  expect(response.status).toBe(403)
})

// Test input validation
test('rejects invalid input', async () => {
  const response = await fetch('/api/users', {
    method: 'POST',
    body: JSON.stringify({ email: 'not-an-email' })
  })
  expect(response.status).toBe(400)
})

// Test rate limiting
test('enforces rate limits', async () => {
  const requests = Array(101).fill(null).map(() =>
    fetch('/api/endpoint')
  )

  const responses = await Promise.all(requests)
  const tooManyRequests = responses.filter(r => r.status === 429)

  expect(tooManyRequests.length).toBeGreaterThan(0)
})
```

## Pre-Deployment Security Checklist

Before ANY production deployment:

- [ ] **Secrets**: No hardcoded secrets; env vars at minimum, secrets manager preferred in production
- [ ] **Input Validation**: All user inputs validated
- [ ] **SQL Injection**: All queries parameterized
- [ ] **Code/Command Injection**: No `eval`/`new Function`/`vm` on user data; no shell `exec` with interpolated input
- [ ] **SSRF**: Outbound fetches of user-supplied URLs allowlisted, redirects disabled, internal/metadata IPs blocked
- [ ] **XSS**: User content sanitized; server output context-encoded, untrusted text not served as `text/html`
- [ ] **CSRF**: Protection enabled
- [ ] **Authentication**: Proper token handling; strong random JWT secret, algorithm pinned
- [ ] **Authorization**: Role checks in place
- [ ] **Rate Limiting**: Enabled on all endpoints
- [ ] **HTTPS**: Enforced in production
- [ ] **Security Headers**: CSP, X-Frame-Options configured
- [ ] **Error Handling**: No sensitive data in errors
- [ ] **Logging**: No sensitive data logged
- [ ] **Dependencies**: Up to date, no vulnerabilities
- [ ] **Row Level Security**: Enabled in Supabase
- [ ] **CORS**: Properly configured
- [ ] **File Uploads**: Validated (size, extension, magic bytes), renamed, stored outside webroot
- [ ] **Wallet Signatures**: Verified (if blockchain)

## Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Next.js Security](https://nextjs.org/docs/security)
- [Supabase Security](https://supabase.com/docs/guides/auth)
- [Web Security Academy](https://portswigger.net/web-security)

---

**Remember**: Security is not optional. One vulnerability can compromise the entire platform. When in doubt, err on the side of caution.

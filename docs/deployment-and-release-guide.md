# OriginSpark-MCP Step-by-Step Real-World Launch & Publishing Guide

**Product:** `origin-spark-mcp` v1.0.0 · **Vendor:** [Hazer Tec.](https://hazer.in) · **Founder:** [Akash DV](https://github.com/theakashdv) ([LinkedIn](https://www.linkedin.com/in/theakashdv))  
**Endpoints:** [originspark.hazer.in](https://originspark.hazer.in) · [`originspark.mcp.hazer.in/mcp`](https://originspark.mcp.hazer.in/mcp) · **Support:** `help@hazer.in` · `contact@hazer.in`

---

## Step 1 · Pre-Release Verification Gate (Local Workspace)

Before pushing or publishing any registry artifact:

```powershell
# 1. Regenerate canonical skill sync into packages/npm/
node packages/npm/scripts/build.mjs

# 2. Run static analysis & security checks
.\.venv\Scripts\ruff.exe check src tests skills
.\.venv\Scripts\bandit.exe -r src -q

# 3. Run full Python + Node test suites
.\.venv\Scripts\pytest.exe -v
node --test packages/npm/tests/cli.test.mjs

# 4. Build artifacts cleanly & validate distributions
Remove-Item -Recurse -Force dist -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m build --no-isolation
.\.venv\Scripts\twine.exe check dist/*
Push-Location packages\npm; npm pack; Pop-Location
```

Do NOT publish if any test, lint rule, or wheel/npm smoke check fails.

---

## Step 2 · Publish Source & Tagged Release to GitHub (`Hazertec/originspark`)

```bash
# 1. Initialize remote origin under Hazertec org
git init
git remote add origin https://github.com/Hazertec/originspark.git

# 2. Inspect tracked files (confirm .gitignore excludes .venv/, .tmp/, *.tgz, /dist/, secrets)
git status

# 3. Commit release candidate and tag v1.0.0
git add .
git commit -m "chore(release): OriginSpark-MCP v1.0.0 (267 skills, 40 MCP tools, 120-slot wave orchestrator)"
git branch -M main
git push -u origin main

# 4. Push signed/annotated release tag (triggers .github/workflows/release.yml if configured)
git tag -a v1.0.0 -m "OriginSpark-MCP v1.0.0 by Hazer Tec."
git push origin v1.0.0
```

Configure GitHub repository Trusted Publishers (OIDC) or encrypted secrets (`PYPI_API_TOKEN`, `NPM_TOKEN`) in **Settings -> Environments / Secrets** before enabling automated release workflows.

---

## Step 3 · Publish Python Package to PyPI (`pip` / `pipx` / `uvx`)

1. Verify ownership of `origin-spark-mcp` on `https://pypi.org` (never publish until approved by maintainer `ceo@hazer.in`).
2. Configure `~/.pypirc` or Trusted Publishing on PyPI (`Hazertec/originspark`, workflow `.github/workflows/release.yml`).
3. Upload verified distributions:
   ```bash
   python -m twine upload dist/*
   ```
4. Smoke test fresh installation from PyPI in a temporary directory:
   ```bash
   uvx origin-spark-mcp@1.0.0 doctor --json
   pipx install origin-spark-mcp==1.0.0
   originspark-mcp --version
   ```

---

## Step 4 · Publish Node.js Package to npm (`npx origin-spark-mcp`)

1. Authenticate with an npm account authorized for `origin-spark-mcp` with 2FA enabled:
   ```bash
   npm login
   ```
2. Sync, test, and publish from `packages/npm/`:
   ```bash
   cd packages/npm
   npm run build
   npm test
   npm publish --access public
   ```
3. Smoke test from a clean folder:
   ```bash
   npx -y origin-spark-mcp@1.0.0 --version
   npx -y origin-spark-mcp@1.0.0 doctor --json
   ```

---

## Step 5 · Deploy Hosted Streamable HTTP Server (`originspark.mcp.hazer.in`)

1. **Build and run the hardened non-root container** (`Dockerfile`):
   ```bash
   docker build -t origin-spark-mcp:1.0.0 .
   docker run -d --name originspark-mcp \
     --restart unless-stopped \
     -p 127.0.0.1:8765:8765 \
     -e ORIGINSPARK_HOST=0.0.0.0 \
     -e ORIGINSPARK_PORT=8765 \
     origin-spark-mcp:1.0.0
   ```
2. **DNS & TLS Reverse Proxy** (`originspark.mcp.hazer.in`):
   - Create an `A`/`CNAME` DNS record for `originspark.mcp.hazer.in` pointing to your ingress host and `originspark.hazer.in` to your documentation portal.
   - Terminate HTTPS (Let's Encrypt / Cloudflare / Nginx / Caddy) forwarding `/mcp` and `/health` to `http://127.0.0.1:8765`, disabling buffering (`proxy_buffering off`) for Streamable HTTP streaming responses, and enforcing rate limits & auth headers where private workspaces are enabled.
3. **Verify Production Readiness**:
   ```bash
   curl -fsS https://originspark.mcp.hazer.in/health
   ```

---

## Step 6 · Connect End-User AI Clients

End users install and connect cleanly without cloning manually:

```bash
# Automatic client config writer (with .bak backup & opt-in host adapter rules):
originspark-mcp install --client claude --launcher uvx --with-rules
originspark-mcp install --client antigravity --launcher npx --with-rules
originspark-mcp install --client vscode --launcher npx --with-rules
originspark-mcp install --client cursor --launcher npx --with-rules
originspark-mcp install --client codex --launcher uvx --with-rules
```

Once connected, users run:
> `"Create using OriginSpark."` with their requirements, logo/banner paths, tagline, and brand details.

---

## Contact & Escalation

- **Founder / CEO:** Akash DV (`ceo@hazer.in`) · [github.com/theakashdv](https://github.com/theakashdv) · [linkedin.com/in/theakashdv](https://www.linkedin.com/in/theakashdv)
- **Organization:** [Hazer Tec.](https://hazer.in) · [github.com/Hazertec](https://github.com/Hazertec)
- **Emails:** General `contact@hazer.in` · Support `help@hazer.in` · Careers `carrer@hazer.in` · Partnerships `collab@hazer.in`

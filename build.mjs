#!/usr/bin/env node
// Builds both plugins from src/ and fails on anything that would drift, mislead or be refused at submission.
// CI copies the Claude build to the release branch, which the directory reads, so it is written to the repo root and committed. ChatGPT takes a ZIP, so its build stays in dist/.
// node build.mjs           build the Claude plugin into the repo root and the ChatGPT plugin into dist/chatgpt-plugin
// node build.mjs --zip     also write dist/auto-dev-openai-plugin.zip, the file to upload to OpenAI
// node build.mjs --live    also compare prices.json with https://www.auto.dev/pricing
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = dirname(fileURLToPath(import.meta.url))
const src = join(root, 'src'), dist = join(root, 'dist')
const prices = JSON.parse(readFileSync(join(root, 'prices.json'), 'utf8'))
const P = prices.usd_per_call
const usd = (n) => '$' + String(+n.toFixed(4)).replace(/^(\d+\.\d)$/, '$10')
const problems = []
const check = (ok, message) => { if (!ok) problems.push(message) }

// Which scripts each skill ships. The same file goes everywhere, so results never differ.
const SCRIPTS = {
  'deal-check': ['market.py', 'loan.py'], 'find-cars': ['market.py'], 'vehicle-data': ['loan.py'], 'vehicle-lists': ['vins.py'],
  'dealer-desk': ['market.py', 'vins.py', 'loan.py'], 'lender-desk': ['market.py', 'vins.py', 'loan.py'], 'insurance-desk': ['market.py', 'vins.py'],
  'fleet-desk': ['market.py', 'vins.py'], 'market-report': ['market.py'],
}
const TOOLS = ['auto_apr', 'auto_build', 'auto_dealers', 'auto_decode', 'auto_docs', 'auto_incentives', 'auto_listings', 'auto_open_recalls', 'auto_payments', 'auto_photos', 'auto_plate', 'auto_recalls', 'auto_specs', 'auto_taxes', 'auto_tco', 'auto_values']

// Decode, three listing pages, and the six cost and record calls.
const dealCheck = (plan) => ['decode', 'listings', 'listings', 'listings', 'values', 'taxes', 'payments', 'tco', 'openrecalls', 'build'].reduce((sum, k) => sum + (P[k][plan] ?? 0), 0)

function price(key) {
  if (key === 'dealcheck') return '$' + (Math.ceil(Math.max(dealCheck('growth'), dealCheck('scale')) * 20) / 20).toFixed(2)
  const p = P[key]
  if (!p) throw new Error(`no price for ${key}`)
  return null
}

function render(text, platform) {
  const other = platform === 'claude' ? 'chatgpt' : 'claude'
  return text
    .replace(/\{\{(limits|market|batch)\}\}/g, (_, f) => readFileSync(join(src, `shared/${f}.md`), 'utf8').trim())
    .replace(new RegExp(`\\{\\{${other}\\}\\}[\\s\\S]*?\\{\\{end\\}\\}`, 'g'), '')
    .replace(new RegExp(`\\{\\{${platform}\\}\\}\\n?([\\s\\S]*?)\\{\\{end\\}\\}`, 'g'), '$1')
    .replace(/\{\{price:(\w+)\}\} \| \|/g, (_, k) => `${P[k].growth ? usd(P[k].growth) : 'not included'} | ${usd(P[k].scale)} |`)
    .replace(/\{\{price:(\w+)\}\} per page \| \|/g, (_, k) => `${usd(P[k].growth)} a page | ${usd(P[k].scale)} a page |`)
    .replace(/\{\{price:(\w+)\}\}/g, (_, k) => price(k) ?? usd(P[k].growth ?? P[k].scale))
    .replaceAll('{{plan:trial}}', '$' + prices.plans_usd_per_month.trial_once)
    .replaceAll('{{plan:growth}}', '$' + prices.plans_usd_per_month.growth)
    .replaceAll('{{plan:scale}}', '$' + prices.plans_usd_per_month.scale)
    .replaceAll('{{prices_date}}', prices.checked)
    .replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trimEnd() + '\n'
}

function build(platform, out) {
  mkdirSync(out, { recursive: true })
  cpSync(join(src, platform), out, { recursive: true })
  const names = readdirSync(join(src, 'skills')).sort()
  for (const name of names) {
    const from = join(src, 'skills', name), to = join(out, 'skills', name)
    mkdirSync(to, { recursive: true })
    const text = render(readFileSync(join(from, 'SKILL.md'), 'utf8'), platform)
    writeFileSync(join(to, 'SKILL.md'), text)
    for (const part of ['references', 'assets']) {
      if (!existsSync(join(from, part))) continue
      mkdirSync(join(to, part), { recursive: true })
      for (const f of readdirSync(join(from, part))) {
        if (f.endsWith('.md')) writeFileSync(join(to, part, f), render(readFileSync(join(from, part, f), 'utf8'), platform))
        else cpSync(join(from, part, f), join(to, part, f))
      }
    }
    if (platform === 'chatgpt') { mkdirSync(join(to, 'agents'), { recursive: true }); cpSync(join(from, 'agents/openai.yaml'), join(to, 'agents/openai.yaml')) }
    for (const s of SCRIPTS[name] ?? []) {
      mkdirSync(join(to, 'scripts'), { recursive: true })
      cpSync(join(src, 'shared', s), join(to, 'scripts', s))
    }
    verify(platform, name, text, to, names)
  }
  return names
}

function verify(platform, name, text, dir, names) {
  const at = `${platform}/${name}`
  const head = text.match(/^---\nname: (.+)\ndescription: (.+)\n---\n/)
  check(head, `${at}: front matter must be name, then a one-line description`)
  if (head) {
    check(head[1] === name, `${at}: name doesn't match its folder`)
    check(head[2].length <= 1024, `${at}: description is ${head[2].length} characters; the limit is 1,024`)
    check(!/: /.test(head[2]), `${at}: a colon and space in the description breaks YAML`)
  }
  check(text.split('\n').length <= 200, `${at}: over 200 lines; long skills help less`)
  check(!/\{\{|\}\}/.test(text), `${at}: template marker left behind`)
  for (const [, t] of text.matchAll(/`(auto_\w+)`/g)) check(TOOLS.includes(t), `${at}: unknown tool ${t}`)
  for (const [, n] of text.matchAll(/\(([a-z]+-[a-z]+)(?:, [a-z]+-[a-z]+)*\)/g)) check(names.includes(n), `${at}: points to missing skill ${n}`)
  for (const [, f] of text.matchAll(/(?:`|python3 )((?:scripts|references|assets)\/[\w.-]+)/g)) check(existsSync(join(dir, f)), `${at}: ${f} is missing`)
  if (platform === 'chatgpt') {
    const talk = text.match(/\$0\.\d+|\$\d+ a month|\bfree plan\b|\bpaid plan\b|\bGrowth\b|\bon Scale\b|\bScale\b|\btrial\b|auto\.dev\/pricing/i)
    check(!talk, `${at}: plan or price talk ("${talk?.[0]}"); OpenAI refuses it`)
  }
}

// Both are build output only, so a skill removed from src/ leaves nothing behind.
rmSync(join(root, 'skills'), { recursive: true, force: true })
rmSync(join(dist, 'chatgpt-plugin'), { recursive: true, force: true })
// An old ZIP next to a new build would be the wrong file to upload.
rmSync(join(dist, 'auto-dev-openai-plugin.zip'), { force: true })
const claude = build('claude', root)
build('chatgpt', join(dist, 'chatgpt-plugin'))

const walk = (d) => readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]))
// The repo is public, and a large file in the build output is held for review.
const shipped = readdirSync(root).filter((f) => !['.git', 'dist', 'node_modules'].includes(f)).flatMap((f) => (statSync(join(root, f)).isDirectory() ? walk(join(root, f)) : [join(root, f)]))
for (const f of shipped) check(/\.(png|woff2?)$/.test(f) || statSync(f).size < 256 * 1024, `${f} is over 256 KiB; Anthropic holds it for review`)
const manifests = [JSON.parse(readFileSync(join(root, '.claude-plugin/plugin.json'), 'utf8')), JSON.parse(readFileSync(join(dist, 'chatgpt-plugin/plugin.json'), 'utf8'))]
for (const n of claude) check(`${manifests[1].name}:${n}`.length <= 64, `chatgpt/${n}: plugin and skill name together pass 64 characters`)
// A new user is on Free, so the first thing they tap must work there.
const PAID = /recall|value|worth|payment|\bapr\b|tax|fees|plate|rebate|incentive|cost to own|options|specs/i
for (const p of manifests[1].extensions['com.openai'].interface.defaultPrompt) check(!PAID.test(p), `chatgpt: starter prompt "${p}" needs a paid plan`)
for (const n of claude) check(!PAID.test(readFileSync(join(src, 'skills', n, 'agents/openai.yaml'), 'utf8').match(/default_prompt: (.*)/)[1]), `${n}: its default prompt needs a paid plan`)
const cases = manifests[1].extensions['com.openai'].review.test_cases
check(cases.positive.length === 5 && cases.negative.length === 3, 'chatgpt: review needs exactly 5 positive and 3 negative test cases')

for (const t of ['test_scripts.py']) {
  try { execFileSync('python3', [join(root, 'evals', t)], { stdio: 'pipe' }) } catch (e) { problems.push(`${t} failed:\n${e.stdout}${e.stderr}`) }
}

if (process.argv.includes('--live')) {
  let html = ''
  try {
    html = execFileSync('curl', ['-sfL', '--max-time', '30', 'https://www.auto.dev/pricing'], { encoding: 'utf8', maxBuffer: 64e6 })
  } catch { problems.push("couldn't read https://www.auto.dev/pricing, so prices weren't checked") }
  if (html) for (const n of Object.values(prices.plans_usd_per_month)) check(html.includes('$' + n), `plan price $${n} isn't on the pricing page`)
  if (html) for (const [k, v] of Object.entries(P)) for (const n of Object.values(v)) check(html.includes(usd(n)) || html.includes(String(n)), `price of ${k} (${usd(n)}) isn't on the pricing page`)
}

const start = Date.now() - 10 * 60 * 1000
for (const f of walk(dist)) if (statSync(f).mtimeMs < start) console.warn(`! ${f} wasn't written by this build; remove it by hand if it's a leftover`)

if (process.argv.includes('--zip') && !problems.length) {
  const zip = join(dist, 'auto-dev-openai-plugin.zip')
  rmSync(zip, { force: true })
  execFileSync('zip', ['-r', '-X', '-q', zip, '.', '-x', '*.DS_Store'], { cwd: join(dist, 'chatgpt-plugin') })
  console.log(`✓ wrote ${zip}`)
}

if (problems.length) { console.error(problems.map((p) => '✗ ' + p).join('\n')); process.exit(1) }
console.log(`✓ built ${claude.length} skills for each plugin: ${claude.join(', ')}`)

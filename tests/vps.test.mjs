import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { run } from '../node/vps.mjs'

test('CPU is already a percentage, null points are excluded', async () => {
  const result = await run(['load', '1'], async () => ({
    points: [{ time: 3, cpu: 30, mem: 1, maxmem: 4 }, { time: 2, cpu: 0 }, { time: 4, cpu: null }],
  }))
  assert.deepEqual(result, { samples: 2, average_cpu_percent: 15, peak_cpu_percent: 30, last_memory_percent: 25 })
})

test('no samples are not a zero reading', async () => {
  await assert.rejects(run(['load', '1'], async () => ({ points: [] })), /No CPU/)
})

test('backup uses preview, explicit apply and no-op', async () => {
  let state = { available: true, enabled: false, keep: 2 }
  let writes = 0
  async function api(path, body) {
    if (!body) return state
    writes++
    assert.equal(path, '1/backups/settings')
    state = { ...state, ...body }
  }
  const args = ['backup', '1', 'weekly']
  assert.equal((await run(args, api)).action, 'preview')
  assert.equal(writes, 0)
  assert.equal((await run([...args, '--apply'], api)).action, 'configured')
  assert.equal((await run([...args, '--apply'], api)).action, 'unchanged')
  assert.equal(writes, 1)
})

test('invalid inputs never write', async () => {
  await assert.rejects(run(['backup', '1', 'daily', '--apply'], async () => ({ available: true, keep: 0 })))
  await assert.rejects(run(['load', '1/stop'], () => assert.fail()))
})

test('n8n projection omits private fields', () => {
  const workflow = JSON.parse(readFileSync(new URL('../n8n/vps.json', import.meta.url)))
  const code = workflow.nodes.find(n => n.name === 'VM summaries').parameters.jsCode
  const vm = { id: 1, name: 'demo', status: 'running' }
  const input = { first: () => ({ json: { data: [{ ...vm, secret: 'private' }] } }) }
  assert.deepEqual(new Function('$input', code)(input), [{ json: vm }])
})

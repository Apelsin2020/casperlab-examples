import { pathToFileURL } from 'node:url'

export async function request(path, body) {
  const token = process.env.CASPERLAB_API_TOKEN
  if (!token || /[^!-~]/.test(token)) throw new Error('Set CASPERLAB_API_TOKEN')
  const response = await fetch('https://lk.casperlab.ru/api/vms/' + path, {
    method: body ? 'PUT' : 'GET',
    headers: { Authorization: 'Bearer ' + token, Accept: 'application/json', 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body),
    redirect: 'manual',
    signal: AbortSignal.timeout(30000),
  })
  if (!response.ok) throw new Error('CasperLab HTTP ' + response.status)
  return response.json()
}

export async function run(args, api = request) {
  const [command, id, option, apply] = args
  if (!/^[1-9]\d*$/.test(id ?? '') || !Number.isSafeInteger(Number(id))) throw new Error('Invalid VM ID')
  if (command === 'load' && args.length === 2) {
    const { points } = await api(id + '/stats?timeframe=hour')
    const samples = points.filter(p => Number.isFinite(p.cpu))
    if (!samples.length) throw new Error('No CPU samples available')
    const latest = samples.reduce((a, b) => a.time > b.time ? a : b)
    return {
      samples: samples.length,
      average_cpu_percent: Number((samples.reduce((sum, p) => sum + p.cpu, 0) / samples.length).toFixed(2)),
      peak_cpu_percent: Math.max(...samples.map(p => p.cpu)),
      last_memory_percent: Number.isFinite(latest.mem) && latest.maxmem > 0
        ? Number((latest.mem * 100 / latest.maxmem).toFixed(2)) : null,
    }
  }
  if (command !== 'backup' || !['daily', 'weekly'].includes(option) ||
      args.length > 4 || (apply !== undefined && apply !== '--apply')) {
    throw new Error('Usage: load ID | backup ID daily|weekly [--apply]')
  }
  const path = id + '/backups'
  const state = await api(path)
  if (state.available !== true || !Number.isInteger(state.keep) || state.keep <= 0)
    throw new Error('Automatic backups unavailable for this VM')
  if (state.enabled === true && state.schedule === option) return { action: 'unchanged' }
  if (!apply) return { action: 'preview', enabled: true, schedule: option }
  await api(path + '/settings', { enabled: true, schedule: option })
  return { action: 'configured', schedule: option }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    console.log(JSON.stringify(await run(process.argv.slice(2))))
  } catch (error) {
    console.error(error.message)
    process.exitCode = 1
  }
}

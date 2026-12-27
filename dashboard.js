const user = 'zeinabsheikhi'
const api = 'https://api.github.com'
const project = user + '/repo-pulse'
const byId = id => document.getElementById(id)
const day = 86400000
const iso = date => new Date(date).toISOString().slice(0, 10)
const colors = ['#c8ff62', '#ad91ff', '#5bcaff', '#ffab70', '#f281b7', '#54ddbc']
let repos = []
let refreshed = 0

async function get(url, csv = false) {
  const response = await fetch(url, { signal: AbortSignal.timeout(15000) })
  if (!response.ok) throw Error(String(response.status))
  return csv ? response.text() : response.json()
}

async function repositories() {
  const result = []
  for (let page = 1; ; page++) {
    const batch = await get(`${api}/users/${user}/repos?sort=updated&per_page=100&page=${page}`)
    result.push(...batch)
    if (batch.length < 100) return result
  }
}

function renderTable() {
  const key = byId('sort').value
  const field = key === 'stars' ? 'stargazers_count' : key
  const sorted = [...repos].sort((a,b) => key === 'updated'
    ? b.updated_at.localeCompare(a.updated_at)
    : b[field] - a[field])
  const max = Math.max(1, ...repos.map(repo => repo.size))
  byId('rows').replaceChildren()
  for (const repo of sorted) {
    const row = byId('rows').insertRow()
    const link = document.createElement('a')
    link.href = repo.html_url
    link.textContent = repo.name + ' ↗'
    row.insertCell().append(link)
    row.insertCell().textContent = repo.language || '—'
    const bar = document.createElement('meter')
    bar.max = max
    bar.value = repo.size
    bar.setAttribute('aria-label', 'Repository size in KB')
    row.insertCell().append(bar, repo.size.toLocaleString() + ' KB')
    row.insertCell().textContent = repo.stargazers_count
    row.insertCell().textContent = repo.forks_count
    row.insertCell().textContent = iso(repo.updated_at)
  }
}

function languages() {
  const counts = new Map()
  for (const {language} of repos) {
    const name = language || 'Unspecified'
    counts.set(name, (counts.get(name) || 0) + 1)
  }
  const legend = document.createElement('ul')
  const stops = []
  let end = 0
  for (const [name, count] of [...counts].sort((a,b) => b[1] - a[1])) {
    const color = colors[stops.length] || `hsl(${stops.length * 137} 70% 68%)`
    const percent = count * 100 / repos.length
    stops.push(`${color} ${end}% ${end + percent}%`)
    end += percent
    const item = document.createElement('li')
    const label = document.createElement('span')
    const dot = document.createElement('i')
    dot.style.background = color
    label.append(dot, name)
    item.append(label, percent.toFixed(1).replace(/\.0$/, '') + '%')
    legend.append(item)
  }
  const ring = document.createElement('div')
  ring.className = 'ring'
  ring.style.background = `conic-gradient(${stops.join(',')})`
  ring.innerHTML = `<div><b>${counts.size - Number(counts.has('Unspecified'))}</b><small>Languages</small></div>`
  byId('languages').replaceChildren(ring, legend)
}

async function historyData(start, today) {
  const files = await get(api + '/repos/' + project + '/contents/data')
  const snapshots = files.filter(file => /^pulse_\d{4}-\d\d-\d\d\.csv$/.test(file.name))
    .filter(file => file.name.slice(6,16) >= start && file.name.slice(6,16) < today)
  const results = await Promise.allSettled(snapshots.map(async file => {
    const csv = await get(file.download_url, true)
    const lines = csv.trim().split(/\r?\n/).slice(1)
    const total = lines.reduce((sum,line) => sum + Number(line.split(',')[1]), 0)
    if (!Number.isFinite(total)) throw Error('Invalid snapshot')
    return [file.name.slice(6,16), total]
  }))
  return new Map(results.filter(r => r.status === 'fulfilled').map(r => r.value))
}

function chart(data, today) {
  const host = byId('history')
  const width = host.clientWidth
  const max = Math.max(4, Math.ceil(Math.max(...data.values()) / 4) * 4)
  const x = index => 32 + index * (width - 56) / 29
  let svg = ''
  let previous
  for (let i = 0; i <= 4; i++) {
    const y = 22 + i * 40
    svg += `<path stroke="#29313a" stroke-dasharray="4 4" d="M32 ${y}H${width-16}"/><text x="0" y="${y+4}">${max*(4-i)/4}</text>`
  }
  for (let i = 0; i < 30; i++) {
    const date = iso(Date.parse(today) - (29-i)*day)
    if (i === 29 || i % (width < 440 ? 10 : 6) === 0) {
      const label = new Date(date).toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'})
      svg += `<text x="${x(i)}" y="209" text-anchor="middle">${label}</text>`
    }
    const value = data.get(date)
    if (value === undefined) {
      previous = null
      continue
    }
    const y = 182 - value * 160 / max
    if (previous) svg += `<path stroke="#c8ff62" stroke-width="2.5" d="M${previous}L${x(i)} ${y}"/>`
    previous = x(i) + ' ' + y
    svg += `<circle cx="${x(i)}" cy="${y}" r="5" fill="#c8ff62"><title>${date} · ${value} stars</title></circle>`
    if (i === 29) svg += `<text x="${x(i)}" y="${y-10}" text-anchor="end" fill="#c8ff62">${value} ★</text>`
  }
  host.innerHTML = `<svg role="img" aria-label="Daily star totals" viewBox="0 0 ${width} 218">${svg}</svg>`
  byId('coverage').textContent = data.size + (data.size === 1 ? ' day' : ' days') + ' recorded · UTC'
}

let historyCache = new Map()
let lastDay
new ResizeObserver(() => {
  if (lastDay) chart(historyCache, lastDay)
}).observe(byId('history'))

async function refresh() {
  if (byId('refresh').disabled) return
  byId('refresh').disabled = true
  const now = Date.now()
  const today = iso(now)
  const start = iso(now - 29 * day)
  const [list, profile, commits, history] = await Promise.allSettled([
    repositories(), get(api + '/users/' + user),
    get(api + '/search/commits?q=author:' + user + '+is:public+author-date:' + start + '..' + today + '&per_page=1'),
    historyData(start, today)
  ])
  const errors = []
  if (profile.value) byId('followers').textContent = profile.value.followers
  else errors.push('followers')
  if (commits.value && !commits.value.incomplete_results) byId('commits').textContent = commits.value.total_count
  else errors.push('commits')
  if (history.value) historyCache = history.value
  else errors.push('history')
  if (list.value) {
    repos = list.value
    const stars = repos.reduce((sum,repo) => sum + repo.stargazers_count, 0)
    byId('repos').textContent = repos.length
    byId('stars').textContent = stars
    renderTable()
    languages()
    lastDay = today
    historyCache.set(today,stars)
    chart(historyCache,today)
  } else errors.push('repositories')
  refreshed = Date.now()
  byId('status').className = errors.length ? '' : 'live'
  byId('status').textContent = errors.length ? 'Could not refresh ' + errors.join(', ') + '. Retry later.'
    : 'Updated ' + new Date().toLocaleTimeString('en-US') + ' · GitHub'
  byId('refresh').disabled = false
}

byId('sort').onchange = renderTable
byId('refresh').onclick = refresh
setInterval(() => {
  if (!document.hidden && Date.now() - refreshed >= 600000) refresh()
}, 30000)
refresh()

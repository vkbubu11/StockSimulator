// Layout faults of one document: [kind, element, detail]. Scrolls each control into view as a user would.
() => {
  const out = [], root = document.documentElement, px = Math.round
  const name = e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ' "' + (e.innerText || e.textContent || e.getAttribute('aria-label') || e.value || '').trim().replace(/\s+/g, ' ').slice(0, 40) + '"')
  const shown = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return e.checkVisibility({opacityProperty: true}) && r.width > 1 && r.height > 1 && s.visibility === 'visible' && +s.opacity > .1 && !e.closest('[inert],[data-testid=stToolbar]') && !(e.closest('[data-testid=stSidebar]') && r.right <= 0) }
  const scrollsX = e => { for (let p = e; p && p !== document.body; p = p.parentElement) if (/auto|scroll/.test(getComputedStyle(p).overflowX) && p.scrollWidth > p.clientWidth + 1 && !p.matches('[data-testid=stMain],[data-testid=stAppScrollToBottomContainer]')) return p }
  const dialog = document.querySelector('dialog[open]')
  for (const e of [root, document.body, ...document.querySelectorAll('[data-testid=stMain]')])
    if (e.scrollWidth > e.clientWidth + 1) out.push(['page-scroll', name(e).slice(0, 20), e.scrollWidth + '>' + e.clientWidth])

  const controls = [...(dialog || document).querySelectorAll('button,a[href],input,select,textarea,summary,label[data-baseweb],[role=slider],[role=button],[role=combobox]')].filter(shown)
  for (const e of controls) {
    if (e.matches('input') && e.closest('label[data-baseweb]')) continue // the visible label is the control
    if (e.matches('input') && [e.parentElement, e.parentElement.parentElement].some(p => p.clientWidth <= 1 || getComputedStyle(p).clipPath !== 'none')) continue // screen-reader copy
    e.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'})
    const r = e.getBoundingClientRect()
    if (r.left < -1 || r.right > innerWidth + 1) { out.push(['cut-control', name(e), px(r.left) + '..' + px(r.right) + ' of ' + innerWidth]); continue }
    const y = Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1), hit = document.elementFromPoint(r.left + r.width / 2, y)
    if (hit && !e.contains(hit) && !hit.contains(e) && !(e.labels && [...e.labels].some(l => l.contains(hit))) && !(hit.parentElement === e.parentElement && e.matches('input')))
      out.push(['covered', name(e), 'by ' + name(hit)])
  }

  // text against text, and text cut off by its own box
  const texts = [], walker = document.createTreeWalker(dialog || document.body, NodeFilter.SHOW_TEXT)
  for (let n; n = walker.nextNode();) {
    const e = n.parentElement
    if (!n.data.trim() || !e || e.closest('script,style,noscript,option,svg:not(.main-svg)') || !shown(e)) continue
    const range = document.createRange(); range.selectNodeContents(n)
    let box = e
    while (box && box !== document.body && getComputedStyle(box).overflowX === 'visible') box = box.parentElement
    const clip = box && box !== document.body ? box.getBoundingClientRect() : null
    for (const r of range.getClientRects()) {
      if (r.width < 2) continue
      if (clip && getComputedStyle(box).overflowX !== 'auto' && getComputedStyle(box).overflowX !== 'scroll' && r.right > clip.right + 2 && !scrollsX(e))
        out.push(['cut-text', name(e), px(r.right - clip.right) + ' px'])
      else if (!clip && r.right > innerWidth + 2) out.push(['cut-text', name(e), px(r.right - innerWidth) + ' px'])
      if (!clip || (r.left < clip.right && r.right > clip.left && r.top < clip.bottom && r.bottom > clip.top)) texts.push([e, r, scrollsX(e)])
    }
  }
  const fixed = e => { for (; e; e = e.parentElement) if (/fixed|sticky/.test(getComputedStyle(e).position) || e.matches('header[data-testid=stHeader]')) return true }
  texts.sort((a, b) => a[1].top - b[1].top)
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length && texts[j][1].top < texts[i][1].bottom; j++) {
    const [a, r] = texts[i], [b, q] = texts[j]
    const w = Math.min(r.right, q.right) - Math.max(r.left, q.left), h = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top)
    if (a !== b && w > 3 && h > Math.min(r.height, q.height) * .35 && !fixed(a) && !fixed(b)) out.push(['overlap', name(a), 'with ' + name(b)])
  }
  document.querySelectorAll('*').forEach(e => { if (e.scrollLeft) e.scrollLeft = 0 })
  return [...new Set(out.map(JSON.stringify))].map(JSON.parse)
}

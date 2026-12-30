// Finds the sentences in a site's terms that bear on what the bot does. Word matching only, no AI: it points at lines, and
// Sam decides what they mean. Used by directions A and B.
(function (root) {
  const QUESTIONS = {
    nrl: [
      { id: 'program', ask: 'May a program read the pages?', find: /\b(robots?|scrap\w+|crawl\w*|spiders?|automated|automatic\w*|data[- ]?min\w+|bots?)\b/gi },
      { id: 'pose', ask: 'May a program pose as a normal browser?', find: /\b(disguis\w+|impersonat\w+|circumvent\w*|misrepresent\w*|mask\w*|interfer\w+)\b/gi },
      { id: 'copy', ask: 'Is copying for personal use allowed?', find: /\b(personal|non-?commercial|private use|domestic)\b/gi },
      { id: 'show', ask: 'May copied stats be shown to others?', find: /\b(publish\w*|distribut\w+|redistribut\w+|reproduc\w+|third part(?:y|ies)|communicat\w+)\b/gi },
    ],
    odds: [
      { id: 'free', ask: 'Does the free plan cover a private hobby?', find: /\b(free (?:plan|tier)|personal|non-?commercial|permitted use)\b/gi },
      { id: 'keep', ask: 'May old prices be kept?', find: /\b(stor(?:e|es|ed|ing|age)|cach\w+|retain\w*|archiv\w+)\b/gi },
      { id: 'show', ask: 'May other people see the prices?', find: /\b(resell\w*|redistribut\w+|third part(?:y|ies)|display\w*|publish\w*|sublicen[sc]\w+)\b/gi },
    ],
  }
  // One entry per sentence, each carrying the clause number it sits under.
  function sentences(text) {
    let clause = ''
    return text.split(/\r?\n/).flatMap(line => {
      const m = line.trim().match(/^((?:\d+\.)+\d*|\d+(?:\.\d+)+)\s+(.*)$/)
      if (m) clause = m[1].replace(/\.$/, '')
      const body = m ? m[2] : line.trim()
      return body.split(/(?<=[.;!?])\s+(?=[A-Z(])/).filter(Boolean).map(s => ({ clause, text: s }))
    })
  }
  function find(site, text) {
    const all = sentences(text)
    return QUESTIONS[site].map(q => {
      const hits = all.map(s => ({ ...s, words: [...new Set((s.text.match(q.find) || []).map(w => w.toLowerCase()))] })).filter(s => s.words.length)
      return { id: q.id, ask: q.ask, hits }
    })
  }
  // Splits a sentence into plain and matched pieces, so a page can highlight without building HTML from pasted text.
  function pieces(text, words) {
    if (!words.length) return [{ text, hit: false }]
    const lower = words.map(w => w.toLowerCase())
    const re = new RegExp(`\\b(${words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})\\b`, 'gi')
    return text.split(re).filter(Boolean).map(t => ({ text: t, hit: lower.includes(t.toLowerCase()) }))
  }
  const api = { QUESTIONS, sentences, find, pieces }
  if (typeof module !== 'undefined' && module.exports) module.exports = api
  else root.Finder = api
})(this)

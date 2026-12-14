function escapeHtml(input: string): string {
  return input
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function renderInline(text: string): string {
  let html = escapeHtml(text)

  html = html.replace(/`([^`\n]+)`/g, '<code>$1</code>')
  html = html.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
  html = html.replace(/__([^_\n]+)__/g, '<strong>$1</strong>')
  html = html.replace(/(^|[\s(«"'])\*([^*\n]+)\*(?=[\s).,!?:;»"']|$)/g, '$1<em>$2</em>')
  html = html.replace(/(^|[\s(«"'])_([^_\n]+)_(?=[\s).,!?:;»"']|$)/g, '$1<em>$2</em>')
  html = html.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>',
  )
  return html
}

export function renderMarkdown(markdown: string): string {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n')
  const output: string[] = []
  let paragraph: string[] = []
  let listType: 'ul' | 'ol' | null = null
  let listItems: string[] = []
  let quote: string[] = []
  let inCode = false
  let codeLines: string[] = []

  const flushParagraph = () => {
    if (!paragraph.length) return
    output.push(`<p>${renderInline(paragraph.join(' '))}</p>`)
    paragraph = []
  }

  const flushList = () => {
    if (!listType || !listItems.length) {
      listType = null
      listItems = []
      return
    }
    output.push(
      `<${listType}>${listItems.map((item) => `<li>${renderInline(item)}</li>`).join('')}</${listType}>`,
    )
    listType = null
    listItems = []
  }

  const flushQuote = () => {
    if (!quote.length) return
    output.push(`<blockquote>${renderInline(quote.join(' '))}</blockquote>`)
    quote = []
  }

  const flushAll = () => {
    flushParagraph()
    flushList()
    flushQuote()
  }

  for (const rawLine of lines) {
    const line = rawLine.replace(/\s+$/, '')
    const trimmed = line.trim()

    if (trimmed.startsWith('```')) {
      flushAll()
      if (inCode) {
        output.push(`<pre><code>${escapeHtml(codeLines.join('\n'))}</code></pre>`)
        codeLines = []
        inCode = false
      } else {
        inCode = true
      }
      continue
    }

    if (inCode) {
      codeLines.push(line)
      continue
    }

    if (!trimmed) {
      flushAll()
      continue
    }

    const heading = /^(#{1,4})\s+(.*)$/.exec(trimmed)
    if (heading && heading[1] && heading[2]) {
      flushAll()
      const level = Math.min(heading[1].length, 4)
      output.push(`<h${level}>${renderInline(heading[2])}</h${level}>`)
      continue
    }

    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      flushAll()
      output.push('<hr />')
      continue
    }

    if (trimmed.startsWith('>')) {
      flushParagraph()
      flushList()
      quote.push(trimmed.replace(/^>\s?/, ''))
      continue
    }

    const unordered = /^[-*•+]\s+(.*)$/.exec(trimmed)
    if (unordered && unordered[1]) {
      flushParagraph()
      flushQuote()
      if (listType !== 'ul') {
        flushList()
        listType = 'ul'
      }
      listItems.push(unordered[1])
      continue
    }

    const ordered = /^\d{1,2}[.)]\s+(.*)$/.exec(trimmed)
    if (ordered && ordered[1]) {
      flushParagraph()
      flushQuote()
      if (listType !== 'ol') {
        flushList()
        listType = 'ol'
      }
      listItems.push(ordered[1])
      continue
    }

    flushList()
    flushQuote()
    paragraph.push(trimmed)
  }

  if (inCode && codeLines.length) {
    output.push(`<pre><code>${escapeHtml(codeLines.join('\n'))}</code></pre>`)
  }
  flushAll()
  return output.join('\n')
}

export function stripMarkdown(markdown: string): string {
  return markdown
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/^#{1,4}\s+/gm, '')
    .replace(/^>\s?/gm, '')
    .replace(/^[-*•+]\s+/gm, '')
    .replace(/^\d{1,2}[.)]\s+/gm, '')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/[*_`#]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

export function withMarkdownTitle(markdown: string, title: string): string {
  const cleanTitle = title.replace(/\s+/g, ' ').trim() || 'Конспект'
  const lines = markdown.split('\n')
  if (lines[0]?.startsWith('# ')) {
    lines[0] = `# ${cleanTitle}`
    return lines.join('\n')
  }
  return `# ${cleanTitle}\n\n${markdown}`
}

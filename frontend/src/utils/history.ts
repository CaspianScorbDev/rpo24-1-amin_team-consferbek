import type { CheckResult, DocumentDetail, EngineName, StructureResult } from '../types.ts'

function engineInfo(document: DocumentDetail) {
  const isLlm = document.engine === 'llm' || document.engine?.startsWith('llm:')
  return {
    engine: (isLlm ? 'llm' : 'local') as EngineName,
    model: document.engine?.startsWith('llm:') ? document.engine.slice(4) : null,
    elapsed_ms: 0,
    warnings: [] as string[],
  }
}

export function restoreNote(document: DocumentDetail): StructureResult {
  return {
    ...engineInfo(document),
    title: document.title,
    markdown: document.result_text,
    source_chars: Array.from(document.source_text).length,
  }
}

export function restoreCheck(document: DocumentDetail): CheckResult {
  // История хранит финальный текст: прежние решения по отдельным правкам не сохраняются.
  return {
    restored: true,
    ...engineInfo(document),
    original: document.result_text,
    corrected: document.result_text,
    edits: [],
    counts: { total: 0, spelling: 0, punctuation: 0, spacing: 0, case: 0, wording: 0 },
    summary: 'Сохранённый результат проверки. Список прежних правок не хранится.',
  }
}

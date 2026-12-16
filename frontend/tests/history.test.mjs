import assert from 'node:assert/strict'
import test from 'node:test'
import { restoreCheck, restoreNote } from '../src/utils/history.ts'
import { applyEdits } from '../src/utils/text.ts'

const document = {
  id: 1,
  title: 'Тема',
  source_text: '📚 Превет!',
  result_text: '📚 Привет!',
  kind: 'check',
  engine: 'llm:qwen3:8b',
}

test('Сохранённая проверка восстанавливает финальный результат для экспорта', () => {
  const result = restoreCheck(document)
  assert.equal(applyEdits(result.original, result.edits, new Set()), document.result_text)
  assert.equal(result.engine, 'llm')
  assert.equal(result.model, 'qwen3:8b')
  assert.deepEqual(result.edits, [])
})

test('Конспект сохраняет Markdown и считает символы как Python', () => {
  const result = restoreNote({ ...document, kind: 'note', result_text: '# Тема\n\nТекст' })
  assert.equal(result.markdown, '# Тема\n\nТекст')
  assert.equal(result.source_chars, 9)
  assert.equal(restoreNote({ ...document, engine: null }).engine, 'local')
})

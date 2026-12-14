import assert from 'node:assert/strict'
import test from 'node:test'
import { applyEdits } from '../src/utils/text.ts'

test('Позиции правок с эмодзи совпадают с позицией символов в Python', () => {
  const text = '📚 Превет,мир!'
  const edits = [
    { id: 1, start: 2, end: 8, replacement: 'Привет' },
    { id: 2, start: 9, end: 9, replacement: ' ' },
  ]
  assert.equal(applyEdits(text, edits, new Set([1, 2])), '📚 Привет, мир!')
  assert.equal(applyEdits(text, edits, new Set([2])), '📚 Превет, мир!')
  assert.equal(applyEdits(text, edits, new Set()), text)
})

import assert from 'node:assert/strict'
import test from 'node:test'
import { draftIssue } from '../src/utils/draft.ts'

test('Пустой черновик подсказывает, как начать', () => {
  assert.match(draftIssue('  \n\t '), /Введите текст/)
})

test('Ограничение учитывает символы Unicode и разрешает ровно 10 000 знаков', () => {
  const text = 'я'.repeat(9999) + '📚'
  assert.equal(draftIssue(text), '')
  assert.match(draftIssue(text + 'а'), /\(1\)/)
})

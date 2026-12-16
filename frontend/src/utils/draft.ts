export const MAX_TEXT_LENGTH = 10_000

export function draftIssue(text: string): string {
  if (!text.trim()) return 'Введите текст, загрузите файл или вставьте пример.'
  const excess = Array.from(text).length - MAX_TEXT_LENGTH
  return excess > 0
    ? 'Превышен лимит в 10 000 знаков. Уберите лишние символы (' +
        excess.toLocaleString('ru-RU') +
        ') или разделите текст на части.'
    : ''
}

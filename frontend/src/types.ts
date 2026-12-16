export type EngineMode = 'auto' | 'llm' | 'local'
export type CheckDepth = 'spelling' | 'punctuation' | 'style'
export type NoteStyle = 'academic' | 'summary' | 'detailed'
export type EngineName = 'llm' | 'local'
export type EditType = 'spelling' | 'punctuation' | 'spacing' | 'case' | 'wording'
export type DocumentKind = 'note' | 'check'

export interface Edit {
  id: number
  start: number
  end: number
  original: string
  replacement: string
  type: EditType
  label: string
  reason: string
}

export interface EditCounts {
  total: number
  spelling: number
  punctuation: number
  spacing: number
  case: number
  wording: number
}

export interface CheckResult {
  restored?: boolean
  engine: EngineName
  model: string | null
  elapsed_ms: number
  warnings: string[]
  original: string
  corrected: string
  edits: Edit[]
  counts: EditCounts
  summary: string
}

export interface StructureResult {
  engine: EngineName
  model: string | null
  elapsed_ms: number
  warnings: string[]
  title: string
  markdown: string
  source_chars: number
}

export interface ComposeResult {
  check: CheckResult
  structure: StructureResult
}

export interface ServiceStatus {
  ready: boolean
  engine: EngineName
  ollama_available: boolean
  model: string
  model_available: boolean
  available_models: string[]
  message: string
  max_text_length: number
}

export interface DocumentSummary {
  id: number
  title: string
  preview: string
  kind: DocumentKind
  engine: string | null
  created_at: string
}

export interface DocumentDetail extends DocumentSummary {
  source_text: string
  result_text: string
}

export interface DocumentList {
  items: DocumentSummary[]
  total: number
}

export interface SaveDocumentPayload {
  title: string
  source_text: string
  result_text: string
  kind: DocumentKind
  engine?: string | null
}

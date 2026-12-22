export interface AgentInstruction {
  id: number
  instruction: string
}

export interface ExampleQuestion {
  id: number
  question: string
  example_sql: string
}

export interface ExampleQuestionTestResult {
  columns: string[]
  rows: Record<string, unknown>[]
}

export interface ColumnMetadata {
  column_name: string
  purpose: string | null
  relations: string | null
}

export interface TableMetadata {
  table_name: string
  purpose: string | null
  columns: ColumnMetadata[]
}

import { useEffect, useState } from 'react'
import {
  haalAgentInstructie,
  haalDatamodel,
  haalVoorbeeldvragen,
  testVoorbeeldvraag,
  verwijderVoorbeeldvraag,
  voegVoorbeeldvraagToe,
  wijzigAgentInstructie,
  wijzigVoorbeeldvraag,
} from '../api/settings'
import type { TableMetadata, ExampleQuestion, ExampleQuestionTestResult } from '../types/settings'
import ArchitectureOverview from './ArchitectureOverview'
import DataModelErd from './DataModelErd'
import ResultTable from './ResultTable'

function SettingsScreen() {
  const [instructionId, setInstructionId] = useState<number | null>(null)
  const [instruction, setInstruction] = useState('')
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [isSaving, setIsSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [isSaved, setIsSaved] = useState(false)

  const [exampleQuestions, setExampleQuestions] = useState<ExampleQuestion[]>([])
  const [newQuestion, setNewQuestion] = useState('')
  const [newSql, setNewSql] = useState('')
  const [questionError, setQuestionError] = useState<string | null>(null)

  const [dataModel, setDataModel] = useState<TableMetadata[]>([])
  const [dataModelError, setDataModelError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    Promise.all([haalAgentInstructie(), haalVoorbeeldvragen(), haalDatamodel()])
      .then(([currentInstruction, questions, tables]) => {
        if (!active) return
        setInstructionId(currentInstruction?.id ?? null)
        setInstruction(currentInstruction?.instruction ?? '')
        setExampleQuestions(questions)
        setDataModel(tables)
      })
      .catch(() => {
        if (active) setLoadError('Instellingen konden niet geladen worden. Controleer of de API bereikbaar is.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  async function saveInstruction(e: React.FormEvent) {
    e.preventDefault()
    setIsSaving(true)
    setSaveError(null)
    setIsSaved(false)
    try {
      const updated = await wijzigAgentInstructie(instruction)
      setInstructionId(updated.id)
      setInstruction(updated.instruction)
      setIsSaved(true)
    } catch (error) {
      setSaveError(error instanceof Error ? error.message : 'Opslaan is mislukt.')
    } finally {
      setIsSaving(false)
    }
  }

  async function addQuestion(e: React.FormEvent) {
    e.preventDefault()
    setQuestionError(null)
    try {
      const added = await voegVoorbeeldvraagToe(newQuestion, newSql)
      setExampleQuestions((prev) => [...prev, added])
      setNewQuestion('')
      setNewSql('')
    } catch (error) {
      setQuestionError(error instanceof Error ? error.message : 'Toevoegen is mislukt.')
    }
  }

  async function deleteQuestion(id: number) {
    try {
      await verwijderVoorbeeldvraag(id)
      setExampleQuestions((prev) => prev.filter((v) => v.id !== id))
    } catch (error) {
      setQuestionError(error instanceof Error ? error.message : 'Verwijderen is mislukt.')
    }
  }

  function replaceQuestion(updated: ExampleQuestion) {
    setExampleQuestions((prev) => prev.map((v) => (v.id === updated.id ? updated : v)))
  }

  if (loading) {
    return <p>Instellingen laden...</p>
  }

  if (loadError) {
    return (
      <p role="alert" className="foutmelding">
        {loadError}
      </p>
    )
  }

  return (
    <div className="instellingen-scherm">
      <h1>Instellingen</h1>

      <section className="instellingen-sectie">
        <h2>Agentinstructie</h2>
        <form onSubmit={saveInstruction}>
          <textarea
            className="agentinstructie-veld"
            value={instruction}
            onChange={(e) => {
              setInstruction(e.target.value)
              setIsSaved(false)
            }}
            rows={6}
            aria-label="Agentinstructie"
            disabled={isSaving}
          />
          {saveError && (
            <p role="alert" className="foutmelding">
              {saveError}
            </p>
          )}
          {isSaved && !saveError && <p className="instellingen-bevestiging">Opgeslagen.</p>}
          <button type="submit" className="primaire-knop" disabled={isSaving}>
            Opslaan
          </button>
        </form>
      </section>

      <section className="instellingen-sectie">
        <h2>Voorbeeldvragen</h2>
        {exampleQuestions.length === 0 ? (
          <p className="leeg-bericht">Nog geen voorbeeldvragen.</p>
        ) : (
          <ul className="voorbeeldvragen-lijst">
            {exampleQuestions.map((v) => (
              <ExampleQuestionRow
                key={v.id}
                exampleQuestion={v}
                onUpdated={replaceQuestion}
                onDelete={() => deleteQuestion(v.id)}
              />
            ))}
          </ul>
        )}

        <form onSubmit={addQuestion} className="voorbeeldvraag-invoer">
          <input
            type="text"
            className="voorbeeldvraag-veld"
            placeholder="Vraag"
            value={newQuestion}
            onChange={(e) => setNewQuestion(e.target.value)}
            aria-label="Nieuwe voorbeeldvraag"
          />
          <textarea
            className="voorbeeldvraag-veld voorbeeldvraag-sql-veld"
            placeholder="Voorbeeld-SQL"
            value={newSql}
            onChange={(e) => setNewSql(e.target.value)}
            rows={2}
            aria-label="Voorbeeld-SQL"
          />
          {questionError && (
            <p role="alert" className="foutmelding">
              {questionError}
            </p>
          )}
          <button type="submit" className="primaire-knop" disabled={!newQuestion.trim() || !newSql.trim()}>
            Toevoegen
          </button>
        </form>
      </section>

      <section className="instellingen-sectie">
        <h2>Datamodel</h2>
        {dataModelError && (
          <p role="alert" className="foutmelding">
            {dataModelError}
          </p>
        )}
        {dataModel.length === 0 ? (
          <p className="leeg-bericht">Geen metadata beschikbaar.</p>
        ) : (
          <DataModelErd tables={dataModel} />
        )}
      </section>

      <section className="instellingen-sectie">
        <h2>Architectuur</h2>
        <ArchitectureOverview />
      </section>
    </div>
  )
}

function ExampleQuestionRow({
  exampleQuestion,
  onUpdated,
  onDelete,
}: {
  exampleQuestion: ExampleQuestion
  onUpdated: (updated: ExampleQuestion) => void
  onDelete: () => void
}) {
  const [isEditing, setIsEditing] = useState(false)
  const [question, setQuestion] = useState(exampleQuestion.question)
  const [sql, setSql] = useState(exampleQuestion.example_sql)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [isTesting, setIsTesting] = useState(false)
  const [testResult, setTestResult] = useState<ExampleQuestionTestResult | null>(null)
  const [testError, setTestError] = useState<string | null>(null)

  function startEditing() {
    setQuestion(exampleQuestion.question)
    setSql(exampleQuestion.example_sql)
    setError(null)
    setIsEditing(true)
  }

  async function save() {
    setIsSaving(true)
    setError(null)
    try {
      const updated = await wijzigVoorbeeldvraag(exampleQuestion.id, question, sql)
      onUpdated(updated)
      setIsEditing(false)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Opslaan is mislukt.')
    } finally {
      setIsSaving(false)
    }
  }

  async function runTest() {
    setIsTesting(true)
    setTestError(null)
    setTestResult(null)
    try {
      const result = await testVoorbeeldvraag(exampleQuestion.id)
      setTestResult(result)
    } catch (e) {
      setTestError(e instanceof Error ? e.message : 'Testen is mislukt.')
    } finally {
      setIsTesting(false)
    }
  }

  if (isEditing) {
    return (
      <li className="voorbeeldvraag-item voorbeeldvraag-item-bewerken">
        <input
          type="text"
          className="voorbeeldvraag-veld"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          aria-label="Vraag bewerken"
        />
        <textarea
          className="voorbeeldvraag-veld voorbeeldvraag-sql-veld"
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          rows={2}
          aria-label="Voorbeeld-SQL bewerken"
        />
        {error && (
          <p role="alert" className="foutmelding">
            {error}
          </p>
        )}
        <div className="voorbeeldvraag-acties">
          <button type="button" className="primaire-knop" onClick={save} disabled={isSaving}>
            Opslaan
          </button>
          <button type="button" className="secundaire-knop" onClick={() => setIsEditing(false)} disabled={isSaving}>
            Annuleren
          </button>
        </div>
      </li>
    )
  }

  return (
    <li className="voorbeeldvraag-item">
      <div className="voorbeeldvraag-inhoud">
        <strong>{exampleQuestion.question}</strong>
        <pre>{exampleQuestion.example_sql}</pre>
      </div>
      <div className="voorbeeldvraag-acties">
        <button type="button" className="secundaire-knop" onClick={startEditing}>
          Wijzigen
        </button>
        <button type="button" className="secundaire-knop" onClick={runTest} disabled={isTesting}>
          {isTesting ? 'Bezig...' : 'Testen'}
        </button>
        <button
          type="button"
          className="verwijder-knop"
          onClick={onDelete}
          aria-label={`Verwijder voorbeeldvraag ${exampleQuestion.id}`}
        >
          Verwijderen
        </button>
      </div>
      {testError && (
        <p role="alert" className="foutmelding">
          {testError}
        </p>
      )}
      {testResult && (
        <div className="voorbeeldvraag-testresultaat">
          <ResultTable rows={testResult.rows} />
        </div>
      )}
    </li>
  )
}

export default SettingsScreen

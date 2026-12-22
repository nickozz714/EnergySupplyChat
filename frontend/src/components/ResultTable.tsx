interface Props {
  rows: Record<string, unknown>[]
}

function ResultTable({ rows }: Props) {
  if (rows.length === 0) {
    return <p className="leeg-bericht">Geen resultaten.</p>
  }

  const columns = Object.keys(rows[0])
  return (
    <table className="chat-tabel">
      <thead>
        <tr>
          {columns.map((column) => (
            <th key={column}>{column}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          <tr key={i}>
            {columns.map((column) => (
              <td key={column}>{String(row[column] ?? '')}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default ResultTable

interface Props {
  rijen: Record<string, unknown>[]
}

function ResultaatTabel({ rijen }: Props) {
  if (rijen.length === 0) {
    return <p className="leeg-bericht">Geen resultaten.</p>
  }

  const kolommen = Object.keys(rijen[0])
  return (
    <table className="chat-tabel">
      <thead>
        <tr>
          {kolommen.map((kolom) => (
            <th key={kolom}>{kolom}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rijen.map((rij, i) => (
          <tr key={i}>
            {kolommen.map((kolom) => (
              <td key={kolom}>{String(rij[kolom] ?? '')}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default ResultaatTabel

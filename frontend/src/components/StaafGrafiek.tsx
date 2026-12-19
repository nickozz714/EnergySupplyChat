interface Props {
  labels: string[]
  waarden: number[]
  eenheid: string
}

function StaafGrafiek({ labels, waarden, eenheid }: Props) {
  const max = Math.max(...waarden, 1)
  return (
    <div className="staafgrafiek">
      <span className="staafgrafiek-eenheid">{eenheid}</span>
      {labels.map((label, i) => (
        <div className="staafgrafiek-kolom" key={`${label}-${i}`}>
          <div className="staafgrafiek-staaf-wrapper">
            <span className="staafgrafiek-waarde">
              {waarden[i].toLocaleString('nl-NL', { maximumFractionDigits: 1 })}
            </span>
            <div className="staafgrafiek-staaf" style={{ height: `${(waarden[i] / max) * 100}%` }} />
          </div>
          <span className="staafgrafiek-label" title={label}>
            {label}
          </span>
        </div>
      ))}
    </div>
  )
}

export default StaafGrafiek

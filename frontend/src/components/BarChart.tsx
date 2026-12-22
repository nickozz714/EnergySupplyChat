interface Props {
  labels: string[]
  values: number[]
  unit: string
}

function BarChart({ labels, values, unit }: Props) {
  const max = Math.max(...values, 1)
  return (
    <div className="staafgrafiek">
      <span className="staafgrafiek-eenheid">{unit}</span>
      {labels.map((label, i) => (
        <div className="staafgrafiek-kolom" key={`${label}-${i}`}>
          <div className="staafgrafiek-staaf-wrapper">
            <span className="staafgrafiek-waarde">
              {values[i].toLocaleString('nl-NL', { maximumFractionDigits: 1 })}
            </span>
            <div className="staafgrafiek-staaf" style={{ height: `${(values[i] / max) * 100}%` }} />
          </div>
          <span className="staafgrafiek-label" title={label}>
            {label}
          </span>
        </div>
      ))}
    </div>
  )
}

export default BarChart

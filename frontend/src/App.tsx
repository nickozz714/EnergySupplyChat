import { useEffect, useState } from 'react'

function App() {
  const [status, setStatus] = useState('...')

  useEffect(() => {
    fetch('http://localhost:8000/gezondheid')
      .then((r) => r.json())
      .then((d) => setStatus(d.status))
      .catch(() => setStatus('geen verbinding'))
  }, [])

  return (
    <div>
      <h1>EnergySupplyChat</h1>
      <p>Backend status: {status}</p>
    </div>
  )
}

export default App

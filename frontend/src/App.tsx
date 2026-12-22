import { useState } from 'react'
import './App.css'
import CustomerList from './components/CustomerList'
import CustomerDetail from './components/CustomerDetail'
import ChatPanel from './components/ChatPanel'
import SettingsScreen from './components/SettingsScreen'

type View = 'chat' | 'customers' | 'settings'

function App() {
  const [view, setView] = useState<View>('chat')
  const [selectedCustomerId, setSelectedCustomerId] = useState<number | null>(null)

  return (
    <div className="app">
      <header className="app-header">
        <span className="app-merk">EnergySupplyChat</span>
        <nav className="hoofdnavigatie">
          <button
            type="button"
            className={view === 'chat' ? 'nav-actief' : ''}
            onClick={() => setView('chat')}
          >
            Algemene chat
          </button>
          <button
            type="button"
            className={view === 'customers' ? 'nav-actief' : ''}
            onClick={() => setView('customers')}
          >
            Klanten
          </button>
          <button
            type="button"
            className={view === 'settings' ? 'nav-actief' : ''}
            onClick={() => setView('settings')}
          >
            Instellingen
          </button>
        </nav>
      </header>

      {view === 'chat' && <ChatPanel title="Vraag over het klantenbestand" fullHeight />}

      {view === 'customers' &&
        (selectedCustomerId === null ? (
          <CustomerList onSelect={setSelectedCustomerId} />
        ) : (
          <CustomerDetail
            customerId={selectedCustomerId}
            onBack={() => setSelectedCustomerId(null)}
          />
        ))}

      {view === 'settings' && <SettingsScreen />}
    </div>
  )
}

export default App

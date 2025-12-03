import { useState, useEffect, useRef } from 'react'
import { useKalshiWebSocket } from './hooks/useKalshiWebSocket'

function App() {
  const [target, setTarget] = useState('KXFEDCHAIRNOM-29')
  const [subscriptionType, setSubscriptionType] = useState('ticker') // 'ticker' or 'trade'
  const { status, messages, connect, disconnect } = useKalshiWebSocket('ws://localhost:8000/ws')
  const messagesContainerRef = useRef(null)

  useEffect(() => {
    // Scroll to top when new messages arrive (newest are at top)
    if (messagesContainerRef.current && messages.length > 0) {
      messagesContainerRef.current.scrollTop = 0
    }
  }, [messages])

  const handleConnect = () => {
    if (subscriptionType === 'trade') {
      connect(null, 'trade') // null target for all trades
    } else {
      connect(target, 'ticker')
    }
  }

  const handleSubscriptionTypeChange = (newType) => {
    // If currently connected, disconnect first
    if (status !== 'disconnected' && status !== 'error') {
      disconnect()
    }
    setSubscriptionType(newType)
    // Auto-connect when switching subscription type
    setTimeout(() => {
      if (newType === 'trade') {
        connect(null, 'trade')
      } else {
        connect(target, 'ticker')
      }
    }, 100) // Small delay to ensure disconnect completes
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 p-8 font-sans">
      <div className="max-w-4xl mx-auto">
        <header className="mb-8 text-center">
          <h1 className="text-4xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-emerald-400">
            Prophete
          </h1>
          <p className="text-slate-400 mt-2">Kalshi WebSocket Streamer</p>
        </header>

        <div className="bg-slate-800/50 backdrop-blur-lg rounded-xl p-6 border border-slate-700 shadow-xl mb-8">
          <div className="flex gap-4 mb-4">
            <input
              type="text"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              placeholder="Enter Market Ticker or URL"
              disabled={subscriptionType === 'trade'}
              className={`flex-1 bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all ${
                subscriptionType === 'trade' ? 'opacity-50 cursor-not-allowed' : ''
              }`}
            />
            <button
              onClick={status === 'disconnected' || status === 'error' ? handleConnect : disconnect}
              className={`px-8 py-3 rounded-lg font-semibold transition-all ${status === 'disconnected' || status === 'error'
                  ? 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-500/20'
                  : 'bg-red-500/10 text-red-400 hover:bg-red-500/20 border border-red-500/50'
                }`}
            >
              {status === 'disconnected' || status === 'error' ? 'Connect' : 'Disconnect'}
            </button>
          </div>
          
          <div className="flex gap-3 mb-4">
            <button
              onClick={() => handleSubscriptionTypeChange('ticker')}
              className={`px-4 py-2 rounded-lg font-medium transition-all ${
                subscriptionType === 'ticker'
                  ? 'bg-emerald-600 text-white'
                  : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
              }`}
            >
              Market Ticker
            </button>
            <button
              onClick={() => handleSubscriptionTypeChange('trade')}
              className={`px-4 py-2 rounded-lg font-medium transition-all ${
                subscriptionType === 'trade'
                  ? 'bg-emerald-600 text-white'
                  : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
              }`}
            >
              Public Trades
            </button>
          </div>

          <div className="flex items-center gap-3 mb-4">
            <div className={`w-3 h-3 rounded-full ${status === 'disconnected' ? 'bg-slate-600' :
                status === 'connected_server' ? 'bg-yellow-500' :
                  status === 'connected_kalshi' ? 'bg-blue-500' :
                    status === 'subscribed' ? 'bg-emerald-500 animate-pulse' :
                      'bg-red-500'
              }`} />
            <span className="text-sm font-medium text-slate-300 uppercase tracking-wider">
              {status.replace('_', ' ')}
            </span>
          </div>
        </div>

        <div className="bg-slate-950 rounded-xl border border-slate-800 shadow-2xl overflow-hidden h-[600px] flex flex-col">
          <div className="p-4 border-b border-slate-800 bg-slate-900/50 flex justify-between items-center">
            <h2 className="font-semibold text-slate-300">Live Feed</h2>
            <span className="text-xs text-slate-500">{messages.length} messages</span>
          </div>

          <div ref={messagesContainerRef} className="flex-1 overflow-y-auto p-4 space-y-2 font-mono text-sm">
            {messages.length === 0 && (
              <div className="text-center text-slate-600 py-20">
                Waiting for data...
              </div>
            )}
            {messages.map((msg, index) => (
              <div key={msg._id || `msg-${index}-${msg.type || 'unknown'}`} className="bg-slate-900/50 border border-slate-800/50 rounded p-3 hover:border-slate-700 transition-colors">
                <div className="flex justify-between items-start mb-1">
                  <span className="text-blue-400 font-bold">{msg.type || 'unknown'}</span>
                  <span className="text-slate-500 text-xs">
                    {msg._receivedAt ? new Date(msg._receivedAt).toLocaleTimeString() : new Date().toLocaleTimeString()}
                  </span>
                </div>
                <pre className="text-slate-300 whitespace-pre-wrap break-all">
                  {JSON.stringify(msg, (key, value) => key.startsWith('_') ? undefined : value, 2)}
                </pre>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default App

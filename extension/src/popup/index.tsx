import React, { useEffect, useState } from 'react';
import ReactDOM from 'react-dom/client';
import { api, setToken, getToken } from './api';
import './popup.css';

const Popup = () => {
  const [user, setUser] = useState<any>(null);
  const [view, setView] = useState<'history' | 'login' | 'signup'>('login');
  const [loading, setLoading] = useState(true);
  const [history, setHistory] = useState<any[]>([]);
  const [currentTab, setCurrentTab] = useState<{ url: string, verdict?: any } | null>(null);
  const [error, setError] = useState('');

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const [aiMode, setAiMode] = useState<'local' | 'cloud'>('local');
  const [aiModel, setAiModel] = useState<string>('');
  const [numAgents, setNumAgents] = useState<number>(1);
  const [numCtx, setNumCtx] = useState<number>(4096);
  const [availableModels, setAvailableModels] = useState<{ local: string[], cloud: string[] }>({ local: [], cloud: [] });
  const [backendStatus, setBackendStatus] = useState<'connected' | 'error' | 'checking'>('checking');
  const [showDebug, setShowDebug] = useState(false);

  useEffect(() => {
    checkAuth();
    
    chrome.storage.local.get(['aiMode', 'aiModel', 'numAgents', 'numCtx'], (result) => {
      if (result.aiMode) setAiMode(result.aiMode);
      if (result.aiModel) setAiModel(result.aiModel);
      if (result.numAgents) setNumAgents(result.numAgents);
      if (result.numCtx) setNumCtx(result.numCtx);
      
      // We pass the retrieved values because state updates are async
      getCurrentTabInfo(result.aiMode, result.aiModel, result.numCtx);
    });

    const messageListener = (message: any) => {
      if (message.type === 'VERDICT_UPDATE') {
        setCurrentTab(prev => {
          if (prev && prev.url === message.url) {
            return { ...prev, verdict: message.verdict };
          }
          return prev;
        });
        setHistory(prev => prev.map(item => 
          item.url === message.url ? { ...item, verdict: message.verdict.verdict, score: message.verdict.score } : item
        ));
      }
    };

    chrome.runtime.onMessage.addListener(messageListener);

    fetchModels();
    checkBackendHealth();

    return () => {
      chrome.runtime.onMessage.removeListener(messageListener);
    };
  }, []);

  const fetchModels = async () => {
    try {
      const res = await api.getModels();
      if (res.ok) {
        const data = await res.json();
        setAvailableModels(data);
      }
    } catch (err) {
      console.error('Failed to fetch models', err);
    }
  };

  const checkBackendHealth = async () => {
    setBackendStatus('checking');
    try {
      const res = await api.getHealth();
      if (res.ok) {
        setBackendStatus('connected');
        fetchModels();
      } else {
        setBackendStatus('error');
      }
    } catch (err) {
      setBackendStatus('error');
    }
  };

  const getCurrentTabInfo = async (mode?: string, model?: string, ctx?: number) => {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab?.url && tab.url.startsWith('http')) {
      setCurrentTab({ url: tab.url });
      try {
        const res = await api.getVerdict(tab.url, mode || aiMode, model || aiModel, ctx || numCtx);
        if (res.ok) {
          const data = await res.json();
          setCurrentTab({ url: tab.url, verdict: data });
        }
      } catch (err) {
        console.error(err);
      }
    }
  };

  const handleWhitelist = async () => {
    if (!currentTab?.url) return;
    try {
      const url = new URL(currentTab.url);
      const res = await api.addToWhitelist(url.hostname);
      if (res.ok) {
        alert(`${url.hostname} added to whitelist`);
        getCurrentTabInfo();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const checkAuth = async () => {
    setLoading(true);
    try {
      const token = await getToken();
      if (token) {
        const res = await api.me();
        if (res.ok) {
          const userData = await res.json();
          setUser(userData);
          setView('history');
          fetchHistory();
        } else {
          await setToken(null);
          setView('login');
        }
      } else {
        setView('login');
      }
    } catch (err) {
      console.error(err);
      setView('login');
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
    try {
      const res = await api.getHistory();
      if (res.ok) {
        const data = await res.json();
        setHistory(data);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.login({ email, password });
      if (res.ok) {
        const data = await res.json();
        await setToken(data.access_token);
        await checkAuth();
      } else {
        const errData = await res.json();
        setError(errData.detail || 'Login failed');
      }
    } catch (err) {
      setError('Connection error');
    } finally {
      setLoading(false);
    }
  };

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.signup({ email, password });
      if (res.ok) {
        const data = await res.json();
        await setToken(data.access_token);
        await checkAuth();
      } else {
        const errData = await res.json();
        setError(errData.detail || 'Signup failed');
      }
    } catch (err) {
      setError('Connection error');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await setToken(null);
    setUser(null);
    setView('login');
    setHistory([]);
  };

  if (loading && !user) {
    return (
      <div className="container" style={{ justifyContent: 'center', alignItems: 'center' }}>
        <p>Loading...</p>
      </div>
    );
  }

  return (
    <div className="container">
      <div className="header">
        <h1>SmartTrust</h1>
        {user && (
          <button className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '10px' }} onClick={handleLogout}>
            Logout
          </button>
        )}
      </div>

      <div className="content">
        {currentTab && (
          <div style={{ marginBottom: '20px', padding: '16px', background: 'white', borderRadius: '12px', border: '1px solid #eef2f7', boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
              <div>
                <h3 style={{ margin: '0 0 2px 0', fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Current Page</h3>
                <span className="url" style={{ fontSize: '15px', color: '#1e293b' }}>{new URL(currentTab.url).hostname}</span>
              </div>
              {currentTab.verdict && (
                <div style={{ textAlign: 'right' }}>
                  <div className="threat-level-badge" style={{ background: currentTab.verdict.risk_color, margin: 0 }}>
                    {currentTab.verdict.threat_level} Risk
                  </div>
                </div>
              )}
            </div>

            {currentTab.verdict ? (
              <>
                <div className="risk-meter-container">
                  <div 
                    className="risk-meter-bar" 
                    style={{ 
                      width: `${currentTab.verdict.score}%`, 
                      background: currentTab.verdict.risk_color 
                    }} 
                  />
                </div>
                
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', marginBottom: '12px' }}>
                  {currentTab.verdict.reasons.map((r: any, i: number) => (
                    <span key={i} className="reason-tag">{r.code.replace(/_/g, ' ')}</span>
                  ))}
                </div>

                {currentTab.verdict.ai_report ? (
                  <div className="summary" style={{ marginBottom: '12px', borderLeftColor: currentTab.verdict.risk_color }}>
                    <div style={{ display: 'flex', gap: '12px', marginBottom: '8px', borderBottom: '1px solid #f1f5f9', paddingBottom: '8px' }}>
                      <div style={{ flex: 1 }}>
                        <div style={{ fontSize: '9px', color: '#64748b', textTransform: 'uppercase', marginBottom: '2px' }}>Heuristic Ranking</div>
                        <div style={{ fontSize: '14px', fontWeight: 'bold', color: currentTab.verdict.risk_color }}>
                          {currentTab.verdict.ai_report.heuristics_score !== undefined ? `${Math.round(currentTab.verdict.ai_report.heuristics_score * 100)}%` : 'N/A'}
                        </div>
                      </div>
                      <div style={{ flex: 1 }}>
                        <div style={{ fontSize: '9px', color: '#64748b', textTransform: 'uppercase', marginBottom: '2px' }}>Validity Score</div>
                        <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#10b981' }}>
                          {currentTab.verdict.ai_report.validity_score !== undefined ? `${Math.round(currentTab.verdict.ai_report.validity_score * 100)}%` : 'N/A'}
                        </div>
                      </div>
                    </div>
                    <strong>AI Analysis:</strong> {currentTab.verdict.ai_report.report_text}
                  </div>
                ) : (
                  currentTab.verdict.ai_status === 'pending' ? (
                    <div className="summary" style={{ marginBottom: '12px', borderLeftColor: '#94a3b8', background: '#f8fafc' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#64748b', fontStyle: 'italic' }}>
                        <div className="spinner-small"></div>
                        AI is still analyzing this link...
                      </div>
                    </div>
                  ) : (
                    currentTab.verdict.reasons.find((r: any) => r.source === 'ai') && (
                      <div className="summary" style={{ marginBottom: '12px', borderLeftColor: currentTab.verdict.risk_color }}>
                        <strong>AI Analysis:</strong> {currentTab.verdict.reasons.find((r: any) => r.source === 'ai').detail}
                      </div>
                    )
                  )
                )}
              </>
            ) : (
              <div style={{ padding: '20px 0', textAlign: 'center' }}>
                <div className="verdict" style={{ background: '#f1f5f9', color: '#64748b', display: 'inline-block' }}>Scanning Security...</div>
              </div>
            )}

            {user && currentTab.verdict?.verdict !== 'SAFE' && (
              <button className="btn btn-secondary" style={{ width: '100%', fontSize: '12px', background: '#f8fafc', border: '1px solid #e2e8f0' }} onClick={handleWhitelist}>
                Trust this site
              </button>
            )}
          </div>
        )}

            <div style={{ marginBottom: '16px', padding: '12px', background: '#f8fafc', borderRadius: '12px', border: '1px solid #e2e8f0' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <h3 style={{ margin: 0, fontSize: '12px', color: '#475569', textTransform: 'uppercase', letterSpacing: '0.05em' }}>AI Settings</h3>
                <span 
                  style={{ fontSize: '10px', display: 'flex', alignItems: 'center', gap: '4px', color: backendStatus === 'connected' ? '#10b981' : '#ef4444', cursor: 'pointer' }}
                  onClick={checkBackendHealth}
                  title="Click to re-check connection"
                >
                  <span style={{ height: '6px', width: '6px', borderRadius: '50%', background: 'currentColor' }}></span>
                  {backendStatus === 'connected' ? 'Connected' : backendStatus === 'checking' ? 'Checking...' : 'Offline (Retry)'}
                </span>
              </div>
              
              <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '9px', color: '#64748b', display: 'block', marginBottom: '2px' }}>Mode</label>
                  <select 
                    value={aiMode} 
                    onChange={(e) => {
                      const newMode = e.target.value as 'local' | 'cloud';
                      setAiMode(newMode);
                      chrome.storage.local.set({ aiMode: newMode });
                      setAiModel(''); 
                      getCurrentTabInfo(newMode, '');
                    }}
                    className="select-input"
                    style={{ width: '100%', padding: '6px', fontSize: '11px' }}
                  >
                    <option value="local">Ollama (Local)</option>
                    <option value="cloud">OpenAI (Cloud)</option>
                  </select>
                </div>
                
                <div style={{ flex: 1.5 }}>
                  <label style={{ fontSize: '9px', color: '#64748b', display: 'block', marginBottom: '2px' }}>Model</label>
                  <select 
                    value={aiModel} 
                    onChange={(e) => {
                      const newModel = e.target.value;
                      setAiModel(newModel);
                      chrome.storage.local.set({ aiModel: newModel });
                      getCurrentTabInfo(aiMode, newModel, numCtx);
                    }}
                    className="select-input"
                    style={{ width: '100%', padding: '6px', fontSize: '11px' }}
                  >
                    <option value="">Default Model</option>
                    {availableModels[aiMode]?.map(m => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '9px', color: '#64748b', display: 'block', marginBottom: '2px' }}>Agents (1-10)</label>
                  <select 
                    value={numAgents}
                    onChange={(e) => {
                      const val = parseInt(e.target.value);
                      setNumAgents(val);
                      chrome.storage.local.set({ numAgents: val });
                    }}
                    className="select-input"
                    style={{ width: '100%', padding: '6px', fontSize: '11px' }}
                  >
                    {[1,2,3,4,5,6,7,8,9,10].map(n => <option key={n} value={n}>{n}</option>)}
                  </select>
                </div>
                <div style={{ flex: 1.5 }}>
                  <label style={{ fontSize: '9px', color: '#64748b', display: 'block', marginBottom: '2px' }}>Context Size</label>
                  <select 
                    value={numCtx}
                    onChange={(e) => {
                      const val = parseInt(e.target.value);
                      setNumCtx(val);
                      chrome.storage.local.set({ numCtx: val });
                      getCurrentTabInfo(aiMode, aiModel, val);
                    }}
                    className="select-input"
                    style={{ width: '100%', padding: '6px', fontSize: '11px' }}
                  >
                    <option value={1024}>1024</option>
                    <option value={2048}>2048</option>
                    <option value={4096}>4096</option>
                    <option value={8192}>8192</option>
                    <option value={16384}>16384</option>
                  </select>
                </div>
              </div>

              <div style={{ marginTop: '8px', display: 'flex', justifyContent: 'flex-end' }}>
                <button 
                  onClick={() => setShowDebug(!showDebug)}
                  style={{ background: 'none', border: 'none', color: '#64748b', fontSize: '10px', cursor: 'pointer', textDecoration: 'underline' }}
                >
                  {showDebug ? 'Hide Debug Logs' : 'Show Debug Logs'}
                </button>
              </div>

              {showDebug && (
                <div className="debug-log">
                  <div className="debug-log-item">
                    <span className="debug-tag">[SYS]</span> AI Mode: {aiMode}
                  </div>
                  <div className="debug-log-item">
                    <span className="debug-tag">[SYS]</span> AI Model: {aiModel || 'default'}
                  </div>
                  {currentTab?.verdict?.reasons?.filter((r: any) => r.source === 'ai').map((r: any, i: number) => (
                    <div key={i} className="debug-log-item">
                      <span className="debug-tag">[AI]</span> {r.detail}
                    </div>
                  ))}
                  {(!currentTab?.verdict?.reasons?.find((r: any) => r.source === 'ai')) && (
                    <div className="debug-log-item">
                      <span className="debug-tag">[AI]</span> No AI logs for this scan.
                    </div>
                  )}
                </div>
              )}

              {backendStatus === 'error' && (
                <div style={{ marginTop: '8px', fontSize: '10px', color: '#ef4444' }}>
                  Cannot connect to backend. Please check if it is running.
                </div>
              )}
            </div>

            {!user ? (
              <div>
                <div className="tabs">
              <div className={`tab ${view === 'login' ? 'active' : ''}`} onClick={() => setView('login')}>Login</div>
              <div className={`tab ${view === 'signup' ? 'active' : ''}`} onClick={() => setView('signup')}>Signup</div>
            </div>

            <form onSubmit={view === 'login' ? handleLogin : handleSignup}>
              {error && <div className="error">{error}</div>}
              <div className="form-group">
                <label>Email</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
              </div>
              <div className="form-group">
                <label>Password</label>
                <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
              </div>
              <button className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
                {loading ? 'Processing...' : view === 'login' ? 'Login' : 'Sign Up'}
              </button>
            </form>
          </div>
        ) : (
          <div>
            <div style={{ marginBottom: '16px', fontSize: '14px' }}>
              Welcome, <strong>{user.email}</strong>
            </div>
            
            <h3 style={{ margin: '0 0 12px 0', fontSize: '14px', color: '#475569' }}>Validation History</h3>
            {history.length === 0 ? (
              <p style={{ fontSize: '12px', color: '#94a3b8', textAlign: 'center', padding: '20px' }}>No sites checked yet.</p>
            ) : (
              <div style={{ maxHeight: '280px', overflowY: 'auto', paddingRight: '4px' }}>
                {history.map((item, idx) => (
                  <div key={idx} className="history-item">
                    <div className="history-header">
                      <span className="url" style={{ fontSize: '13px', fontWeight: 600 }}>{new URL(item.url).hostname}</span>
                      <span className="history-time">{item.timestamp ? new Date(item.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) : ''}</span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center' }}>
                      <span className={`verdict verdict-${item.verdict}`} style={{ fontSize: '9px', padding: '1px 5px' }}>{item.verdict}</span>
                      <div style={{ flex: 1, height: '4px', background: '#f1f5f9', borderRadius: '2px', overflow: 'hidden', marginLeft: '8px' }}>
                        <div style={{ height: '100%', width: `${item.score}%`, background: item.risk_color }}></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="footer">
        <span>v0.1.0</span>
        <span>{user ? 'Protection Active' : 'Login to enable full protection'}</span>
      </div>
    </div>
  );
};

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Popup />
  </React.StrictMode>
);

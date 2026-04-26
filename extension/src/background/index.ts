interface VerdictResponse {
  url: string;
  url_hash: string;
  verdict: 'SAFE' | 'SUSPICIOUS' | 'DANGEROUS';
  score: number;
  reasons: any[];
  ai_available: boolean;
  cached: boolean;
  tier_used: string;
  risk_color: string;
  threat_level: string;
  ai_status?: 'not_started' | 'pending' | 'completed' | 'failed';
  ai_report?: {
    report_text: string;
    relevancy_score?: number;
    validity_score?: number;
    heuristics_score?: number;
  };
}

const BACKEND_URL = 'http://localhost:8321';
const WS_URL = BACKEND_URL.replace('http', 'ws') + '/scan/ws';
const BATCH_WAIT_MS = 100;
const MAX_BATCH_SIZE = 50;

const storage = (chrome.storage as any).session || chrome.storage.local;

let socket: WebSocket | null = null;

function connectSocket() {
  if (socket) return;

  socket = new WebSocket(WS_URL);

  socket.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      if (data.type === 'SCAN_COMPLETE') {
        const { url, verdict } = data;
        // Update session cache if available, otherwise local
        storage.set({ [`verdict:${url}`]: verdict });
        
        // Notify all internal listeners (popup)
        chrome.runtime.sendMessage({
          type: 'VERDICT_UPDATE',
          url,
          verdict
        }).catch(() => {}); // Ignore errors if no one is listening
        
        // Also notify active tabs (content scripts)
        chrome.tabs.query({}, (tabs) => {
          tabs.forEach(tab => {
            if (tab.id) {
              chrome.tabs.sendMessage(tab.id, {
                type: 'VERDICT_UPDATE',
                url,
                verdict
              }).catch(() => {}); 
            }
          });
        });
      }
    } catch (err) {
      console.error('Error handling WS message', err);
    }
  };

  socket.onclose = () => {
    socket = null;
    setTimeout(connectSocket, 5000); // Reconnect after 5s
  };

  socket.onerror = (err) => {
    console.error('WS error', err);
    socket?.close();
  };
}

// Start connection
connectSocket();

let batchQueue: { url: string; resolve: (v: VerdictResponse) => void }[] = [];
let batchTimeout: any = null;

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'SCAN_URL') {
    queueUrl(message.url).then(sendResponse);
    return true; // Keep channel open for async response
  }
  if (message.type === 'URGENT_SCAN_URL') {
    urgentScanUrl(message.url).then(sendResponse);
    return true;
  }
});

async function urgentScanUrl(url: string): Promise<VerdictResponse> {
  try {
    const { token, aiMode, aiModel, numCtx } = await chrome.storage.local.get(['token', 'aiMode', 'aiModel', 'numCtx']);
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${BACKEND_URL}/scan/`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ 
        url,
        mode: aiMode || 'local',
        model: aiModel || '',
        num_ctx: numCtx || 4096,
        wait_for_ai: true
      })
    });

    if (!response.ok) throw new Error('Backend error');

    const result: VerdictResponse = await response.json();
    storage.set({ [`verdict:${url}`]: result });
    return result;
  } catch (error) {
    console.error('Urgent scan failed:', error);
    return {
      url,
      url_hash: '',
      verdict: 'SAFE',
      score: 0,
      reasons: [],
      ai_available: false,
      cached: false,
      tier_used: 'fallback',
      risk_color: '#2ecc71',
      threat_level: 'Low'
    };
  }
}

async function queueUrl(url: string): Promise<VerdictResponse> {
  // Check session cache first
  const cacheKey = `verdict:${url}`;
  const cached = await storage.get(cacheKey);
  if (cached[cacheKey]) {
    return cached[cacheKey];
  }

  return new Promise((resolve) => {
    batchQueue.push({ url, resolve });
    
    if (batchQueue.length >= MAX_BATCH_SIZE) {
      processBatch();
    } else if (!batchTimeout) {
      batchTimeout = setTimeout(processBatch, BATCH_WAIT_MS);
    }
  });
}

async function processBatch() {
  if (batchTimeout) {
    clearTimeout(batchTimeout);
    batchTimeout = null;
  }

  const batch = batchQueue.splice(0, MAX_BATCH_SIZE);
  if (batch.length === 0) return;

  const urls = batch.map(item => item.url);
  
  try {
    const { token, aiMode, aiModel, numAgents, numCtx } = await chrome.storage.local.get(['token', 'aiMode', 'aiModel', 'numAgents', 'numCtx']);
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${BACKEND_URL}/scan/batch`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ 
        urls,
        mode: aiMode || 'local',
        model: aiModel || '',
        num_agents: numAgents || 1,
        num_ctx: numCtx || 4096
      })
    });

    if (!response.ok) throw new Error('Backend error');

    const results: VerdictResponse[] = await response.json();
    
    // Resolve each request and cache the result
    batch.forEach((item, index) => {
      const result = results[index];
      storage.set({ [`verdict:${item.url}`]: result });
      item.resolve(result);
    });
  } catch (error) {
    console.error('Batch scan failed:', error);
    // Fallback for each URL in batch
    batch.forEach(item => {
      item.resolve({
        url: item.url,
        url_hash: '',
        verdict: 'SAFE', // Default to SAFE on error for MVP
        score: 0,
        reasons: [],
        ai_available: false,
        cached: false,
        tier_used: 'fallback',
        risk_color: '#2ecc71',
        threat_level: 'Low'
      });
    });
  }
}

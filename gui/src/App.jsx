import React, { useState, useEffect, useRef } from 'react';
import { FolderOpen, Settings, Play, Move, Copy, Trash2, Rocket, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';

function App() {
  const [sourceDir, setSourceDir] = useState('');
  const [isMove, setIsMove] = useState(false);
  const [tolerance, setTolerance] = useState(0.05);
  const [threads, setThreads] = useState(8);
  const [isProcessing, setIsProcessing] = useState(false);
  const [logs, setLogs] = useState([]);
  const [progress, setProgress] = useState(0);
  const [stats, setStats] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  const logEndRef = useRef(null);
  const socketRef = useRef(null);

  useEffect(() => {
    if (logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  const handleStartSort = () => {
    if (!sourceDir) return;

    setLogs([]);
    setProgress(0);
    setStats(null);
    setIsProcessing(true);

    const socket = new WebSocket('ws://localhost:8000/ws/sort');
    socketRef.current = socket;

    socket.onopen = () => {
      socket.send(JSON.stringify({
        source_dir: sourceDir,
        move: isMove,
        tolerance: parseFloat(tolerance),
        threads: parseInt(threads),
        dry_run: false
      }));
    };

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'log') {
        setLogs(prev => [...prev, data.message]);

        // Extract progress if present: [1/100] (1.0%)
        const progressMatch = data.message.match(/\(([\d.]+)%\)/);
        if (progressMatch) {
          setProgress(parseFloat(progressMatch[1]));
        }
      } else if (data.type === 'done') {
        setStats(data.stats);
        setIsProcessing(false);
      } else if (data.type === 'error') {
        setLogs(prev => [...prev, `❌ ERROR: ${data.message}`]);
        setIsProcessing(false);
      }
    };

    socket.onclose = () => {
      setIsProcessing(false);
    };
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);

    // In a real local web app, we try to get the path
    // Most browsers won't give absolute path, so we'll allow pasting it too
    // But for this "launcher" experience, we'll explain how to get the path
    if (e.dataTransfer.files.length > 0) {
      const firstFile = e.dataTransfer.files[0];
      // On some environments (like Electron or if they paste), we might get info
      // For standard web, we'll suggest dragging the folder into the terminal or input
      alert("Note: Due to browser security, please paste the folder's full path into the input field OR drag the folder directly into the text box below.");
    }
  };

  return (
    <div className={`app-container ${isProcessing ? 'processing' : ''}`}>
      <header className="header">
        <div className="title-group">
          <h1>MEDIA SORTER</h1>
          <p>Sort by aspect ratio effortlessly</p>
        </div>
        <div className="status-badge" style={{ color: isProcessing ? 'var(--secondary-accent)' : 'var(--text-muted)' }}>
          {isProcessing ? (
            <span className="flex items-center gap-2"><Loader2 className="animate-spin" size={16} /> Processing...</span>
          ) : (
            <span className="flex items-center gap-2"><CheckCircle2 size={16} /> System Ready</span>
          )}
        </div>
      </header>

      <main className="main-layout">
        <aside className="panel config-panel">
          <div className="config-group">
            <label><Settings size={14} className="inline mr-1" /> Source Directory</label>
            <input
              className="input-field"
              type="text"
              placeholder="/Users/Downloads/Photos"
              value={sourceDir}
              onChange={(e) => setSourceDir(e.target.value)}
              disabled={isProcessing}
            />
          </div>

          <div className="config-group">
            <label>Mode</label>
            <div className="toggle-group">
              <button
                className={`toggle-btn ${!isMove ? 'active' : ''}`}
                onClick={() => setIsMove(false)}
              >
                <Copy size={16} className="inline mr-1" /> Copy
              </button>
              <button
                className={`toggle-btn ${isMove ? 'active' : ''}`}
                onClick={() => setIsMove(true)}
              >
                <Move size={16} className="inline mr-1" /> Move
              </button>
            </div>
          </div>

          <div className="config-group">
            <label>Square Tolerance: {tolerance}</label>
            <input
              type="range"
              min="0"
              max="0.2"
              step="0.01"
              value={tolerance}
              onChange={(e) => setTolerance(e.target.value)}
              style={{ accentColor: 'var(--primary-accent)' }}
            />
          </div>

          <div className="config-group">
            <label>Performance (Threads): {threads}</label>
            <input
              className="input-field"
              type="number"
              value={threads}
              onChange={(e) => setThreads(e.target.value)}
              min="1"
              max="32"
            />
          </div>

          <button
            className="btn-primary"
            onClick={handleStartSort}
            disabled={isProcessing || !sourceDir}
          >
            {isProcessing ? <Loader2 className="animate-spin" /> : <Rocket />}
            Start Sorting
          </button>
        </aside>

        <section className="flex flex-col flex-1 min-h-0">
          <div
            className={`drop-zone ${isDragging ? 'active' : ''}`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <div className="icon-glow">
              <FolderOpen size={64} color="var(--primary-accent)" />
            </div>
            <h2>Drag Folder Here</h2>
            <p>Paste the absolute path into the sidebar to begin</p>
          </div>

          <div className="panel log-panel">
            {logs.length === 0 && <div className="log-line opacity-50"># Waiting for process...</div>}
            {logs.map((log, i) => (
              <div key={i} className="log-line">{log}</div>
            ))}
            <div ref={logEndRef} />
          </div>

          <div className="progress-section">
            <div className="flex justify-between mt-2 px-1">
              <span className="text-sm font-bold">{progress.toFixed(1)}%</span>
              {stats && (
                <span className="text-sm text-success font-bold" style={{ color: 'var(--success-color)' }}>
                  COMPLETED ({stats.Landscape + stats.Portrait + stats.Square} items)
                </span>
              )}
            </div>
            <div className="progress-container">
              <div className="progress-bar" style={{ width: `${progress}%` }}></div>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;

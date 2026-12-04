import { useEffect, useRef, useState } from 'react'
import {
  listFiles,
  uploadFile,
  deleteFile,
  analyzeFile,
  summarizeFile,
  downloadFile,
  calculator,
  summarizeText,
  csvAnalyze,
} from '../api.js'

export default function Files() {
  const [files, setFiles] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [dragOver, setDragOver] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [results, setResults] = useState({})
  const [busyId, setBusyId] = useState(null)
  const fileInputRef = useRef(null)

  const [expression, setExpression] = useState('')
  const [calcResult, setCalcResult] = useState(null)
  const [calcError, setCalcError] = useState('')
  const [summaryInput, setSummaryInput] = useState('')
  const [summaryResult, setSummaryResult] = useState('')
  const [summaryError, setSummaryError] = useState('')
  const [csvResult, setCsvResult] = useState(null)
  const [csvError, setCsvError] = useState('')

  async function load() {
    try {
      const data = await listFiles()
      setFiles(Array.isArray(data) ? data : data.files || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function handleUpload(file) {
    if (!file) return
    setUploading(true)
    setError('')
    try {
      await uploadFile(file)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await deleteFile(id)
      setFiles((prev) => prev.filter((f) => f.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleAnalyze(id) {
    setBusyId(`analyze-${id}`)
    setError('')
    try {
      const data = await analyzeFile(id)
      setResults((prev) => ({ ...prev, [id]: { kind: 'Analysis', data } }))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  async function handleSummarize(id) {
    setBusyId(`summarize-${id}`)
    setError('')
    try {
      const data = await summarizeFile(id)
      setResults((prev) => ({ ...prev, [id]: { kind: 'Summary', data } }))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  async function handleDownload(file) {
    try {
      const url = await downloadFile(file.id)
      const a = document.createElement('a')
      a.href = url
      a.download = file.filename || file.name || `file-${file.id}`
      a.click()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleCalculate(e) {
    e.preventDefault()
    setCalcError('')
    setCalcResult(null)
    try {
      const data = await calculator(expression)
      setCalcResult(data.result ?? data)
    } catch (err) {
      setCalcError(err.message)
    }
  }

  async function handleSummarizeText(e) {
    e.preventDefault()
    setSummaryError('')
    setSummaryResult('')
    try {
      const data = await summarizeText(summaryInput)
      setSummaryResult(data.summary ?? data.result ?? JSON.stringify(data))
    } catch (err) {
      setSummaryError(err.message)
    }
  }

  async function handleCsvUpload(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setCsvError('')
    setCsvResult(null)
    try {
      setCsvResult(await csvAnalyze(file))
    } catch (err) {
      setCsvError(err.message)
    }
  }

  if (loading) return <p className="text-slate-400">Loading files…</p>

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">Files &amp; Tools</h1>
      {error && <p className="text-sm text-red-400">{error}</p>}

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragOver(true)
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragOver(false)
          handleUpload(e.dataTransfer.files?.[0])
        }}
        className={`border-2 border-dashed rounded-xl p-8 text-center ${
          dragOver ? 'border-brand bg-navy-800' : 'border-navy-600 bg-navy-800'
        }`}
      >
        <p className="text-slate-300">Drag &amp; drop a file here, or</p>
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          className="mt-3 bg-brand hover:bg-brand-dark disabled:opacity-50 text-white font-medium px-4 py-2 rounded-lg"
        >
          {uploading ? 'Uploading…' : 'Choose a file'}
        </button>
        <input
          ref={fileInputRef}
          type="file"
          className="hidden"
          onChange={(e) => handleUpload(e.target.files?.[0])}
        />
      </div>

      {files.length === 0 ? (
        <p className="text-sm text-slate-500">No files uploaded yet.</p>
      ) : (
        <div className="space-y-3">
          {files.map((f) => (
            <div key={f.id} className="bg-navy-800 border border-navy-600 rounded-xl p-4">
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <div className="min-w-0">
                  <p className="font-medium text-white truncate">{f.filename || f.name}</p>
                  <p className="text-xs text-slate-400 mt-1">
                    {f.size ? `${f.size} bytes · ` : ''}
                    {f.created_at || f.uploaded_at || ''}
                  </p>
                </div>
                <div className="flex gap-2 flex-wrap">
                  <button onClick={() => handleDownload(f)} className="text-sm bg-navy-700 hover:bg-navy-600 px-3 py-1.5 rounded-lg">
                    Download
                  </button>
                  <button
                    onClick={() => handleAnalyze(f.id)}
                    disabled={busyId === `analyze-${f.id}`}
                    className="text-sm bg-brand hover:bg-brand-dark disabled:opacity-50 px-3 py-1.5 rounded-lg text-white"
                  >
                    Analyze
                  </button>
                  <button
                    onClick={() => handleSummarize(f.id)}
                    disabled={busyId === `summarize-${f.id}`}
                    className="text-sm bg-navy-700 hover:bg-navy-600 px-3 py-1.5 rounded-lg"
                  >
                    Summarize
                  </button>
                  <button
                    onClick={() => handleDelete(f.id)}
                    className="text-sm bg-red-600 hover:bg-red-500 px-3 py-1.5 rounded-lg text-white"
                  >
                    Delete
                  </button>
                </div>
              </div>
              {results[f.id] && (
                <div className="mt-3 bg-navy-900 rounded-lg p-3">
                  <p className="text-xs font-semibold text-brand-light">{results[f.id].kind}</p>
                  <pre className="text-xs text-slate-300 whitespace-pre-wrap break-words mt-1">
                    {typeof results[f.id].data === 'string'
                      ? results[f.id].data
                      : JSON.stringify(results[f.id].data, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <h2 className="font-semibold text-white mb-4">Calculator</h2>
          <form onSubmit={handleCalculate} className="flex gap-2">
            <input
              value={expression}
              onChange={(e) => setExpression(e.target.value)}
              placeholder="e.g. (12 + 8) * 3"
              className="flex-1 bg-navy-900 border border-navy-600 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-brand"
            />
            <button type="submit" className="bg-brand hover:bg-brand-dark text-white font-medium px-4 py-2 rounded-lg">
              Calculate
            </button>
          </form>
          {calcError && <p className="text-sm text-red-400 mt-3">{calcError}</p>}
          {calcResult !== null && (
            <p className="text-sm text-slate-200 mt-3">
              Result: <span className="font-bold text-white">{String(calcResult)}</span>
            </p>
          )}
          <div className="mt-6">
            <h3 className="font-semibold text-white mb-2">CSV Analyzer</h3>
            <input
              type="file"
              accept=".csv"
              onChange={handleCsvUpload}
              className="text-sm text-slate-300 file:bg-navy-700 file:text-white file:border-0 file:rounded-lg file:px-3 file:py-2 file:mr-3"
            />
            {csvError && <p className="text-sm text-red-400 mt-3">{csvError}</p>}
            {csvResult && (
              <pre className="text-xs text-slate-300 bg-navy-900 rounded-lg p-3 mt-3 whitespace-pre-wrap break-words">
                {JSON.stringify(csvResult, null, 2)}
              </pre>
            )}
          </div>
        </div>

        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <h2 className="font-semibold text-white mb-4">Text Summarizer</h2>
          <form onSubmit={handleSummarizeText} className="space-y-3">
            <textarea
              value={summaryInput}
              onChange={(e) => setSummaryInput(e.target.value)}
              rows={6}
              placeholder="Paste text to summarize…"
              className="w-full bg-navy-900 border border-navy-600 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-brand"
            />
            <button type="submit" className="bg-brand hover:bg-brand-dark text-white font-medium px-4 py-2 rounded-lg">
              Summarize
            </button>
          </form>
          {summaryError && <p className="text-sm text-red-400 mt-3">{summaryError}</p>}
          {summaryResult && (
            <p className="text-sm text-slate-200 bg-navy-900 rounded-lg p-3 mt-3 whitespace-pre-wrap">{summaryResult}</p>
          )}
        </div>
      </div>
    </div>
  )
}


import { useCallback, useEffect, useMemo, useState } from "react"
import PracticeGrid from "./components/PracticeGrid"
import "./App.css"

const API_URL = "http://127.0.0.1:8000"

const learningContent = {
  alphabets: {
    label: "Alphabets",
    icon: "🔤",
    title: "Alphabet Practice",
    description: "Learn letters and practise their pronunciation.",
    items: [
      "A", "B", "C", "D", "E", "F", "G",
      "H", "I", "J", "K", "L", "M", "N",
      "O", "P", "Q", "R", "S", "T", "U",
      "V", "W", "X", "Y", "Z",
    ],
    itemsPerPage: 5,
  },
  numbers: {
    label: "Numbers",
    icon: "🔢",
    title: "Number Practice",
    description: "Practise recognising and saying numbers.",
    items: Array.from({ length: 100 }, (_, index) =>
      String(index + 1)
    ),
    itemsPerPage: 10,
  },
  words: {
    label: "Words",
    icon: "📝",
    title: "Word Practice",
    description: "Practise individual reading words.",
    items: [
      "forest", "backpack", "slowly", "singing", "gentle",
      "morning", "school", "friend", "beautiful", "together",
      "different", "important", "remember", "wonderful",
      "adventure",
    ],
    itemsPerPage: 5,
  },
  sentences: {
    label: "Sentences",
    icon: "📖",
    title: "Sentence Practice",
    description: "Read one sentence at a time.",
    items: [
      "The little boy walked slowly.",
      "He walked through the forest.",
      "He could hear birds singing.",
      "The morning sun was warm and bright.",
      "She carried her backpack to school.",
      "The children played together.",
      "The gentle wind moved through the trees.",
    ],
    itemsPerPage: 2,
  },
  passage: {
    label: "Passage",
    icon: "📚",
    title: "Full Passage",
    description: "Read the complete passage.",
    items: [
      "The little boy walked slowly through the forest. He could hear birds singing in the trees and the gentle sound of the wind. The morning sun was warm and bright as he continued his journey.",
    ],
    itemsPerPage: 1,
  },
}

function App() {
  const [selectedContent, setSelectedContent] = useState("alphabets")
  const [isSettingsOpen, setIsSettingsOpen] = useState(false)
  const [email, setEmail] = useState("")
  const [emailSaved, setEmailSaved] = useState(false)
  const [isMonitoring, setIsMonitoring] = useState(true)
  const [sessionTime, setSessionTime] = useState("00:00")
  const [sessionStartedAt, setSessionStartedAt] = useState(null)
  const [distractionCount, setDistractionCount] = useState(0)
  const [struggleCount, setStruggleCount] = useState(0)
  const [confidence, setConfidence] = useState(0)
  const [liveTranscript, setLiveTranscript] = useState("")
  const [latestStruggleWord, setLatestStruggleWord] = useState("")
  const [latestStruggleSyllables, setLatestStruggleSyllables] = useState([])
  const [latestReadingStatus, setLatestReadingStatus] = useState("waiting")
  const [isStarting, setIsStarting] = useState(false)
  const [isStopping, setIsStopping] = useState(false)
  const [isDownloading, setIsDownloading] = useState(false)
  const [isSendingEmail, setIsSendingEmail] = useState(false)
  const [emailMessage, setEmailMessage] = useState("")
  useEffect(() => {
    let isMounted = true

    const fetchState = async () => {
      try {
        const response = await fetch(`${API_URL}/api/state`)

        if (!response.ok) {
          throw new Error("Could not retrieve backend state")
        }

        const data = await response.json()

        if (!isMounted) return

        setStruggleCount(data.struggle_count || 0)
        setConfidence(
          data.attention_status === "focused" ? 100 : 0
        )
        setDistractionCount(data.distraction_count || 0)
        setLiveTranscript(data.latest_transcript || "")
        setLatestReadingStatus(data.latest_reading_status || "waiting")

        setLatestStruggleWord(data.latest_struggle_word || "")
        setLatestStruggleSyllables(
          Array.isArray(data.latest_struggle_syllables)
            ? data.latest_struggle_syllables
            : []
        )
      } catch (error) {
        console.error("Failed to fetch backend state:", error)
      }
    }

    fetchState()
    const interval = setInterval(fetchState, 500)

    return () => {
      isMounted = false
      clearInterval(interval)
    }
  }, [])

  useEffect(() => {
    if (!sessionStartedAt) {
      setSessionTime("00:00")
      return
    }

    const updateTimer = () => {
      const elapsed = Math.floor(
        (Date.now() - sessionStartedAt) / 1000
      )

      const minutes = Math.floor(elapsed / 60)
        .toString()
        .padStart(2, "0")

      const seconds = (elapsed % 60)
        .toString()
        .padStart(2, "0")

      setSessionTime(`${minutes}:${seconds}`)
    }

    updateTimer()
    const interval = setInterval(updateTimer, 1000)

    return () => clearInterval(interval)
  }, [sessionStartedAt])

  const currentContent = learningContent[selectedContent]

  const handleHear = useCallback((text) => {
    if (!("speechSynthesis" in window)) return

    window.speechSynthesis.cancel()

    const utterance = new SpeechSynthesisUtterance(text)
    utterance.rate = 0.8
    utterance.pitch = 1

    window.speechSynthesis.speak(utterance)
  }, [])

  function handleSaveEmail(event) {
    event.preventDefault()
    setEmailSaved(true)
    setTimeout(() => setEmailSaved(false), 3000)
  }

  function handleContentChange(value) {
    setSelectedContent(value)
  }

  async function handleStartReading() {
    if (isStarting || isStopping) return

    setIsStarting(true)
    setLatestStruggleWord("")
    setLatestStruggleSyllables([])
    setLatestReadingStatus("waiting")

    try {
      const response = await fetch(`${API_URL}/api/start`, {
        method: "POST",
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(data.detail || "Failed to start reading session")
      }

      setSessionStartedAt(Date.now())
      console.log("Reading session started:", data)
    } catch (error) {
      console.error("Failed to start reading session:", error)
      alert(error.message || "Could not start the reading session.")
    } finally {
      setIsStarting(false)
    }
  }

  async function handleStopReading() {
    if (isStopping || isStarting) return

    setIsStopping(true)

    try {
      const response = await fetch(`${API_URL}/api/stop`, {
        method: "POST",
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(data.detail || "Failed to stop reading session")
      }

      setSessionStartedAt(null)
      setSessionTime("00:00")
      console.log("Reading session stopped:", data)
      alert("Reading session stopped. Your report should now be ready to download.")
    } catch (error) {
      console.error("Failed to stop reading session:", error)
      alert(error.message || "Could not stop the reading session.")
    } finally {
      setIsStopping(false)
    }
  }

  async function downloadReport() {
    if (isDownloading) return

    setIsDownloading(true)

    try {
      const response = await fetch(`${API_URL}/api/report/download`)

      if (!response.ok) {
        const errorData = await response.json().catch(() => null)
        throw new Error(
          errorData?.detail ||
          "The report is not ready. Stop the reading session first."
        )
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement("a")

      link.href = url
      link.download = "reading_session_report.pdf"
      document.body.appendChild(link)
      link.click()
      link.remove()

      window.setTimeout(() => {
        window.URL.revokeObjectURL(url)
      }, 1000)
    } catch (error) {
      console.error("Failed to download report:", error)
      alert(error.message || "Could not download the report. Check that the backend is running.")
    } finally {
      setIsDownloading(false)
    }
  }
  async function handleSendEmail() {
  if (isSendingEmail) return

  if (!email.trim()) {
    alert("Please enter the recipient's email address.")
    return
  }

  setIsSendingEmail(true)
  setEmailMessage("")

  try {
    const response = await fetch(`${API_URL}/api/report/email`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        recipient_email: email.trim(),
      }),
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      throw new Error(data.detail || "Could not send the report.")
    }

    setEmailMessage(data.message || "Report sent successfully.")
  } catch (error) {
    console.error("Failed to email report:", error)
    setEmailMessage(
      error.message || "Could not send the report. Check the backend."
    )
  } finally {
    setIsSendingEmail(false)
  }
}

  const progressText = useMemo(() => {
    switch (selectedContent) {
      case "alphabets":
        return "Building letter confidence"
      case "numbers":
        return "Building number confidence"
      case "words":
        return "Building word recognition"
      case "sentences":
        return "Building sentence fluency"
      case "passage":
        return "Reading the complete passage"
      default:
        return "Keep going!"
    }
  }, [selectedContent])

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand-area">
          <div className="brand-icon">📖</div>
          <div>
            <h1>Dyslexia-Aware Reading Assistant</h1>
            <p>Calm reading • Personalised support</p>
          </div>
        </div>

        <div className="header-actions">
          <div className="session-status">
            <span className="status-dot"></span>
            Session active
          </div>

          <button
            type="button"
            className="settings-button"
            onClick={() => setIsSettingsOpen(true)}
          >
            ⚙️ Settings
          </button>
        </div>
      </header>

      <main className="dashboard">
        <aside className="panel monitoring-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">MONITORING</p>
              <h2>Child Support</h2>
            </div>
            <span className="panel-icon">🌱</span>
          </div>

          <div className="monitor-card">
            <div className="monitor-card-top">
              <div className="monitor-icon microphone">🎙️</div>
              <div>
                <h3>Microphone</h3>
                <p>Speech monitoring</p>
              </div>
            </div>
            <div className="monitor-status-row">
              <span className="live-pill">● LIVE</span>
              <span className="monitor-value">Listening</span>
            </div>
          </div>

          <div className="monitor-card">
            <div className="monitor-card-top">
              <div className="monitor-icon attention">👀</div>
              <div>
                <h3>Attention</h3>
                <p>Camera monitoring</p>
              </div>
            </div>

            <div className="attention-bar">
              <div
                className="attention-bar-fill"
                style={{
                  width: `${isMonitoring ? confidence : 0}%`,
                }}
              />
            </div>

            <div className="monitor-status-row">
              <span>Focus level</span>
              <strong>{isMonitoring ? confidence : 0}%</strong>
            </div>
          </div>

          <div className="monitor-card">
            <div className="monitor-card-top">
              <div className="monitor-icon session">⏱️</div>
              <div>
                <h3>Session</h3>
                <p>Current reading session</p>
              </div>
            </div>
            <div className="session-time">{sessionTime}</div>
          </div>

          <div className="stats-card">
            <h3>Today's Support</h3>
            <div className="stats-grid">
              <div>
                <strong>{distractionCount}</strong>
                <span>Distractions</span>
              </div>
              <div>
                <strong>{struggleCount}</strong>
                <span>Struggles</span>
              </div>
            </div>
          </div>

          <button
            type="button"
            className="monitor-toggle"
            onClick={() => setIsMonitoring((current) => !current)}
          >
            <span>📷 Attention monitoring</span>
            <span className={`toggle ${isMonitoring ? "toggle-on" : ""}`}>
              <span />
            </span>
          </button>
        </aside>

        <section className="panel reading-panel">
          <div className="reading-header">
            <div>
              <p className="eyebrow">READING SESSION</p>
              <h2>{currentContent.title}</h2>
              <p className="reading-description">
                {currentContent.description}
              </p>
            </div>
            <div className="progress-badge">✨ {progressText}</div>
          </div>

          <div className="reading-section">
            <div className="section-label">
              <span className="label-number">01</span>
              <div>
                <p>WHAT TO READ</p>
                <small>Follow the highlighted content</small>
              </div>
            </div>

            <div className="reading-target">
              {selectedContent === "passage" ? (
                <p className="passage-text">
                  {currentContent.items[0]}
                </p>
              ) : (
                <PracticeGrid
                  items={currentContent.items}
                  itemsPerPage={currentContent.itemsPerPage}
                  title={`${currentContent.icon} ${currentContent.label}`}
                  onHear={handleHear}
                />
              )}
            </div>
          </div>

          <div className="support-card">
            <div className="support-icon">💡</div>
            <div>
              <h3>Reading support</h3>
              <p>
                If you struggle with a word, the assistant can gently
                break it into smaller parts.
              </p>
            </div>
          </div>

          {latestStruggleWord && latestStruggleSyllables.length > 0 && (
            <div
              className="syllable-support-card"
              role="status"
              aria-live="polite"
              style={{
                marginTop: "18px",
                padding: "22px",
                border: "1px solid #eadbb8",
                borderRadius: "18px",
                background: "#fffaf0",
                color: "#2b2b2b",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                <span style={{ fontSize: "28px" }}>🌱</span>
                <div>
                  <p
                    style={{
                      margin: "0 0 5px",
                      fontSize: "12px",
                      fontWeight: 700,
                      letterSpacing: "1px",
                      color: "#806b48",
                    }}
                  >
                    READING SUPPORT
                  </p>
                  <h3 style={{ margin: 0, fontSize: "20px" }}>
                    Let's practise this word
                  </h3>
                </div>
              </div>

              <p style={{ margin: "18px 0 4px", color: "#6f6658" }}>
                Word to practise
              </p>

              <div
                style={{
                  fontSize: "30px",
                  fontWeight: 750,
                  letterSpacing: "1px",
                  overflowWrap: "anywhere",
                }}
              >
                {latestStruggleWord}
              </div>

              <p style={{ margin: "18px 0 12px", fontWeight: 650 }}>
                SAY THIS
              </p>

              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  gap: "9px",
                }}
              >
                {latestStruggleSyllables.map((syllable, index) => {
                  const backgrounds = ["#fff0b8", "#d8eafe", "#ddf5df", "#f4ddf8"]
                  const textColors = ["#805b00", "#174ea6", "#216e39", "#783c85"]

                  return (
                    <span
                      key={`${syllable}-${index}`}
                      style={{
                        display: "inline-block",
                        padding: "12px 16px",
                        borderRadius: "12px",
                        background: backgrounds[index % backgrounds.length],
                        color: textColors[index % textColors.length],
                        fontSize: "21px",
                        fontWeight: 750,
                      }}
                    >
                      {syllable}
                    </span>
                  )
                })}
              </div>

              <p style={{ margin: "16px 0 0", color: "#62594d", lineHeight: 1.6 }}>
                Read each part slowly, then try saying the whole word.
              </p>

              <button
                type="button"
                onClick={() => handleHear(latestStruggleWord)}
                style={{
                  marginTop: "16px",
                  padding: "10px 16px",
                  border: "1px solid #d8c59c",
                  borderRadius: "10px",
                  background: "#ffffff",
                  color: "#4f432e",
                  cursor: "pointer",
                  fontWeight: 650,
                }}
              >
                🔊 Hear the whole word
              </button>
            </div>
          )}

          <div className="reading-actions">
            <button
              type="button"
              onClick={handleStartReading}
              disabled={isStarting || isStopping}
              style={{
                position: "relative",
                zIndex: 99999,
                cursor: isStarting ? "wait" : "pointer",
                pointerEvents: "auto",
                padding: "12px 24px",
                marginTop: "20px",
              }}
            >
              {isStarting ? "Starting..." : "▶ Start Reading"}
            </button>

            <button
              type="button"
              onClick={handleStopReading}
              disabled={isStopping || isStarting}
              style={{
                position: "relative",
                zIndex: 99999,
                cursor: isStopping ? "wait" : "pointer",
                pointerEvents: "auto",
                padding: "12px 24px",
                marginTop: "10px",
              }}
            >
              {isStopping ? "Stopping..." : "■ Stop Reading"}
            </button>

            <button
              type="button"
              onClick={downloadReport}
              disabled={isDownloading}
              style={{
                position: "relative",
                zIndex: 99999,
                cursor: isDownloading ? "wait" : "pointer",
                pointerEvents: "auto",
                padding: "12px 24px",
                marginTop: "10px",
              }}
            >
              {isDownloading ? "Downloading..." : "📄 Download Report"}
            </button>
          </div>
        </section>

        <aside className="panel learning-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LEARNING PATH</p>
              <h2>Choose What to Practise</h2>
            </div>
            <span className="panel-icon">🎯</span>
          </div>

          <div className="learning-options">
            {Object.entries(learningContent).map(([key, content]) => {
              const isSelected = selectedContent === key

              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => handleContentChange(key)}
                  className={`learning-option ${
                    isSelected ? "learning-option-active" : ""
                  }`}
                >
                  <span className="learning-option-icon">
                    {content.icon}
                  </span>

                  <span className="learning-option-text">
                    <strong>{content.label}</strong>
                    <small>
                      {key === "alphabets" && "Letters & pronunciation"}
                      {key === "numbers" && "Numbers & pronunciation"}
                      {key === "words" && "Individual word practice"}
                      {key === "sentences" && "Build reading fluency"}
                      {key === "passage" && "Complete reading"}
                    </small>
                  </span>

                  <span className="learning-arrow">→</span>
                </button>
              )
            })}
          </div>

          <div className="selector-box">
            <label htmlFor="learning-selector">Quick selection</label>
            <select
              id="learning-selector"
              value={selectedContent}
              onChange={(event) => handleContentChange(event.target.value)}
            >
              <option value="alphabets">🔤 Alphabets</option>
              <option value="numbers">🔢 Numbers</option>
              <option value="words">📝 Words</option>
              <option value="sentences">📖 Sentences</option>
              <option value="passage">📚 Passage</option>
            </select>
          </div>

          <div className="ai-card">
            <div className="ai-card-icon">✨</div>
            <div>
              <h3>AI Reading Companion</h3>
              <p>Coming later — personalised reading assistance.</p>
            </div>
            <span className="coming-soon">Soon</span>
          </div>
        </aside>
      </main>

      {isSettingsOpen && (
        <div
          className="modal-backdrop"
          onClick={() => setIsSettingsOpen(false)}
        >
          <div
            className="settings-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="settings-header">
              <div>
                <p className="eyebrow">SETTINGS</p>
                <h2>Reading Preferences</h2>
              </div>
              <button
                type="button"
                className="close-button"
                onClick={() => setIsSettingsOpen(false)}
              >
                ×
              </button>
            </div>

            <div className="settings-group">
              <h3>🎨 Reading appearance</h3>
              <p>
                The interface uses calm colours and generous spacing
                to create a comfortable reading environment.
              </p>
              <div className="theme-preview">
                <span>Warm cream</span>
                <span>Dark charcoal text</span>
              </div>
            </div>

            <div className="settings-group">
              <h3>📧 Progress reports</h3>
              <p>Add an email address for future session reports.</p>

              <form onSubmit={handleSaveEmail} className="email-form">
                <input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="parent@example.com"
                  required
                />
                <button type="submit">Save email</button>
              </form>

              {emailSaved && (
                <p className="success-message">
                  ✓ Email preference saved.
                </p>
              )}
              <button
  type="button"
  onClick={handleSendEmail}
  disabled={isSendingEmail}
  style={{
    marginTop: "12px",
    padding: "11px 16px",
    border: "none",
    borderRadius: "10px",
    cursor: isSendingEmail ? "wait" : "pointer",
  }}
>
  {isSendingEmail ? "Sending report..." : "📧 Send PDF Report"}
</button>

{emailMessage && (
  <p role="status" style={{ marginTop: "10px" }}>
    {emailMessage}
  </p>
)}
            </div>

            <div className="settings-footer">
              <span>🔒 Privacy-first design</span>
              <button
                type="button"
                onClick={() => setIsSettingsOpen(false)}
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App

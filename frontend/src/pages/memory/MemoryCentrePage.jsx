import { useState } from 'react'
import { ArrowRight, Brain, RefreshCw, Search } from 'lucide-react'
import { PageHeading } from '../../components/layout/PageHeading.jsx'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { DemoTag, EmptyInline, LoadState, Notice } from '../../components/common/Feedback.jsx'
import { Field } from '../../components/common/FormFields.jsx'
import { recallMemories, reflectOnMemories } from '../../services/bloomclockApi.js'
import { OutcomesList } from './OutcomesList.jsx'

export function MemoryCentrePage({
  memoryStatus,
  memoryActivity,
  memoryActivityError,
  loading,
  error,
  onRefresh,
  batches,
  events,
}) {
  const [flower, setFlower] = useState('')
  const [recall, setRecall] = useState(null)
  const [reflection, setReflection] = useState(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  async function retrieve(e) {
    e.preventDefault()
    setBusy(true)
    setMessage('')
    setReflection(null)
    try {
      const result = await recallMemories(flower)
      setRecall(result)
    } catch (err) {
      setMessage(err.message)
      setRecall(null)
    } finally {
      setBusy(false)
    }
  }

  async function reflect() {
    if (!recall?.memories?.length) return
    setBusy(true)
    setMessage('')
    try {
      const result = await reflectOnMemories({
        query: `${flower} batch historical experience`,
        context: recall.memories.map((m) => m.text).join('\n').slice(0, 2000),
      })
      setReflection(result)
    } catch (e) {
      setMessage(e.message)
    } finally {
      setBusy(false)
    }
  }

  const synthetic = [...batches, ...events].filter((x) => x.is_synthetic)

  return (
    <>
      <PageHeading
        eyebrow="EXPERIENTIAL INTELLIGENCE LAYER · RETAIN / RECALL / REFLECT / LEARN"
        title="Experiential Memory"
        description="Review structured SQLite records separately from narrative experiences retained and retrieved through Hindsight."
        action={
          <button className="button button-quiet" onClick={onRefresh}>
            <RefreshCw size={15} /> Refresh status
          </button>
        }
      />
      <LoadState loading={loading} error={error} onRetry={onRefresh} />
      {!loading && !error && (
        <>
          <section className="memory-operations" aria-label="BloomClock memory operations">
            <article>
              <span>01</span>
              <strong>RETAIN</strong>
              <p>Store recorded observations and outcomes.</p>
            </article>
            <article>
              <span>02</span>
              <strong>RECALL</strong>
              <p>Retrieve comparable recorded experiences.</p>
            </article>
            <article>
              <span>03</span>
              <strong>REFLECT</strong>
              <p>Analyse historical outcomes and evidence limits.</p>
            </article>
            <article>
              <span>04</span>
              <strong>LEARN</strong>
              <p>Accumulate operational context after confirmed retention; this does not train a model.</p>
            </article>
          </section>
          <div className="memory-counts">
            <div><strong>{batches.length}</strong><span>Structured batch records · SQLite</span></div>
            <div>
              <strong>{memoryActivityError ? '—' : memoryActivity.length}</strong>
              <span>
                {memoryActivityError
                  ? 'Recent local activity could not be loaded'
                  : 'Recent SQLite activity records (latest 8 max)'}
              </span>
            </div>
            <div><strong>{recall?.memories?.length ?? '—'}</strong><span>Hindsight narratives in latest recall</span></div>
            <div><strong>Not reported</strong><span>Total retained narratives · Hindsight</span></div>
          </div>
          <section className="panel memory-status-panel">
            <PanelTitle eyebrow="NARRATIVE MEMORY SERVICE" title="Hindsight status" />
            <div className="connection-detail">
              <span
                className={`connection-large ${
                  memoryStatus?.status === 'connected' ? 'connected' : ''
                }`}
              >
                <Brain size={22} />
              </span>
              <div>
                <strong>{memoryStatus?.status || 'Status unavailable'}</strong>
                <p>
                  {!memoryStatus
                    ? 'Hindsight connection status has not been reported.'
                    : memoryStatus.status === 'connected'
                      ? memoryStatus.message
                      : 'Memory service unavailable. Structured batch data remains accessible, but historical experience retrieval is temporarily unavailable.'}
                </p>
              </div>
              <span
                className={`status-chip ${
                  memoryStatus?.status === 'connected' ? 'status-good' : 'status-muted'
                }`}
              >
                {memoryStatus?.configured ? 'Configured' : 'Not configured'}
              </span>
            </div>
            <div className="memory-meta">
              <span>
                Bank <strong>{memoryStatus?.bank_id || 'Unavailable'}</strong>
              </span>
              <span>
                Service <strong>{memoryStatus?.base_url || 'Unavailable'}</strong>
              </span>
            </div>
          </section>
          <div className="memory-two-col">
            <section className="panel">
              <PanelTitle eyebrow="RECALL · HINDSIGHT NARRATIVES" title="Retrieve comparable experience" />
              <form className="recall-form" onSubmit={retrieve}>
                <Field label="Batch variety to retrieve">
                  <input
                    required
                    minLength="2"
                    value={flower}
                    onChange={(e) => setFlower(e.target.value)}
                    placeholder="e.g. Peony"
                  />
                </Field>
                <button className="button button-primary" disabled={busy}>
                  Retrieve <Search size={15} />
                </button>
              </form>
              {busy && (
                <div className="muted-copy">Querying the configured Hindsight bank…</div>
              )}
              {message && <Notice text={message} />}
              {recall && (
                <>
                  <div className="retrieved-heading">
                    <strong>Retrieved Historical Evidence</strong>
                    <span>
                      {recall.memories.length} retrieved experiences · {recall.memory_status}
                    </span>
                  </div>
                  {recall.memories.length ? (
                    recall.memories.map((m, i) => (
                      <article className="memory-record" key={i}>
                        <span>
                          RETAINED EXPERIENCE{m.is_synthetic && <DemoTag />}
                        </span>
                        <p>{m.text}</p>
                        <small>
                          {m.batch_ids?.length
                            ? `Batch IDs: ${m.batch_ids.join(', ')}`
                            : 'No batch ID found in this record.'}
                        </small>
                      </article>
                    ))
                  ) : (
                    <EmptyInline
                      title="No memories returned"
                      copy="The connected bank returned no matching experiences for this variety."
                    />
                  )}
                  {recall.memories.length > 0 && (
                    <button className="button button-quiet" onClick={reflect} disabled={busy}>
                      REFLECT on retrieved experiences <ArrowRight size={15} />
                    </button>
                  )}
                </>
              )}
              {reflection && (
                <div className="reflection-box">
                  <span>REFLECTION SUMMARY</span>
                  <p>{reflection.text}</p>
                  {reflection.based_on?.length > 0 && (
                    <small>Based on {reflection.based_on.join(', ')}</small>
                  )}
                </div>
              )}
            </section>
            <section className="panel">
              <PanelTitle eyebrow="STRUCTURED RECORDS · SQLITE" title="Recorded batch outcomes" />
              {synthetic.length > 0 && (
                <div className="synthetic-note">
                    <strong>Synthetic dataset records</strong>
                  <span>
                    Marked records are generated examples and are not observed experimental history.
                  </span>
                </div>
              )}
              <OutcomesList batches={batches} loading={loading} onError={setMessage} />
            </section>
          </div>
        </>
      )}
    </>
  )
}

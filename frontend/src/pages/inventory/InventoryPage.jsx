import { useEffect, useState } from 'react'
import { Plus, Search } from 'lucide-react'
import { PageHeading } from '../../components/layout/PageHeading.jsx'
import { LoadState, Notice } from '../../components/common/Feedback.jsx'
import { BatchCard } from '../../components/common/BatchCard.jsx'
import {
  fetchBatchObservations,
  fetchBatchOutcomes,
  fetchBatches,
} from '../../services/bloomclockApi.js'
import { NewBatchModal } from './NewBatchModal.jsx'
import { BatchDetailModal } from './BatchDetailModal.jsx'

export function InventoryPage({ batches, loading, error, onRefresh, activeBatch }) {
  const [query, setQuery] = useState('')
  const [modal, setModal] = useState(false)
  const [editingBatch, setEditingBatch] = useState(null)
  const [notice, setNotice] = useState('')
  const [detailMessage, setDetailMessage] = useState('')
  const [detail, setDetail] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)

  useEffect(() => {
    if (activeBatch) openDetail(activeBatch)
  }, [activeBatch])

  async function openDetail(batch) {
    setDetailLoading(true)
    try {
      const [rows, observations, outcomes] = await Promise.all([
        fetchBatches(),
        fetchBatchObservations(batch.id),
        fetchBatchOutcomes(batch.id),
      ])
      setDetail({
        batch: rows.find((row) => row.id === batch.id) || batch,
        observations,
        outcomes,
      })
    } catch (e) {
      setNotice(e.message)
    } finally {
      setDetailLoading(false)
    }
  }

  const filtered = batches.filter((b) =>
    `${b.flower} ${b.cultivar} ${b.supplier} ${b.id}`.toLowerCase().includes(query.toLowerCase()),
  )

  return (
    <>
      <PageHeading
        eyebrow="STRUCTURED ANALYTICAL INPUTS"
        title="Batch Data Repository"
        description="Manage batch identification, maturity observations, environmental conditions, and recorded outcomes."
        action={
          <button className="button button-primary" onClick={() => setModal(true)}>
            <Plus size={16} /> Create batch record
          </button>
        }
      />
      {notice && <Notice text={notice} onClose={() => setNotice('')} />}
      <div className="toolbar">
        <div className="search-box">
          <Search size={16} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search variety, cultivar, source, or batch ID…"
          />
        </div>
        <span className="result-count">
          {batches.length} batch {batches.length === 1 ? 'record' : 'records'}
        </span>
      </div>
      <LoadState
        loading={loading}
        error={error}
        empty={
          batches.length === 0
            ? 'No batch records yet. Create a record to begin lifecycle monitoring.'
            : null
        }
        onRetry={onRefresh}
      />
      {detailLoading && !detail && (
        <div className="state-box">
          <span className="spinner" />
          Loading batch lifecycle records and outcomes…
        </div>
      )}
      {!loading && !error && batches.length > 0 && (
        <div className="inventory-grid">
          {filtered.map((b) => (
            <BatchCard key={b.id} batch={b} onClick={openDetail} />
          ))}
        </div>
      )}
      {!loading && !error && batches.length > 0 && filtered.length === 0 && (
        <div className="state-box">No batches match “{query}”.</div>
      )}
      {modal && (
        <NewBatchModal
          onClose={() => setModal(false)}
          onError={setNotice}
          onCreated={async () => {
            setModal(false)
            setNotice('Batch record added to the repository.')
            await onRefresh()
          }}
        />
      )}
      {editingBatch && (
        <NewBatchModal
          batch={editingBatch}
          onClose={() => setEditingBatch(null)}
          onError={setNotice}
          onUpdated={async () => {
            setEditingBatch(null)
            setDetailMessage(`Batch #${editingBatch.id} updated successfully.`)
            await onRefresh()
            await openDetail(editingBatch)
          }}
        />
      )}
      {detail && !editingBatch && (
        <BatchDetailModal
          detail={detail}
          message={detailMessage}
          onDismissMessage={() => setDetailMessage('')}
          onClose={() => {
            setDetail(null)
            setDetailMessage('')
          }}
          onEdit={(batch) => {
            setDetailMessage('')
            setEditingBatch(batch)
          }}
          onRefresh={async () => {
            await onRefresh()
            await openDetail(detail.batch)
          }}
        />
      )}
    </>
  )
}

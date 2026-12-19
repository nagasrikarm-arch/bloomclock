import { useState } from 'react'
import { Modal } from '../../components/common/Modal.jsx'
import { Field, FormButtons } from '../../components/common/FormFields.jsx'
import { Notice } from '../../components/common/Feedback.jsx'
import { createBatch, updateBatch } from '../../services/bloomclockApi.js'
import { getLocalToday } from '../../utils/dates.js'
import { BLOOM_STAGES } from '../../utils/stages.js'

function initialForm() {
  return {
    flower: '',
    cultivar: '',
    supplier: '',
    received_date: getLocalToday(),
    quantity: 1,
    current_stage: BLOOM_STAGES[0],
    notes: '',
  }
}

export function NewBatchModal({ onClose, onCreated, onUpdated, onError, batch }) {
  const [form, setForm] = useState(() => batch ? {
    flower: batch.flower,
    cultivar: batch.cultivar,
    supplier: batch.supplier,
    received_date: batch.received_date,
    quantity: String(batch.quantity),
    current_stage: batch.initial_bloom_stage || batch.current_stage,
    notes: batch.notes,
  } : initialForm())
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    if (saving) return
    setSaving(true)
    setMessage('')
    onError('')
    try {
      const payload = { ...form, quantity: Number(form.quantity) }
      if (batch) {
        await updateBatch(batch.id, payload)
        await onUpdated()
      } else {
        await createBatch(payload)
        setForm(initialForm())
        await onCreated()
      }
    } catch (err) {
      const action = batch ? 'update' : 'create'
      setMessage(`Unable to ${action} batch record: ${err.message}`)
      onError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title={batch ? `Edit batch #${batch.id}` : 'Create batch record'} onClose={onClose}>
      <form className="form-grid" onSubmit={handleSubmit}>
        {message && <div className="field-wide"><Notice text={message} /></div>}
        <Field label="Species / variety">
          <input
            required
            minLength="2"
            value={form.flower}
            onChange={(e) => setForm({ ...form, flower: e.target.value })}
            placeholder="e.g. Peony"
          />
        </Field>
        <Field label="Cultivar classification">
          <input
            value={form.cultivar}
            onChange={(e) => setForm({ ...form, cultivar: e.target.value })}
            placeholder="e.g. Sarah Bernhardt"
          />
        </Field>
        <Field label="Source organization">
          <input
            value={form.supplier}
            onChange={(e) => setForm({ ...form, supplier: e.target.value })}
            placeholder="e.g. Trial site or data provider"
          />
        </Field>
        <Field label="Batch arrival date">
          <input
            required
            type="date"
            value={form.received_date}
            onChange={(e) => setForm({ ...form, received_date: e.target.value })}
          />
        </Field>
        <Field label="Batch quantity (stems)">
          <input
            required
            min="1"
            type="number"
            value={form.quantity}
            onChange={(e) => setForm({ ...form, quantity: e.target.value })}
          />
        </Field>
        <Field label="Initial maturity stage">
          <select
            value={form.current_stage}
            onChange={(e) => setForm({ ...form, current_stage: e.target.value })}
          >
            {BLOOM_STAGES.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </Field>
        <Field label="Environmental and handling conditions" wide>
          <textarea
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            placeholder="Storage temperature, hydration, and other handling parameters"
          />
        </Field>
        <FormButtons
          busy={saving}
          onCancel={onClose}
          submit={batch ? 'Save batch changes' : 'Add batch record'}
        />
      </form>
    </Modal>
  )
}

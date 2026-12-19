import { ArrowRight } from 'lucide-react'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { EmptyInline } from '../../components/common/Feedback.jsx'
import { BatchCard } from '../../components/common/BatchCard.jsx'

export function InventoryPreview({ batches, onNavigate }) {
  return (
    <section className="panel inventory-preview">
      <PanelTitle
        eyebrow="STRUCTURED ANALYTICAL INPUTS"
        title="Recent batch records"
        action={
          <button className="text-link" onClick={() => onNavigate('Batch Inventory')}>
            View batch data <ArrowRight size={14} />
          </button>
        }
      />
      {batches.length ? (
        <div className="preview-grid">
          {batches.slice(0, 4).map((b) => (
            <BatchCard key={b.id} batch={b} onClick={() => onNavigate('Batch Inventory', b)} />
          ))}
        </div>
      ) : (
        <EmptyInline
          title="No batch data yet"
          copy="Create a structured batch record to begin lifecycle monitoring and historical comparison."
          action={
            <button className="text-link" onClick={() => onNavigate('Batch Inventory')}>
              Add batch record <ArrowRight size={14} />
            </button>
          }
        />
      )}
    </section>
  )
}

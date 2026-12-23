import { Plus, Trash2 } from 'lucide-react';
import AutoTextarea from './AutoTextarea';

export default function EditableDeliverables({ items, onChange }) {
  const list = Array.isArray(items) ? items : [];

  const updateItem = (index, patch) => {
    onChange(list.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  };

  const removeItem = (index) => {
    onChange(list.filter((_, i) => i !== index));
  };

  const addItem = () => {
    onChange([...list, { title: '', description: '', status: 'To be confirmed' }]);
  };

  return (
    <div className="editable-list">
      {list.length === 0 ? <p className="list-empty">No deliverables yet.</p> : null}
      {list.map((item, index) => (
        <div className="editable-card-row" key={`deliverable-${index}`}>
          <div className="editable-card-main">
            <div className="editable-inline">
              <input
                type="text"
                className="text-input"
                value={item.title || ''}
                onChange={(event) => updateItem(index, { title: event.target.value })}
                placeholder="Deliverable title"
                aria-label={`Deliverable ${index + 1} title`}
              />
              <select
                className={`select-input status-select ${
                  item.status === 'To be confirmed' ? 'select-warning' : 'select-success'
                }`}
                value={item.status === 'To be confirmed' ? 'To be confirmed' : 'Confirmed'}
                onChange={(event) => updateItem(index, { status: event.target.value })}
                aria-label={`Deliverable ${index + 1} status`}
              >
                <option value="Confirmed">Confirmed</option>
                <option value="To be confirmed">To be confirmed</option>
              </select>
            </div>
            <AutoTextarea
              value={item.description || ''}
              onChange={(event) => updateItem(index, { description: event.target.value })}
              placeholder="Description (optional)"
              aria-label={`Deliverable ${index + 1} description`}
            />
          </div>
          <button
            type="button"
            className="icon-btn icon-btn-danger"
            onClick={() => removeItem(index)}
            aria-label={`Delete deliverable ${index + 1}`}
            title="Delete deliverable"
          >
            <Trash2 size={16} aria-hidden="true" />
          </button>
        </div>
      ))}
      <button type="button" className="btn btn-ghost btn-sm add-item-btn" onClick={addItem}>
        <Plus size={15} aria-hidden="true" />
        Add deliverable
      </button>
    </div>
  );
}

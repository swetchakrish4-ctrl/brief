import { Plus, Trash2 } from 'lucide-react';

export default function EditableResponsibilities({ items, onChange }) {
  const list = Array.isArray(items) ? items : [];

  const updateItem = (index, patch) => {
    onChange(list.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  };

  const removeItem = (index) => {
    onChange(list.filter((_, i) => i !== index));
  };

  const addItem = () => {
    onChange([...list, { responsibility: '', status: 'Suggested', notes: '' }]);
  };

  return (
    <div className="editable-list">
      {list.length === 0 ? <p className="list-empty">No responsibilities recorded.</p> : null}
      {list.map((item, index) => (
        <div className="editable-card-row" key={`responsibility-${index}`}>
          <div className="editable-card-main">
            <div className="editable-inline">
              <input
                type="text"
                className="text-input"
                value={item.responsibility || ''}
                onChange={(event) =>
                  updateItem(index, { responsibility: event.target.value })
                }
                placeholder="Responsibility"
                aria-label={`Responsibility ${index + 1} description`}
              />
              <select
                className={`select-input status-select ${
                  item.status === 'Confirmed' ? 'select-success' : 'select-neutral'
                }`}
                value={item.status === 'Confirmed' ? 'Confirmed' : 'Suggested'}
                onChange={(event) => updateItem(index, { status: event.target.value })}
                aria-label={`Responsibility ${index + 1} status`}
              >
                <option value="Confirmed">Confirmed</option>
                <option value="Suggested">Suggested</option>
              </select>
            </div>
            <input
              type="text"
              className="text-input"
              value={item.notes || ''}
              onChange={(event) => updateItem(index, { notes: event.target.value })}
              placeholder="Notes (optional)"
              aria-label={`Responsibility ${index + 1} notes`}
            />
          </div>
          <button
            type="button"
            className="icon-btn icon-btn-danger"
            onClick={() => removeItem(index)}
            aria-label={`Delete responsibility ${index + 1}`}
            title="Delete responsibility"
          >
            <Trash2 size={16} aria-hidden="true" />
          </button>
        </div>
      ))}
      <button type="button" className="btn btn-ghost btn-sm add-item-btn" onClick={addItem}>
        <Plus size={15} aria-hidden="true" />
        Add responsibility
      </button>
    </div>
  );
}
